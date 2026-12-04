import os
import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.project import Project
from app.models.report import ProjectReport
from app.schemas.report import ProjectReportRead
from app.services.operation_service import get_operation_registry
from app.services.report_service import ReportGenerationService
from app.routes.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/projects", tags=["Reports"])

def report_worker(report_id: uuid.UUID, project_id: uuid.UUID, operation_id: str):
    # The worker must use its own DB session!
    from app.db.session import SessionLocal
    db = SessionLocal()
    try:
        service = ReportGenerationService()
        service.generate_report(report_id, project_id, db, operation_id)
    finally:
        db.close()

@router.post("/{project_id}/reports", response_model=ProjectReportRead)
def generate_report(
    project_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    registry = get_operation_registry()
    operation = registry.create_operation("REPORT_GENERATION", metadata={"project_id": str(project_id)})

    report = ProjectReport(project_id=project_id, operation_id=operation.operation_id)
    db.add(report)
    db.commit()
    db.refresh(report)

    # Dispatch to background with its own db session instantiated in the worker
    background_tasks.add_task(
        report_worker,
        report_id=report.id,
        project_id=project_id,
        operation_id=operation.operation_id
    )

    return report

@router.get("/{project_id}/reports", response_model=List[ProjectReportRead])
def get_reports(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    reports = db.query(ProjectReport).filter(ProjectReport.project_id == project_id).order_by(ProjectReport.created_at.desc()).all()
    return reports

@router.get("/{project_id}/reports/{report_id}", response_model=ProjectReportRead)
def get_report(
    project_id: uuid.UUID,
    report_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    report = db.query(ProjectReport).filter(ProjectReport.id == report_id, ProjectReport.project_id == project_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    return report

@router.get("/{project_id}/reports/{report_id}/download")
def download_report(
    project_id: uuid.UUID,
    report_id: uuid.UUID,
    format: str = "pdf",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    report = db.query(ProjectReport).filter(ProjectReport.id == report_id, ProjectReport.project_id == project_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    if report.status != "COMPLETED":
        raise HTTPException(status_code=400, detail="Report generation is not complete")

    file_path = report.file_path_pdf if format == "pdf" else report.file_path_md
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Report file not found on disk")

    filename = os.path.basename(file_path)
    return FileResponse(path=file_path, filename=filename)
