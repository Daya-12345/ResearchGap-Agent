"""
REST API routes for Research Gap Detection.

Endpoints:
    POST /projects/{project_id}/research-gaps/detect – Trigger evidence-grounded research gap detection
    GET  /projects/{project_id}/research-gaps        – Retrieve latest completed research gap report
    GET  /projects/{project_id}/research-gaps/{gap_id} – Retrieve detailed single research gap by ID
"""

import logging
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status, BackgroundTasks
from sqlalchemy.orm import Session

from app.db.session import SessionLocal, get_db
from app.models.project import Project
from app.models.user import User
from app.routes.deps import get_current_user
from app.routes.search import get_search_service
from app.schemas.research_gap import ResearchGapRead, ResearchGapReportRead
from app.services.search_service import SearchPipelineService
from app.services.operation_service import (
    OperationCancelledException,
    OperationState,
    get_operation_registry,
)
from app.services.research_gap_service import ResearchGapService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Research Gap Detection"])

# Shared service instance
_research_gap_service = ResearchGapService()


def get_research_gap_service() -> ResearchGapService:
    """Dependency provider for ResearchGapService."""
    return _research_gap_service


def _get_project_or_404(project_id: UUID, db: Session, user_id: UUID) -> Project:
    """Helper to fetch a project or raise 404, validating ownership."""
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == user_id).first()
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found",
        )
    return project


@router.post(
    "/projects/{project_id}/research-gaps/detect",
    summary="Trigger evidence-grounded research gap detection across project papers",
)
def detect_project_research_gaps(
    project_id: UUID,
    background_tasks: BackgroundTasks,
    response: Response,
    operation_id: Optional[str] = Query(None, description="Optional backend operation ID"),
    max_candidates: Optional[int] = Query(None, description="Optional maximum candidate gaps (None for all)"),
    gap_service: ResearchGapService = Depends(get_research_gap_service),
    search_service: SearchPipelineService = Depends(get_search_service),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Trigger research gap detection across analyzed project papers.
    Requires at least 2 papers with COMPLETED analysis status.
    If operation_id is provided, runs as async background task returning 202 Accepted.
    Otherwise executes synchronously returning 200 OK with the generated ResearchGapReportRead.
    """
    # 1. Synchronously validate project existence and user ownership
    project = _get_project_or_404(project_id, db, current_user.id)

    # 2. Synchronously validate at least 2 analyzed papers with COMPLETED status
    completed_pairs = [
        p for p in project.papers
        if p.analysis and p.analysis.analysis_status == "COMPLETED"
    ]
    if len(completed_pairs) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"At least 2 analyzed papers with COMPLETED status are required to perform research gap detection. Found {len(completed_pairs)}.",
        )

    if operation_id:
        def _worker():
            worker_db = SessionLocal()
            try:
                gap_service.run_gap_detection(
                    project_id=project_id,
                    db=worker_db,
                    search_service=search_service,
                    operation_id=operation_id,
                    max_candidates=max_candidates,
                )
            except OperationCancelledException:
                logger.info("Research gap detection endpoint cancelled for project %s.", project_id)
            except Exception as exc:
                logger.error("Error during research gap detection: %s", exc, exc_info=True)
                registry = get_operation_registry()
                registry.set_status(operation_id, OperationState.FAILED, str(exc))
            finally:
                worker_db.close()

        background_tasks.add_task(_worker)
        response.status_code = status.HTTP_202_ACCEPTED
        return {"status": "accepted", "operation_id": operation_id}

    report = gap_service.run_gap_detection(
        project_id=project_id,
        db=db,
        search_service=search_service,
        operation_id=None,
        max_candidates=max_candidates,
    )
    response.status_code = status.HTTP_200_OK
    return ResearchGapReportRead.model_validate(report)


@router.get(
    "/projects/{project_id}/research-gaps",
    response_model=ResearchGapReportRead,
    status_code=status.HTTP_200_OK,
    summary="Get latest completed research gap report for a project",
)
def get_latest_research_gap_report(
    project_id: UUID,
    db: Session = Depends(get_db),
    gap_service: ResearchGapService = Depends(get_research_gap_service),
    current_user: User = Depends(get_current_user),
):
    """
    Retrieve the most recent completed research gap report for a project.
    """
    _get_project_or_404(project_id, db, current_user.id)

    report = gap_service.get_latest_report(project_id=project_id, db=db)
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No completed research gap report found for project {project_id}.",
        )

    return report


@router.get(
    "/projects/{project_id}/research-gaps/{gap_id}",
    response_model=ResearchGapRead,
    status_code=status.HTTP_200_OK,
    summary="Get a single research gap by ID",
)
def get_research_gap_by_id(
    project_id: UUID,
    gap_id: UUID,
    db: Session = Depends(get_db),
    gap_service: ResearchGapService = Depends(get_research_gap_service),
    current_user: User = Depends(get_current_user),
):
    """
    Retrieve details for a single research gap including supporting evidence.
    """
    _get_project_or_404(project_id, db, current_user.id)

    gap = gap_service.get_gap_by_id(gap_id=gap_id, db=db)
    if not gap:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Research gap {gap_id} not found.",
        )

    return gap
