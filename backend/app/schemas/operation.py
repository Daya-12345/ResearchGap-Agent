"""
Pydantic schemas for Operation lifecycle and cancellation endpoints.
"""

from datetime import datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel, ConfigDict, Field

from app.schemas.base import UTCBaseModel
from app.services.operation_service import OperationState


class CreateOperationRequest(BaseModel):
    type: str = Field(..., description="Operation type: single_paper_analysis, batch_paper_analysis, research_gap_detection")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Optional operation context metadata")


class OperationRead(UTCBaseModel):
    operation_id: str
    type: str
    status: OperationState
    progress: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    error_message: Optional[str] = None
    duration_ms: Optional[int] = None
    stage_timings: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime
