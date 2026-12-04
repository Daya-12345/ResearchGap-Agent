"""
REST API routes for Research Paper Analysis and Structured Information Extraction.

Endpoints:
    POST /papers/{paper_id}/analyze     – Trigger structured LLM analysis for a paper
    GET  /papers/{paper_id}/analysis    – Retrieve structured analysis for a paper
    POST /projects/{project_id}/analyze-all – Batch trigger analysis for all papers in a project
"""

from datetime import datetime, timezone
import logging
from typing import Optional
from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.db.session import SessionLocal, get_db
from app.models.paper import Paper
from app.models.paper_analysis import PaperAnalysis
from app.models.project import Project
from app.models.user import User
from app.routes.deps import get_current_user
from app.schemas.paper_analysis import BatchAnalysisResponse, PaperAnalysisRead
from app.services.operation_service import (
    OperationCancelledException,
    OperationState,
    get_operation_registry,
    run_with_disconnect_monitor,
)
from app.services.paper_analysis_service import PaperAnalysisService
from app.services.search_service import SearchPipelineService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Paper Analysis"])

# Shared service instances
_paper_analysis_service = PaperAnalysisService()
_search_service = SearchPipelineService()


def get_paper_analysis_service() -> PaperAnalysisService:
    """Dependency provider for PaperAnalysisService."""
    return _paper_analysis_service


def _get_paper_or_404(paper_id: UUID, db: Session, user_id: UUID) -> Paper:
    """Helper to fetch paper or raise 404, validating ownership."""
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper or paper.project.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Paper {paper_id} not found",
        )
    return paper


def _get_project_or_404(project_id: UUID, db: Session, user_id: UUID) -> Project:
    """Helper to fetch project or raise 404, validating ownership."""
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == user_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found",
        )
    return project


@router.post(
    "/papers/{paper_id}/analyze",
    response_model=PaperAnalysisRead,
    status_code=status.HTTP_200_OK,
    summary="Trigger structured LLM analysis for a research paper",
)
async def analyze_paper(
    paper_id: UUID,
    request: Request,
    operation_id: Optional[str] = Query(None, description="Optional backend operation ID"),
    analysis_service: PaperAnalysisService = Depends(get_paper_analysis_service),
    current_user: User = Depends(get_current_user),
):
    """
    Extract structured research information (objectives, methodology, datasets,
    algorithms, findings, limitations, future work) using LLM.
    Async endpoint with client disconnect detection and isolated worker DB session.
    """
    def _worker() -> PaperAnalysisRead:
        worker_db = SessionLocal()
        try:
            _get_paper_or_404(paper_id, worker_db, current_user.id)
            analysis = analysis_service.run_analysis(
                paper_id=paper_id,
                db=worker_db,
                search_service=_search_service,
                operation_id=operation_id,
            )
            return PaperAnalysisRead.model_validate(analysis)
        except OperationCancelledException:
            logger.info("Handling cancellation response for paper %s.", paper_id)
            existing = worker_db.query(PaperAnalysis).filter(PaperAnalysis.paper_id == paper_id).first()
            if existing:
                return PaperAnalysisRead.model_validate(existing)
            return PaperAnalysisRead(
                id=uuid4(),
                paper_id=paper_id,
                summary=None,
                methodology=None,
                analysis_status="CANCELLED",
                analysis_error="Operation cancelled by user.",
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
                objectives=[],
                datasets=[],
                algorithms=[],
                key_findings=[],
                limitations=[],
                future_work=[],
                research_context=None,
            )
        finally:
            worker_db.close()

    try:
        return await run_with_disconnect_monitor(_worker, request, operation_id)
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.error("Analysis execution error: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while executing paper analysis.",
        ) from exc


@router.get(
    "/papers/{paper_id}/analysis",
    response_model=PaperAnalysisRead,
    status_code=status.HTTP_200_OK,
    summary="Get structured analysis for a research paper",
)
def get_paper_analysis(
    paper_id: UUID, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Retrieve existing structured research analysis for a paper.
    """
    _get_paper_or_404(paper_id, db, current_user.id)

    analysis = (
        db.query(PaperAnalysis).filter(PaperAnalysis.paper_id == paper_id).first()
    )
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No analysis found for paper {paper_id}.",
        )

    return analysis


@router.post(
    "/projects/{project_id}/analyze-all",
    summary="Batch analyze all papers in a project",
)
def analyze_all_project_papers(
    project_id: UUID,
    background_tasks: BackgroundTasks,
    response: Response,
    operation_id: Optional[str] = Query(None, description="Optional backend operation ID"),
    analysis_service: PaperAnalysisService = Depends(get_paper_analysis_service),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Batch trigger structured LLM analysis for all uploaded papers in a project.
    If operation_id is provided, uses BackgroundTasks returning 202 Accepted.
    Otherwise executes synchronously returning 200 OK with BatchAnalysisResponse.
    """
    # Validate project ownership before dispatching background work
    _get_project_or_404(project_id, db, current_user.id)

    if operation_id:
        def _worker():
            worker_db = SessionLocal()
            try:
                analysis_service.run_batch_analysis(
                    project_id=project_id,
                    db=worker_db,
                    search_service=_search_service,
                    operation_id=operation_id,
                )
            except OperationCancelledException:
                logger.info("Batch analysis cancelled for project %s.", project_id)
            except Exception as exc:
                logger.error("Batch analysis error: %s", exc, exc_info=True)
                registry = get_operation_registry()
                registry.set_status(operation_id, OperationState.FAILED, str(exc))
            finally:
                worker_db.close()

        background_tasks.add_task(_worker)
        response.status_code = status.HTTP_202_ACCEPTED
        return {"status": "accepted", "operation_id": operation_id}

    response.status_code = status.HTTP_200_OK
    return analysis_service.run_batch_analysis(
        project_id=project_id,
        db=db,
        search_service=_search_service,
        operation_id=None,
    )

