"""
REST API routes for the Project resource and Dashboard Summary.

Endpoints:
    POST   /projects              – Create a new project
    GET    /projects              – List all projects
    GET    /projects/{project_id} – Get a single project by ID
    GET    /projects/{project_id}/summary – Get aggregate dashboard summary for a project
    PATCH  /projects/{project_id} – Update a project by ID
    DELETE /projects/{project_id} – Delete a project by ID
"""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.project import Project
from app.models.research_gap import ResearchGapReport
from app.models.user import User
from app.routes.deps import get_current_user
from app.schemas.paper import PaperList
from app.schemas.project import (
    ProjectCreate,
    ProjectRead,
    ProjectStats,
    ProjectSummary,
    ProjectUpdate,
)
from app.schemas.research_gap import ResearchGapReportRead

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post(
    "",
    response_model=ProjectRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new research project",
)
def create_project(
    payload: ProjectCreate, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = Project(name=payload.name, description=payload.description, user_id=current_user.id)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get(
    "",
    response_model=list[ProjectRead],
    summary="List all research projects",
)
def list_projects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(Project).filter(Project.user_id == current_user.id).order_by(Project.created_at.desc()).all()


@router.get(
    "/{project_id}",
    response_model=ProjectRead,
    summary="Get a research project by ID",
)
def get_project(
    project_id: UUID, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == current_user.id).first()
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found",
        )
    return project


@router.get(
    "/{project_id}/summary",
    response_model=ProjectSummary,
    status_code=status.HTTP_200_OK,
    summary="Get aggregate project dashboard summary",
)
def get_project_summary(
    project_id: UUID, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieve aggregate stats, paper listing, and latest completed ResearchGapReport for a project.
    """
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == current_user.id).first()
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found",
        )

    papers = project.papers
    total_papers = len(papers)
    completed_papers = sum(1 for p in papers if p.processing_status == "COMPLETED")
    failed_papers = sum(1 for p in papers if p.processing_status == "FAILED")
    analyzed_papers = sum(
        1 for p in papers if p.analysis and p.analysis.analysis_status == "COMPLETED"
    )

    latest_report = (
        db.query(ResearchGapReport)
        .filter(
            ResearchGapReport.project_id == project_id,
            ResearchGapReport.status == "COMPLETED",
        )
        .order_by(ResearchGapReport.created_at.desc())
        .first()
    )

    total_gaps = len(latest_report.gaps) if latest_report else 0

    stats = ProjectStats(
        total_papers=total_papers,
        completed_papers=completed_papers,
        failed_papers=failed_papers,
        analyzed_papers=analyzed_papers,
        total_research_gaps_detected=total_gaps,
    )

    paper_list = [PaperList.model_validate(p) for p in papers]
    latest_report_read = (
        ResearchGapReportRead.model_validate(latest_report) if latest_report else None
    )

    return ProjectSummary(
        project=ProjectRead.model_validate(project),
        stats=stats,
        papers=paper_list,
        latest_research_gap_report=latest_report_read,
    )


@router.patch(
    "/{project_id}",
    response_model=ProjectRead,
    summary="Update a research project",
)
def update_project(
    project_id: UUID, 
    payload: ProjectUpdate, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == current_user.id).first()
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found",
        )
    update_data = payload.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No fields to update",
        )
    for field, value in update_data.items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a research project",
)
def delete_project(
    project_id: UUID, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == current_user.id).first()
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found",
        )
    db.delete(project)
    db.commit()
    return None
