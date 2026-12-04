"""
PaperAnalysis SQLAlchemy model.

Represents structured research analysis results extracted from a Paper via LLM.
"""

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any, List

from sqlalchemy import JSON, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.paper import Paper


class PaperAnalysis(Base):
    __tablename__ = "paper_analyses"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True
    )
    paper_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("papers.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    objectives: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    methodology: Mapped[str | None] = mapped_column(Text, nullable=True)
    datasets: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    algorithms: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    key_findings: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    limitations: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    future_work: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    research_context: Mapped[dict | None] = mapped_column(JSON, nullable=True, default=None)

    analysis_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="PENDING"
    )
    analysis_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relationships
    paper: Mapped["Paper"] = relationship("Paper", back_populates="analysis")

    def __repr__(self) -> str:
        return f"<PaperAnalysis id={self.id} paper_id={self.paper_id} status={self.analysis_status}>"
