"""
Pydantic schemas for the Project resource and Dashboard Summary.
"""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.base import UTCBaseModel
from app.schemas.paper import PaperList
from app.schemas.research_gap import ResearchGapReportRead


class ProjectCreate(BaseModel):
    """Request body for creating a project."""

    name: str = Field(..., min_length=1, max_length=255, description="Project name")
    description: Optional[str] = Field(
        None, max_length=2000, description="Optional project description"
    )


class ProjectUpdate(BaseModel):
    """Request body for updating a project (partial update)."""

    name: Optional[str] = Field(None, min_length=1, max_length=255, description="Project name")
    description: Optional[str] = Field(
        None, max_length=2000, description="Optional project description"
    )


class ProjectRead(UTCBaseModel):
    """Response body for a project."""

    id: UUID
    name: str
    description: Optional[str]
    created_at: datetime
    updated_at: datetime


class ProjectStats(BaseModel):
    """Statistical summary of papers and research gaps in a project."""

    total_papers: int = Field(0, description="Total number of uploaded papers.")
    completed_papers: int = Field(0, description="Number of papers with completed text extraction.")
    failed_papers: int = Field(0, description="Number of papers with failed text extraction.")
    analyzed_papers: int = Field(0, description="Number of papers with completed structured LLM analysis.")
    total_research_gaps_detected: int = Field(0, description="Total number of detected research gaps.")


class ProjectSummary(BaseModel):
    """Aggregate dashboard summary for a research project."""

    project: ProjectRead
    stats: ProjectStats
    papers: List[PaperList] = Field(default_factory=list)
    latest_research_gap_report: Optional[ResearchGapReportRead] = None
