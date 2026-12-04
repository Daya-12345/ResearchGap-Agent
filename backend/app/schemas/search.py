"""
Pydantic schemas for the Semantic Search API.
"""

from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, Field, field_validator


class SearchQueryRequest(BaseModel):
    """Request payload for semantic similarity search."""

    query: str = Field(..., description="Natural language search query.", min_length=1)
    top_k: int = Field(5, description="Maximum number of search results to return.", gt=0, le=100)
    score_threshold: Optional[float] = Field(
        None, description="Optional minimum similarity score threshold."
    )

    @field_validator("query")
    @classmethod
    def validate_query_not_whitespace(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Query string cannot be empty or whitespace-only.")
        return cleaned


class SearchResultItem(BaseModel):
    """Individual search result item matching a relevant paper chunk."""

    doc_id: str
    paper_id: UUID
    project_id: UUID
    paper_title: str
    chunk_index: int
    text: str
    score: float
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SearchResponse(BaseModel):
    """Response payload returned by semantic similarity search."""

    query: str
    total_results: int
    results: List[SearchResultItem]
