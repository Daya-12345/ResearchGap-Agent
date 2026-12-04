"""
Pydantic schemas for the Paper resource.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel
from app.schemas.base import UTCBaseModel


class PaperCreate(BaseModel):
    """Schema used internally when creating a paper record (not exposed as request body)."""

    title: str
    original_filename: str
    file_path: str
    extracted_text: Optional[str] = None
    page_count: Optional[int] = None


class PaperRead(UTCBaseModel):
    """Full response body for a single paper (includes extracted text)."""

    id: UUID
    project_id: UUID
    title: str
    original_filename: str
    file_path: str
    extracted_text: Optional[str]
    page_count: Optional[int]
    processing_status: str
    processing_error: Optional[str]
    created_at: datetime
    updated_at: datetime


class PaperList(UTCBaseModel):
    """Lightweight response body for listing papers (omits extracted text)."""

    id: UUID
    project_id: UUID
    title: str
    original_filename: str
    page_count: Optional[int]
    processing_status: str
    created_at: datetime
    updated_at: datetime
