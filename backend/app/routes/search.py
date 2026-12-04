"""
REST API routes for Semantic Search.

Endpoints:
    POST /projects/{project_id}/search – Perform semantic similarity search over project research paper text chunks.
"""

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.project import Project
from app.models.user import User
from app.routes.deps import get_current_user
from app.schemas.search import SearchQueryRequest, SearchResponse
from app.services.search_service import SearchPipelineService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Semantic Search"])

# Shared pipeline service instance
_search_service = SearchPipelineService()


def get_search_service() -> SearchPipelineService:
    """Dependency provider for SearchPipelineService."""
    return _search_service


def _get_project_or_404(project_id: UUID, db: Session, user_id: UUID) -> Project:
    """Helper to fetch a project or raise 404."""
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == user_id).first()
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found",
        )
    return project


@router.post(
    "/projects/{project_id}/search",
    response_model=SearchResponse,
    status_code=status.HTTP_200_OK,
    summary="Semantic search across research paper text chunks in a project",
)
def search_project_papers(
    project_id: UUID,
    request: SearchQueryRequest,
    db: Session = Depends(get_db),
    search_service: SearchPipelineService = Depends(get_search_service),
    current_user: User = Depends(get_current_user),
):
    """
    Search indexed research paper text chunks for a project using natural language queries.
    """
    _get_project_or_404(project_id, db, current_user.id)

    try:
        results = search_service.search(
            query=request.query,
            project_id=project_id,
            top_k=request.top_k,
            score_threshold=request.score_threshold,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.error("Error executing semantic search: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while executing semantic search.",
        ) from exc

    return SearchResponse(
        query=request.query,
        total_results=len(results),
        results=results,
    )
