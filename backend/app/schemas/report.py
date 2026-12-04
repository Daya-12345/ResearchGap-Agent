from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.base import UTCBaseModel

class ProjectReportRead(UTCBaseModel):
    id: UUID
    project_id: UUID
    operation_id: Optional[str] = None
    status: str
    error_message: Optional[str] = None
    summary: Optional[str] = None
    file_path_pdf: Optional[str] = None
    file_path_md: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None

class ReportGenerateRequest(BaseModel):
    pass
