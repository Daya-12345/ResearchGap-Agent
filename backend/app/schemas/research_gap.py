"""
Pydantic schemas for Research Gap Detection and Evidence Grounding.
"""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


from app.schemas.base import UTCBaseModel


class GroundingMetrics(BaseModel):
    """Programmatically calculated evaluation metrics for research gap grounding."""
    evidence_coverage: float = Field(..., description="Proportion of expected evidence claims actually supported.")
    citation_support: float = Field(..., description="Proportion of raw LLM evidence citations successfully validated against retrieved chunks.")
    retrieval_relevance: float = Field(..., description="Average semantic similarity score of chunks used as evidence.")
    cross_paper_support: float = Field(..., description="Score based on evidence spanning multiple distinct papers.")
    contradiction_indicator: Optional[str] = Field(None, description="Keyword-based heuristic that flags possible conflicting statements in the cross-paper synthesis.")
    grounding_score: float = Field(..., description="Combined Evidence Grounding Score.")


class EvidenceItem(BaseModel):
    """Structured evidence item linking a detected research gap to supporting paper source context."""

    paper_id: UUID
    paper_title: str
    evidence_id: Optional[str] = Field(None, description="Source/evidence identifier for traceability")
    evidence_type: str = Field(
        ...,
        description="Type of evidence (e.g. LIMITATION, FUTURE_WORK, METHOD_DATASET_MISSING, SEMANTIC_SNIPPET)",
    )
    section_location: Optional[str] = Field(None, description="Section of the paper where evidence was found, if available.")
    text_snippet: str = Field(..., description="Verifiable text snippet from paper context.")
    explanation: Optional[str] = Field(None, description="Explanation of why this snippet supports the gap.")


class DeepResearchGapDetails(BaseModel):
    """Deep synthesis of a research gap based on rigorous cross-paper evidence."""
    domain: str
    subdomain: str
    problem_statement: str
    existing_literature_shows: str
    cross_paper_synthesis: str
    what_is_missing: str
    why_this_matters: str
    proposed_direction: str
    step_by_step_plan: List[str] = Field(default_factory=list)
    suggested_methodology: Optional[str] = None
    suggested_datasets: List[str] = Field(default_factory=list)
    evaluation_metrics: List[str] = Field(default_factory=list)
    expected_contribution: str = ""
    uncertainty_notes: Optional[str] = None
    grounding_metrics: Optional[GroundingMetrics] = Field(None, description="Programmatically calculated grounding metrics.")

    @field_validator("step_by_step_plan", "suggested_datasets", "evaluation_metrics", mode="before")
    @classmethod
    def parse_str_to_list(cls, v):
        if v is None:
            return []
        if isinstance(v, str):
            trimmed = v.strip()
            if not trimmed or trimmed.lower() in ("none", "null", "n/a", "not applicable", "nil", "[]"):
                return []
            import json
            try:
                parsed = json.loads(trimmed)
                if isinstance(parsed, list):
                    return [str(item).strip() for item in parsed if item is not None and str(item).strip()]
            except Exception:
                pass
            return [trimmed]
        if isinstance(v, list):
            return [str(item).strip() for item in v if item is not None and str(item).strip()]
        return []


class CandidateGap(BaseModel):
    """Stage 1: High-level candidate gap proposed by LLM for semantic retrieval."""
    title: str = Field(..., description="Concise gap title.")
    description: str = Field(..., description="Short description of the candidate gap.")
    search_queries: List[str] = Field(..., description="1-2 semantic search queries to find supporting evidence.")

    @field_validator("search_queries", mode="before")
    @classmethod
    def parse_str_to_list(cls, v):
        if v is None:
            return []
        if isinstance(v, str):
            trimmed = v.strip()
            if not trimmed or trimmed.lower() in ("none", "null", "n/a", "not applicable", "nil", "[]"):
                return []
            import json
            try:
                parsed = json.loads(trimmed)
                if isinstance(parsed, list):
                    return [str(item).strip() for item in parsed if item is not None and str(item).strip()]
            except Exception:
                pass
            return [trimmed]
        if isinstance(v, list):
            return [str(item).strip() for item in v if item is not None and str(item).strip()]
        return []

class CandidateGapReport(BaseModel):
    """Stage 1: Full list of candidate gaps."""
    summary: str = Field(..., description="Overall literature synthesis summary.")
    candidate_gaps: List[CandidateGap]

class StructuredResearchGap(BaseModel):
    """Structured research gap item generated by LLM analysis."""

    title: str = Field(..., description="Short title of the identified research gap.")
    category: str = Field(
        ...,
        description="Category: METHODOLOGICAL, DATASET_EVALUATION, RECURRING_LIMITATION, FUTURE_WORK_OPPORTUNITY",
    )
    description: str = Field(..., description="Detailed narrative description of the gap.")
    impact_score: float = Field(
        0.5,
        ge=0.0,
        le=1.0,
        description="Impact score from 0.0 to 1.0 reflecting recurring frequency and significance.",
    )
    supporting_evidence: List[EvidenceItem] = Field(
        default_factory=list, description="Grounding evidence items from analyzed project papers."
    )
    suggested_directions: List[str] = Field(
        default_factory=list, description="Actionable future research questions / proposed studies."
    )
    gap_details: Optional[DeepResearchGapDetails] = Field(
        None, description="Deep evidence-grounded research details for Phase 15B."
    )

    @field_validator("suggested_directions", mode="before")
    @classmethod
    def parse_str_to_list(cls, v):
        if v is None:
            return []
        if isinstance(v, str):
            trimmed = v.strip()
            if not trimmed or trimmed.lower() in ("none", "null", "n/a", "not applicable", "nil", "[]"):
                return []
            import json
            try:
                parsed = json.loads(trimmed)
                if isinstance(parsed, list):
                    return [str(item).strip() for item in parsed if item is not None and str(item).strip()]
            except Exception:
                pass
            return [trimmed]
        if isinstance(v, list):
            return [str(item).strip() for item in v if item is not None and str(item).strip()]
        return []

    @field_validator("supporting_evidence", mode="before")
    @classmethod
    def parse_evidence(cls, v):
        if v is None:
            return []
        if isinstance(v, list):
            return [item for item in v if item is not None]
        return []


class StructuredResearchGapReport(BaseModel):
    """Pydantic schema for validating raw LLM JSON response for multi-paper research gap synthesis."""

    summary: str = Field(
        ..., description="Executive synthesis overview of project research gap landscape."
    )
    gaps: List[StructuredResearchGap] = Field(
        default_factory=list, description="List of detected evidence-grounded research gaps."
    )


class ResearchGapRead(UTCBaseModel):
    """API response model for an individual research gap stored in DB."""

    id: UUID
    report_id: UUID
    title: str
    category: str
    description: str
    impact_score: float
    supporting_evidence: List[EvidenceItem]
    suggested_directions: List[str]
    gap_details: Optional[DeepResearchGapDetails] = None
    created_at: datetime


class ResearchGapReportRead(UTCBaseModel):
    """API response model for a full project research gap report stored in DB."""

    id: UUID
    project_id: UUID
    summary: Optional[str]
    total_papers_analyzed: int
    status: str
    error: Optional[str]
    gaps: List[ResearchGapRead]
    created_at: datetime
    updated_at: datetime
