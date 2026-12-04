"""
Project SQLAlchemy model.
"""

import uuid
from datetime import datetime, timezone

from typing import TYPE_CHECKING

from sqlalchemy import DateTime, String, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.paper import Paper
    from app.models.research_gap import ResearchGapReport
    from app.models.user import User
    from app.models.report import ProjectReport


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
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
    user: Mapped["User"] = relationship("User", back_populates="projects")
    papers: Mapped[list["Paper"]] = relationship("Paper", back_populates="project", cascade="all, delete-orphan")
    research_gap_reports: Mapped[list["ResearchGapReport"]] = relationship(
        "ResearchGapReport", back_populates="project", cascade="all, delete-orphan"
    )
    reports: Mapped[list["ProjectReport"]] = relationship(
        "ProjectReport", back_populates="project", cascade="all, delete-orphan"
    )


    def __repr__(self) -> str:
        return f"<Project id={self.id} name={self.name!r} user_id={self.user_id}>"

