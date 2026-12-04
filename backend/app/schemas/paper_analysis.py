"""
Pydantic schemas for Research Paper Analysis and Structured Extraction.
"""

from datetime import datetime
from typing import Any, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator
from app.schemas.base import UTCBaseModel


class DomainEvidence(BaseModel):
    """Evidence item grounding a domain/subdomain identification in actual paper content."""

    snippet: str = Field(default="", description="Short verbatim or near-verbatim quote from the paper.")
    explanation: str = Field(default="", description="Brief explanation of how this snippet supports the domain identification.")

    @model_validator(mode="before")
    @classmethod
    def normalize_input(cls, data: Any) -> Any:
        if isinstance(data, str):
            return {"snippet": data, "explanation": "Identified from paper content."}
        if isinstance(data, dict):
            return {
                "snippet": str(data.get("snippet") or data.get("quote") or data.get("text") or ""),
                "explanation": str(data.get("explanation") or data.get("reason") or "Evidence from paper."),
            }
        return data


class ResearchContext(BaseModel):
    """
    Structured domain understanding extracted from a research paper.
    All fields use null when the paper does not provide sufficient evidence.
    Evidence items ground the domain identification in actual paper content.
    """

    domain: Optional[str] = Field(None, description="Primary research domain (e.g., Natural Language Processing).")
    subdomain: Optional[str] = Field(None, description="Specific subdomain (e.g., Text Generation).")
    research_problem: Optional[str] = Field(None, description="Core research problem or question addressed.")
    research_task: Optional[str] = Field(None, description="Specific task being solved (e.g., Controlled language generation).")
    methods: List[str] = Field(default_factory=list, description="Major methods/approaches used.")
    application_area: Optional[str] = Field(None, description="Application domain (e.g., Scientific text generation).")
    keywords: List[str] = Field(default_factory=list, description="Important technical concepts/keywords.")
    domain_evidence: List[DomainEvidence] = Field(
        default_factory=list,
        description="Evidence items from the paper content grounding the domain identification.",
    )

    @field_validator("methods", "keywords", mode="before")
    @classmethod
    def coerce_string_lists(cls, v: Any) -> List[str]:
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

    @field_validator("domain_evidence", mode="before")
    @classmethod
    def coerce_domain_evidence(cls, v: Any) -> List[Any]:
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
                    return parsed
            except Exception:
                pass
            return [{"snippet": trimmed, "explanation": "Identified from paper content."}]
        if isinstance(v, list):
            return [item for item in v if item is not None]
        return []


class StructuredPaperExtraction(BaseModel):
    """
    Pydantic schema for validating raw LLM JSON output.
    Allows optional fields and default empty lists to prevent forced hallucinations.
    """

    summary: Optional[str] = Field(
        None, description="Executive summary of the research paper."
    )
    objectives: List[str] = Field(
        default_factory=list, description="Primary research goals and questions."
    )
    methodology: Optional[str] = Field(
        None, description="Description of the methodology or framework."
    )
    datasets: List[str] = Field(
        default_factory=list, description="Benchmark or custom datasets used."
    )
    algorithms: List[str] = Field(
        default_factory=list, description="Algorithms, models, or architectures."
    )
    key_findings: List[str] = Field(
        default_factory=list, description="Empirical findings and key results."
    )
    limitations: List[str] = Field(
        default_factory=list, description="Stated or identified weaknesses and limitations."
    )
    future_work: List[str] = Field(
        default_factory=list, description="Proposed future research directions."
    )
    research_context: Optional[ResearchContext] = Field(
        None, description="Structured domain understanding extracted from the paper."
    )

    @field_validator(
        "objectives",
        "datasets",
        "algorithms",
        "key_findings",
        "limitations",
        "future_work",
        mode="before",
    )
    @classmethod
    def coerce_list_fields(cls, v: Any) -> List[str]:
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
            result = []
            for item in v:
                if item is not None:
                    s = str(item).strip()
                    if s and s.lower() not in ("none", "null", "n/a"):
                        result.append(s)
            return result
        return []

    @field_validator("summary", "methodology", mode="before")
    @classmethod
    def coerce_optional_str(cls, v: Any) -> Optional[str]:
        if v is None:
            return None
        if isinstance(v, list):
            return "\n".join(str(item).strip() for item in v if item is not None and str(item).strip())
        return str(v)

    @field_validator("research_context", mode="before")
    @classmethod
    def coerce_research_context(cls, v: Any) -> Any:
        if v is None:
            return None
        if isinstance(v, str):
            trimmed = v.strip()
            if not trimmed or trimmed.lower() in ("none", "null", "n/a"):
                return None
            import json
            try:
                return json.loads(trimmed)
            except Exception:
                return None
        return v


class PaperAnalysisRead(UTCBaseModel):
    """API response model representing structured paper analysis stored in DB."""

    id: UUID
    paper_id: UUID
    summary: Optional[str]
    objectives: List[str]
    methodology: Optional[str]
    datasets: List[str]
    algorithms: List[str]
    key_findings: List[str]
    limitations: List[str]
    future_work: List[str]
    research_context: Optional[ResearchContext] = None
    analysis_status: str
    analysis_error: Optional[str]
    created_at: datetime
    updated_at: datetime


class BatchAnalysisResponse(BaseModel):
    """API response payload for batch project paper analysis."""

    project_id: UUID
    total_papers: int
    completed_papers: int
    failed_papers: int
    skipped_papers: int
    results: List[PaperAnalysisRead]
