"""
REST API routes for the Paper resource.

Endpoints:
    POST   /projects/{project_id}/papers  – Upload a PDF paper to a project
    GET    /projects/{project_id}/papers  – List all papers in a project
    GET    /papers/{paper_id}             – Get a single paper by ID
    DELETE /papers/{paper_id}             – Delete a paper by ID
"""

import os
import uuid
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.paper import Paper
from app.models.project import Project
from app.models.user import User
from app.routes.deps import get_current_user
from app.schemas.paper import PaperList, PaperRead
from app.services.pdf_extractor import PDFExtractionError, PDFExtractorService
from app.utils.timing import measure_time

# Resolve uploads directory relative to the backend root
UPLOADS_DIR = Path(__file__).resolve().parent.parent.parent / "uploads"
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

# Maximum upload file size: 50 MB
MAX_FILE_SIZE = 50 * 1024 * 1024

router = APIRouter(tags=["Papers"])

import logging
from app.routes.search import _search_service

logger = logging.getLogger(__name__)

# Shared service instance
_pdf_extractor = PDFExtractorService()


def _get_project_or_404(project_id: UUID, db: Session, current_user: User) -> Project:
    """Helper to fetch a project or raise 404."""
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == current_user.id).first()
    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project {project_id} not found",
        )
    return project


def _get_paper_or_404(paper_id: UUID, db: Session, current_user: User) -> Paper:
    """Helper to fetch a paper or raise 404, validating project ownership."""
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if paper is None or paper.project.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Paper {paper_id} not found",
        )
    return paper


@router.post(
    "/projects/{project_id}/papers",
    response_model=PaperRead,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a research paper (PDF) to a project",
)
async def upload_paper(
    project_id: UUID,
    file: UploadFile,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Validate project exists and user owns it
    _get_project_or_404(project_id, db, current_user)

    # Validate file is a PDF
    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are accepted. "
            f"Received content type: {file.content_type}",
        )

    # Read file contents
    contents = await file.read()

    # Reject empty files
    if len(contents) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    # Enforce file size limit
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds the {MAX_FILE_SIZE // (1024 * 1024)} MB limit.",
        )

    # Generate a unique filename to avoid collisions
    original_filename = file.filename or "untitled.pdf"
    unique_filename = f"{uuid.uuid4().hex}_{original_filename}"
    file_path = UPLOADS_DIR / unique_filename

    # Save uploaded file to disk
    with open(file_path, "wb") as f:
        f.write(contents)

    # Derive title from the original filename (strip .pdf extension)
    title = os.path.splitext(original_filename)[0]

    # Create paper record with PROCESSING status
    paper = Paper(
        project_id=project_id,
        title=title,
        original_filename=original_filename,
        file_path=str(file_path),
        processing_status="PROCESSING",
    )
    db.add(paper)
    db.commit()
    db.refresh(paper)

    # Extract text and metadata from the PDF
    try:
        def _record_pdf_extraction(ms: int):
            logger.info("PDF extraction took %s ms", ms)

        with measure_time(_record_pdf_extraction):
            result = _pdf_extractor.extract(str(file_path))
        paper.extracted_text = result.text
        paper.page_count = result.page_count
        paper.processing_status = "COMPLETED"
    except PDFExtractionError as exc:
        paper.processing_status = "FAILED"
        paper.processing_error = str(exc)
        # Clean up the unreadable file
        try:
            if file_path.exists():
                os.remove(file_path)
        except OSError:
            pass

    db.commit()
    db.refresh(paper)

    # Automatically index paper text chunks for semantic search if extraction succeeded
    if paper.processing_status == "COMPLETED" and paper.extracted_text:
        try:
            _search_service.index_paper(
                paper_id=paper.id,
                paper_title=paper.title,
                text=paper.extracted_text,
                project_id=paper.project_id,
            )
        except Exception as exc:
            # Vector indexing error is isolated and does not break paper upload success
            logger.warning(
                "Failed to index paper %s into vector store: %s", paper.id, exc
            )

    return paper


@router.get(
    "/projects/{project_id}/papers",
    response_model=list[PaperList],
    summary="List all papers in a project",
)
def list_papers(
    project_id: UUID, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _get_project_or_404(project_id, db, current_user)
    return (
        db.query(Paper)
        .filter(Paper.project_id == project_id)
        .order_by(Paper.created_at.desc())
        .all()
    )


@router.get(
    "/papers/{paper_id}",
    response_model=PaperRead,
    summary="Get a single paper by ID",
)
def get_paper(
    paper_id: UUID, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return _get_paper_or_404(paper_id, db, current_user)


@router.delete(
    "/papers/{paper_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a paper by ID",
)
def delete_paper(
    paper_id: UUID, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    paper = _get_paper_or_404(paper_id, db, current_user)

    # Remove the physical PDF file if it exists
    try:
        file_path_str = paper.file_path
        if os.path.exists(file_path_str):
            os.remove(file_path_str)
    except OSError:
        pass  # Best-effort file cleanup; don't fail the delete

    db.delete(paper)
    db.commit()
    return None
