"""
LLM Service abstraction for structured research information extraction.
Supports Ollama (local), OpenAI API, and deterministic mock mode for testing/offline execution.
"""

import json
import logging
import os
import re
import uuid
from typing import Optional, List, Any

from pydantic import BaseModel, Field, field_validator
import httpx

from app.schemas.paper_analysis import DomainEvidence, ResearchContext, StructuredPaperExtraction
from app.schemas.research_gap import (
    EvidenceItem,
    StructuredResearchGap,
    StructuredResearchGapReport,
    CandidateGap,
    CandidateGapReport,
    DeepResearchGapDetails,
)
from app.services.operation_service import (
    OperationCancelledException,
    get_operation_registry,
)

logger = logging.getLogger(__name__)

# Default Ollama connection settings
_DEFAULT_OLLAMA_BASE_URL = "http://localhost:11434"
_DEFAULT_OLLAMA_MODEL = "qwen2.5:7b"
_OLLAMA_TIMEOUT_SECONDS = 1800

# Default Groq connection settings
_DEFAULT_GROQ_BASE_URL = "https://api.groq.com/openai/v1"
_DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"


class LLMEvidenceItem(BaseModel):
    """Temporary schema for parsing LLM evidence items that use string aliases."""
    paper_id: str
    evidence_id: str = Field(...)
    evidence_type: str = Field(...)
    explanation: Optional[str] = None

class LLMStructuredResearchGap(BaseModel):
    """Temporary schema for parsing the gap with string aliases."""
    title: str = Field(...)
    category: str = Field(...)
    description: str = Field(...)
    impact_score: float = Field(...)
    supporting_evidence: List[LLMEvidenceItem] = Field(default_factory=list)
    suggested_directions: List[str] = Field(default_factory=list)
    gap_details: Optional[DeepResearchGapDetails] = None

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
    def parse_evidence_list(cls, v):
        if v is None:
            return []
        if isinstance(v, list):
            return [item for item in v if item is not None]
        return []


class LLMService:
    """
    LLM Service provider supporting Ollama (local), OpenAI API, and mock test execution.
    API keys are loaded strictly from environment variables.
    """

    def __init__(
        self,
        provider: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        ollama_base_url: Optional[str] = None,
    ):
        configured_provider = provider or os.getenv("LLM_PROVIDER")

        # Explicit provider setting or auto-detection from available API keys
        if configured_provider:
            self.provider = configured_provider.lower().strip()
        elif os.getenv("GROQ_API_KEY"):
            self.provider = "groq"
        elif os.getenv("OPENAI_API_KEY"):
            self.provider = "openai"
        elif os.getenv("GEMINI_API_KEY"):
            self.provider = "gemini"
        else:
            self.provider = "ollama"

        # Model, API key, and Base URL configuration per provider
        if self.provider == "groq":
            self.api_key = api_key or os.getenv("GROQ_API_KEY") or os.getenv("OPENAI_API_KEY")
            self.model = model or os.getenv("GROQ_MODEL", _DEFAULT_GROQ_MODEL)
            self.base_url = os.getenv("GROQ_BASE_URL", _DEFAULT_GROQ_BASE_URL)
            self.ollama_base_url = None
        elif self.provider == "gemini":
            self.api_key = api_key or os.getenv("GEMINI_API_KEY") or os.getenv("OPENAI_API_KEY")
            self.model = model or os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
            self.base_url = os.getenv("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")
            self.ollama_base_url = None
        elif self.provider == "openai":
            self.api_key = api_key or os.getenv("OPENAI_API_KEY")
            self.model = model or os.getenv("LLM_MODEL", "gpt-4o-mini")
            self.base_url = os.getenv("OPENAI_BASE_URL", None)
            self.ollama_base_url = None
        elif self.provider == "ollama":
            self.api_key = None
            self.model = model or os.getenv("OLLAMA_MODEL", _DEFAULT_OLLAMA_MODEL)
            self.ollama_base_url = (
                ollama_base_url
                or os.getenv("OLLAMA_BASE_URL", _DEFAULT_OLLAMA_BASE_URL)
            ).rstrip("/")
            self.base_url = None
        else:  # mock
            self.api_key = api_key or os.getenv("OPENAI_API_KEY")
            self.model = model or os.getenv("LLM_MODEL", "mock")
            self.base_url = None
            self.ollama_base_url = None

    def _call_openai_chat(
        self,
        messages: list[dict],
        temperature: float = 0.2,
        operation_id: Optional[str] = None,
        response_format: Optional[dict] = {"type": "json_object"},
    ) -> str:
        """
        Call OpenAI-compatible chat API (Groq, OpenAI, Gemini) with streaming token updates and cancellation.
        """
        registry = get_operation_registry()
        if operation_id and registry.is_cancelled(operation_id):
            raise OperationCancelledException(f"Operation {operation_id} was cancelled before starting LLM generation.")

        if not self.api_key:
            raise ValueError(
                f"Missing API key for provider '{self.provider}'. "
                f"Please set {self.provider.upper()}_API_KEY in your .env file."
            )

        import openai
        client_kwargs = {
            "api_key": self.api_key,
            "timeout": 120.0,
        }
        if self.base_url:
            client_kwargs["base_url"] = self.base_url

        client = openai.OpenAI(**client_kwargs)

        call_params: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "stream": True,
        }
        if response_format:
            call_params["response_format"] = response_format

        content_chunks = []
        token_count = 0
        last_progress_update = 0

        try:
            stream = client.chat.completions.create(**call_params)  # type: ignore
            for chunk in stream:
                if operation_id and registry.is_cancelled(operation_id):
                    raise OperationCancelledException("Operation was cancelled during LLM generation.")

                if chunk.choices and len(chunk.choices) > 0:
                    delta = chunk.choices[0].delta
                    if delta and delta.content:
                        content_chunks.append(delta.content)
                        token_count += 1

                        import time
                        current_time = time.time()
                        if operation_id and (current_time - last_progress_update > 0.5):
                            registry.update_progress(operation_id, {
                                "current_status": f"Generating with {self.provider.upper()} ({self.model})... ({token_count} tokens generated)"
                            })
                            last_progress_update = current_time

            return "".join(content_chunks)
        except OperationCancelledException:
            raise
        except Exception as exc:
            logger.error(f"{self.provider.upper()} API call failed: {exc}")
            raise ValueError(f"{self.provider.upper()} generation error: {exc}") from exc

    def _call_chat(
        self,
        messages: list[dict],
        temperature: float = 0.2,
        operation_id: Optional[str] = None,
        response_format: Optional[dict] = {"type": "json_object"},
        num_predict: int = 4096,
        num_ctx: int = 16384,
    ) -> str:
        """Unified chat call routing to Ollama or OpenAI-compatible provider."""
        if self.provider == "ollama":
            ollama_format = "json" if response_format else None
            return self._call_ollama_chat(
                messages=messages,
                temperature=temperature,
                operation_id=operation_id,
                response_format=ollama_format,
                num_predict=num_predict,
                num_ctx=num_ctx,
            )
        elif self.provider in ("groq", "openai", "gemini"):
            return self._call_openai_chat(
                messages=messages,
                temperature=temperature,
                operation_id=operation_id,
                response_format=response_format,
            )
        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")

    # ------------------------------------------------------------------ #
    #  Public API
    # ------------------------------------------------------------------ #

    def extract_structured_analysis(
        self,
        context_text: str,
        paper_title: str,
        operation_id: Optional[str] = None,
    ) -> StructuredPaperExtraction:
        """
        Extract structured research information from paper context text via LLM.
        """
        if self.provider == "mock":
            return self._mock_extraction(paper_title)

        prompt = self._build_prompt(context_text, paper_title)
        messages = [
            {
                "role": "system",
                "content": (
                    "You are an expert scientific researcher. Extract structured information from "
                    "the research paper context in JSON format. Do not invent or force information. "
                    "If a section is absent, return null for text fields or empty arrays [] for lists. "
                    "Return ONLY valid JSON with keys: summary, objectives, methodology, datasets, "
                    "algorithms, key_findings, limitations, future_work, research_context. "
                    "The research_context must be grounded in evidence from the paper content. "
                    "Do not include any text outside the JSON object."
                ),
            },
            {"role": "user", "content": prompt},
        ]

        try:
            raw_content = self._call_chat(
                messages=messages,
                temperature=0.1,
                operation_id=operation_id,
                response_format={"type": "json_object"},
                num_predict=4096,
                num_ctx=16384,
            )
            cleaned = self._clean_json_response(raw_content)
            return StructuredPaperExtraction.model_validate_json(cleaned)
        except OperationCancelledException:
            raise
        except Exception as exc:
            logger.error("LLM extraction failed: %s.", exc)
            if self.provider == "ollama":
                raise ValueError(f"Ollama extraction error: {exc}") from exc
            raise ValueError(f"LLM extraction error: {exc}") from exc

    def detect_candidate_gaps(
        self,
        project_name: str,
        multi_paper_context: str,
        max_candidates: Optional[int] = None,
        operation_id: Optional[str] = None,
    ) -> CandidateGapReport:
        """
        Stage 1: Synthesize multi-paper context to propose candidate gaps and search queries.
        """
        if self.provider == "mock":
            return self._mock_candidate_gaps(project_name)

        prompt = self._build_candidate_gaps_prompt(project_name, multi_paper_context, max_candidates)
        messages = [
            {
                "role": "system",
                "content": (
                    "You are a senior scientific research director analyzing literature synthesis across multiple papers. "
                    "Propose high-level candidate research gaps. For each gap, write semantic search queries to find supporting evidence. "
                    "Return ONLY valid JSON matching the schema. Do not include any text outside the JSON object."
                ),
            },
            {"role": "user", "content": prompt},
        ]

        try:
            raw_content = self._call_chat(
                messages=messages,
                temperature=0.2,
                operation_id=operation_id,
                response_format={"type": "json_object"},
                num_predict=4096,
                num_ctx=16384,
            )
            cleaned = self._clean_json_response(raw_content)
            return CandidateGapReport.model_validate_json(cleaned)
        except OperationCancelledException:
            raise
        except (ConnectionError, ValueError) as exc:
            logger.error("Candidate gap detection failed: %s", exc)
            raise ValueError(f"Candidate gap detection error: {exc}") from exc

    def synthesize_deep_gap(
        self,
        candidate_gap: CandidateGap,
        retrieved_chunks: list[dict],
        alias_map: dict[str, str],
        reverse_alias_map: dict[str, str],
        operation_id: Optional[str] = None,
    ) -> StructuredResearchGap:
        """
        Stage 2: Synthesize a deep, evidence-grounded gap strictly from retrieved RAG chunks.
        """
        if self.provider == "mock":
            return self._mock_synthesize_deep_gap(candidate_gap, retrieved_chunks, reverse_alias_map)

        # Create evidence mapping
        evidence_alias_map = {}
        for idx, c in enumerate(retrieved_chunks, 1):
            eid = f"E{idx}"
            evidence_alias_map[eid] = c

        # Format retrieved chunks for the prompt
        chunks_text = "\n\n".join([
            f"--- CHUNK FROM PAPER: '{c.get('paper_title')}' (Paper Alias: {alias_map.get(str(c.get('paper_id')), str(c.get('paper_id')))}) [Evidence Alias: {eid}] ---\n{c.get('text')}"
            for eid, c in evidence_alias_map.items()
        ])

        prompt = self._build_synthesize_deep_gap_prompt(
            candidate_gap.model_dump(), chunks_text
        )
        messages = [
            {
                "role": "system",
                "content": (
                    "You are an expert scientific researcher synthesizing a deep research gap from raw literature excerpts. "
                    "You MUST strictly ground all claims in the provided chunks. Do NOT invent evidence. "
                    "Return ONLY valid JSON matching the schema. Do not include any text outside the JSON object."
                ),
            },
            {"role": "user", "content": prompt},
        ]

        try:
            raw_content = self._call_chat(
                messages=messages,
                temperature=0.1,
                operation_id=operation_id,
                response_format={"type": "json_object"},
                num_predict=4096,
                num_ctx=8192,
            )
            cleaned = self._clean_json_response(raw_content)
            
            with open("debug_llm_gap.json", "w") as f:
                f.write(cleaned)
            
            llm_gap = LLMStructuredResearchGap.model_validate_json(cleaned)
            
            valid_evidence = []
            for ev in llm_gap.supporting_evidence:
                alias = ev.paper_id.strip()
                eid = ev.evidence_id.strip()
                
                real_uuid = uuid.UUID("00000000-0000-0000-0000-000000000000")
                text_snippet = ""
                paper_title = ev.evidence_id # temporary fallback
                section_location = None
                
                if alias in reverse_alias_map:
                    real_uuid = uuid.UUID(reverse_alias_map[alias])
                    
                if eid in evidence_alias_map:
                    chunk = evidence_alias_map[eid]
                    paper_title = chunk.get("paper_title", "Unknown")
                    section_location = chunk.get("metadata", {}).get("section")
                    text_snippet = chunk.get("text", "")
                    
                valid_evidence.append(
                    EvidenceItem(
                        paper_id=real_uuid,
                        paper_title=paper_title,
                        evidence_id=eid,
                        evidence_type=ev.evidence_type,
                        section_location=section_location,
                        text_snippet=text_snippet,
                        explanation=ev.explanation
                    )
                )
            
            return StructuredResearchGap(
                title=llm_gap.title,
                category=llm_gap.category,
                description=llm_gap.description,
                impact_score=llm_gap.impact_score,
                supporting_evidence=valid_evidence,
                suggested_directions=llm_gap.suggested_directions,
                gap_details=llm_gap.gap_details
            )
        except OperationCancelledException:
            raise
        except (ConnectionError, ValueError) as exc:
            logger.error("Deep gap synthesis failed: %s", exc)
            raise ValueError(f"Deep gap synthesis error: {exc}") from exc

    def generate_completion(
        self,
        messages: Any,
        temperature: float = 0.2,
        operation_id: Optional[str] = None,
    ) -> str:
        """
        Generic completion generator. Returns plain text (not JSON).
        """
        if self.provider == "mock":
            return "###PART1###\nMock Summary.\n###PART2###\nMock Cross-paper.\n###PART3###\nMock Synthesis."

        try:
            return self._call_chat(
                messages=messages,
                temperature=temperature,
                operation_id=operation_id,
                response_format=None,
                num_predict=4096,
                num_ctx=16384,
            )
        except Exception as exc:
            logger.error("LLM completion failed: %s", exc)
            raise ValueError(f"LLM completion error: {exc}") from exc

    # ------------------------------------------------------------------ #
    #  Ollama provider implementation
    # ------------------------------------------------------------------ #

    def _call_ollama_chat(
        self,
        messages: list[dict],
        temperature: float = 0.1,
        operation_id: Optional[str] = None,
        response_format: Optional[str] = "json",
        num_predict: int = 4096,
        num_ctx: int = 16384,
    ) -> str:
        """
        Call Ollama local HTTP chat API and return raw response content string.
        Supports cancellation via streaming HTTP connection socket closure.
        
        Args:
            response_format: Set to "json" for structured JSON output, or None for plain text.
            num_predict: Max tokens to generate. Tuned per use-case for speed.
            num_ctx: Context window size. Smaller = faster KV-cache allocation.
        """
        registry = get_operation_registry()

        if operation_id and registry.is_cancelled(operation_id):
            raise OperationCancelledException("Operation was cancelled before starting Ollama generation.")

        url = f"{self.ollama_base_url}/api/chat"
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "options": {
                "temperature": temperature,
                "num_predict": num_predict,
                "num_ctx": num_ctx,
            },
        }
        if response_format:
            payload["format"] = response_format

        content_chunks = []
        token_count = 0
        last_progress_update = 0
        try:
            client_timeout = httpx.Timeout(_OLLAMA_TIMEOUT_SECONDS, connect=30.0)
            with httpx.stream("POST", url, json=payload, timeout=client_timeout) as response:
                if operation_id:
                    registry.attach_response(operation_id, response)

                if response.status_code != 200:
                    raise ValueError(
                        f"Ollama API returned HTTP {response.status_code}: {response.text[:500]}"
                    )

                for line in response.iter_lines():
                    if operation_id and registry.is_cancelled(operation_id):
                        try:
                            response.close()
                        except Exception:
                            pass
                        raise OperationCancelledException("Operation was cancelled during Ollama generation.")

                    if not line or not line.strip():
                        continue

                    try:
                        chunk = json.loads(line)
                    except Exception:
                        continue

                    if "message" in chunk and "content" in chunk["message"]:
                        content_chunks.append(chunk["message"]["content"])
                        token_count += 1
                        
                        import time
                        current_time = time.time()
                        # Update progress every ~0.5 seconds to avoid flooding the registry
                        if operation_id and (current_time - last_progress_update > 0.5):
                            registry.update_progress(operation_id, {
                                "current_status": f"Generating response... ({token_count} tokens generated)"
                            })
                            last_progress_update = current_time

                    if chunk.get("done", False):
                        if operation_id:
                            metrics = {
                                "model": chunk.get("model", self.model),
                                "total_duration_ms": chunk.get("total_duration", 0) // 1000000 if chunk.get("total_duration") else None,
                                "prompt_eval_duration_ms": chunk.get("prompt_eval_duration", 0) // 1000000 if chunk.get("prompt_eval_duration") else None,
                                "eval_duration_ms": chunk.get("eval_duration", 0) // 1000000 if chunk.get("eval_duration") else None,
                                "eval_count": chunk.get("eval_count"),
                            }
                            if metrics["eval_count"] and metrics["eval_duration_ms"]:
                                metrics["tokens_per_second"] = round(metrics["eval_count"] / (metrics["eval_duration_ms"] / 1000.0), 2)
                            else:
                                metrics["tokens_per_second"] = None
                            registry.add_metadata_list_item(operation_id, "ollama_metrics", metrics)
                        break
        except OperationCancelledException:
            raise
        except httpx.ConnectError as exc:
            raise ConnectionError(
                f"Cannot connect to Ollama server at {self.ollama_base_url}. "
                f"Ensure Ollama is running ('ollama serve') and accessible. Detail: {exc}"
            ) from exc
        except (httpx.StreamClosed, httpx.RequestError, httpx.HTTPError) as exc:
            if operation_id and registry.is_cancelled(operation_id):
                raise OperationCancelledException("Operation was cancelled during Ollama generation.") from exc
            raise ConnectionError(
                f"Ollama stream connection error: {exc}"
            ) from exc
        finally:
            if operation_id:
                registry.detach_response(operation_id)

        content = "".join(content_chunks)
        if not content or not content.strip():
            raise ValueError("Ollama returned an empty response content.")

        return content

    @staticmethod
    def _clean_json_response(raw: str) -> str:
        """Strip markdown code fences and leading/trailing whitespace from LLM output."""
        cleaned = raw.strip()
        # Remove ```json ... ``` or ``` ... ``` wrappers
        cleaned = re.sub(r"^```(?:json)?\s*\n?", "", cleaned)
        cleaned = re.sub(r"\n?```\s*$", "", cleaned)
        return cleaned.strip()

    def _ollama_extraction(
        self,
        context_text: str,
        paper_title: str,
        operation_id: Optional[str] = None,
    ) -> StructuredPaperExtraction:
        """Run structured paper extraction via local Ollama."""
        prompt = self._build_prompt(context_text, paper_title)
        messages = [
            {
                "role": "system",
                "content": (
                    "You are an expert scientific researcher. Extract structured information from "
                    "the research paper context in JSON format. Do not invent or force information. "
                    "If a section is absent, return null for text fields or empty arrays [] for lists. "
                    "Return ONLY valid JSON with keys: summary, objectives, methodology, datasets, "
                    "algorithms, key_findings, limitations, future_work, research_context. "
                    "The research_context must be grounded in evidence from the paper content. "
                    "Do not include any text outside the JSON object."
                ),
            },
            {"role": "user", "content": prompt},
        ]

        try:
            raw_content = self._call_ollama_chat(messages, temperature=0.1, operation_id=operation_id, num_predict=4096, num_ctx=16384)
            cleaned = self._clean_json_response(raw_content)
            return StructuredPaperExtraction.model_validate_json(cleaned)
        except OperationCancelledException:
            raise
        except (ConnectionError, ValueError) as exc:
            logger.error("Ollama extraction failed: %s", exc)
            raise ValueError(f"Ollama extraction error: {exc}") from exc



    # ------------------------------------------------------------------ #
    #  Mock provider (deterministic test data)
    # ------------------------------------------------------------------ #

    def _mock_extraction(self, paper_title: str) -> StructuredPaperExtraction:
        """Return deterministic test data for testing and offline execution."""
        return StructuredPaperExtraction(
            summary=f"Mock summary for paper '{paper_title}'.",
            objectives=[f"Objective for '{paper_title}'"],
            methodology=f"Mock methodology for '{paper_title}'.",
            datasets=["Benchmark Dataset 1"],
            algorithms=["Model Architecture A"],
            key_findings=["Key finding result 1"],
            limitations=["Limitation 1"],
            future_work=["Future work direction 1"],
            research_context=ResearchContext(
                domain="Computer Science",
                subdomain="Machine Learning",
                research_problem=f"Addressing core challenges in '{paper_title}'.",
                research_task="Model evaluation and benchmarking",
                methods=["Model Architecture A"],
                application_area="Research analysis",
                keywords=["machine learning", "benchmarking"],
                domain_evidence=[
                    DomainEvidence(
                        snippet=f"This paper presents research on '{paper_title}'.",
                        explanation="Title and content indicate this paper falls within the machine learning domain.",
                    )
                ],
            ),
        )

    def _mock_candidate_gaps(self, project_name: str) -> CandidateGapReport:
        """Return deterministic test candidate gaps."""
        return CandidateGapReport(
            summary=f"Literature synthesis across project '{project_name}' revealed key methodological and limitation gaps.",
            candidate_gaps=[
                CandidateGap(
                    title="Unexamined Model Generalization on Real-world Benchmarks",
                    description="Existing models evaluated in these papers rely on synthetic benchmarks without real-world dataset evaluation.",
                    search_queries=["generalization on real-world datasets", "synthetic benchmarks limitation"],
                ),
                CandidateGap(
                    title="Recurring Scalability Bottlenecks in Large-Scale Deployments",
                    description="Both papers report memory and compute overhead bottlenecks during inference.",
                    search_queries=["memory bottlenecks inference", "compute overhead large scale"],
                )
            ]
        )

    def _mock_synthesize_deep_gap(self, candidate: CandidateGap, retrieved_chunks: list[dict], reverse_alias_map: Optional[dict[str, str]] = None) -> StructuredResearchGap:
        """Return deterministic evidence-grounded mock test data for deep gap synthesis."""
        evidence_list = []
        for chunk in retrieved_chunks:
            evidence_list.append(
                EvidenceItem(
                    paper_id=chunk["paper_id"],
                    paper_title=chunk["paper_title"],
                    evidence_type="LIMITATION",
                    section_location="Discussion",
                    text_snippet=chunk["text"],
                    explanation="Provides direct evidence of the candidate gap.",
                )
            )

        # Ensure we have at least one mock evidence if chunks were empty
        if not evidence_list:
             # Use a valid paper ID if available in reverse alias map (e.g. from P1)
             paper_id = "00000000-0000-0000-0000-000000000000"
             if reverse_alias_map and "P1" in reverse_alias_map:
                 paper_id = reverse_alias_map["P1"]
                 
             evidence_list.append(
                EvidenceItem(
                    paper_id=paper_id,
                    paper_title="Mock Paper",
                    evidence_id="E1",
                    evidence_type="LIMITATION",
                    section_location="Unknown",
                    text_snippet="Fallback snippet.",
                    explanation="Fallback.",
                )
             )

        return StructuredResearchGap(
            title=candidate.title,
            category="METHODOLOGICAL",
            description=candidate.description,
            impact_score=0.85,
            supporting_evidence=evidence_list,
            suggested_directions=[
                "Evaluate model architecture on noisy multi-modal real-world benchmark datasets."
            ],
            gap_details=DeepResearchGapDetails(
                domain="Computer Science",
                subdomain="Machine Learning",
                problem_statement="The lack of evaluation on real datasets.",
                existing_literature_shows="Models perform well on synthetic data.",
                cross_paper_synthesis="Multiple papers cite this limitation.",
                what_is_missing="Real-world noisy evaluation.",
                why_this_matters="Crucial for deployment.",
                proposed_direction="Test on new datasets.",
                step_by_step_plan=["Step 1", "Step 2"],
                suggested_methodology="Empirical evaluation.",
                suggested_datasets=["Dataset A"],
                evaluation_metrics=["Accuracy", "F1"],
                expected_contribution="Improved robustness.",
                uncertainty_notes="Some papers claim partial robustness."
            )
        )

    # ------------------------------------------------------------------ #
    #  Prompt builders
    # ------------------------------------------------------------------ #

    def _build_prompt(self, context_text: str, paper_title: str) -> str:
        """Construct user prompt for LLM structured extraction."""
        return (
            f"Paper Title: {paper_title}\n\n"
            f"Paper Content / Context:\n{context_text}\n\n"
            "Extract structured research details in JSON format conforming to:\n"
            "{\n"
            '  "summary": "(string) Write a thorough executive summary covering the core research problem, '
            'the approach/methodology used, the key contributions and innovations, the main experimental results '
            'with specific metrics where available, and the significance of this work to the field",\n'
            '  "objectives": ["(list of strings) List ALL primary research objectives, questions, and hypotheses '
            'addressed by this paper. Be comprehensive — include both explicitly stated goals and implicit objectives '
            'evident from the methodology"],\n'
            '  "methodology": "(string) Describe the complete methodology in depth: the overall framework or architecture, '
            'key technical innovations, training or optimization procedure, experimental setup including baselines '
            'and comparison methods, datasets used and their characteristics, evaluation approach and metrics, '
            'and any novel techniques introduced",\n'
            '  "datasets": ["(list of strings) List ALL datasets, benchmarks, and data sources used or referenced. '
            'Include dataset names, sizes, and domains where mentioned"],\n'
            '  "algorithms": ["(list of strings) List ALL algorithms, models, architectures, frameworks, and '
            'key techniques used or compared against"],\n'
            '  "key_findings": ["(list of strings) List ALL key findings and results. Include specific quantitative '
            'metrics (accuracy, F1, BLEU, perplexity, etc.), performance comparisons with baselines, statistical '
            'significance, ablation study results, and any notable observations"],\n'
            '  "limitations": ["(list of strings) List ALL limitations — both those explicitly stated by the authors '
            'AND those identifiable from the methodology, experimental design, or scope of the study. '
            'Include computational constraints, data limitations, generalizability concerns, evaluation gaps"],\n'
            '  "future_work": ["(list of strings) List ALL future work directions suggested by the authors, '
            'plus any additional research directions implied by the identified limitations or gaps in the study"],\n'
            '  "research_context": {\n'
            '    "domain": "Primary research domain (e.g., Natural Language Processing, Computer Vision) or null if unclear",\n'
            '    "subdomain": "Specific subdomain (e.g., Text Generation, Object Detection) or null if unclear",\n'
            '    "research_problem": "Core research problem or question — describe what challenge this paper addresses and why it matters",\n'
            '    "research_task": "Specific task being solved (e.g., sentiment analysis, image segmentation) or null",\n'
            '    "methods": ["List ALL major methods, approaches, and techniques used"],\n'
            '    "application_area": "Application domain (e.g., healthcare, autonomous driving) or null",\n'
            '    "keywords": ["List important technical concepts, terms, and topics central to this paper"],\n'
            '    "domain_evidence": [\n'
            '      {"snippet": "Verbatim quote from paper supporting domain identification",\n'
            '       "explanation": "Why this snippet supports the domain identification"}\n'
            '    ]\n'
            '  }\n'
            "}\n\n"
            "CRITICAL INSTRUCTIONS:\n"
            "- Be COMPREHENSIVE. Extract ALL relevant information — do not artificially limit any list.\n"
            "- Include SPECIFIC quantitative results (numbers, percentages, scores) wherever the paper reports them.\n"
            "- For methodology, provide enough detail that a reader could understand the approach without reading the paper.\n"
            "- For limitations, include both what authors explicitly state AND what you can identify from the study design.\n"
            "- Infer domain ONLY from the paper content, NEVER from the filename or title alone.\n"
            "- Use null for any field where the paper does not provide sufficient evidence.\n"
            "- Include 2-3 domain_evidence items with verbatim quotes from the paper content that support the domain identification.\n"
            "- Do not invent or fabricate evidence snippets. Use actual text from the provided content."
        )

    def _build_candidate_gaps_prompt(self, project_name: str, multi_paper_context: str, max_candidates: Optional[int] = None) -> str:
        """Construct user prompt for LLM to propose candidate gaps (Stage 1)."""
        count_instruction = (
            f"Identify up to {max_candidates} high-level, distinct research gaps."
            if max_candidates
            else (
                "Identify ALL distinct, well-supported research gaps you can find across these papers. "
                "Do not artificially limit the number — include every genuine gap that is clearly supported "
                "by the analyzed literature. Quality over quantity: each gap must have real evidence from "
                "the papers, but do not hold back valid gaps just to keep the count low."
            )
        )

        return (
            f"Project Name: {project_name}\n\n"
            f"Multi-Paper Literature Synthesis Context:\n{multi_paper_context}\n\n"
            f"Based on the literature summaries above:\n{count_instruction}\n\n"
            "For each gap, formulate 2-4 specific semantic search queries that can be used to retrieve "
            "supporting evidence from the full text of the papers. The queries should target specific "
            "methodologies, limitations, results, datasets, or future work mentioned in the papers.\n\n"
            "Return a JSON object with schema:\n"
            "{\n"
            '  "summary": "(string) Comprehensive literature synthesis summary: describe the collective research landscape, '
            'key themes across papers, methodological approaches used, major findings, and the overall state of the field '
            'as reflected by these papers",\n'
            '  "candidate_gaps": [\n'
            "    {\n"
            '      "title": "Clear, descriptive gap title that captures the specific deficiency",\n'
            '      "description": "Thorough description explaining: (1) what the current literature has accomplished '
            'in this area, (2) what specific gap, deficiency, or unexplored direction exists, '
            '(3) which papers provide evidence for this gap, and (4) why addressing this gap would advance the field",\n'
            '      "search_queries": ["semantic query 1", "semantic query 2", "semantic query 3"]\n'
            "    }\n"
            "  ]\n"
            "}\n\n"
            "CONSTRAINTS:\n"
            "- Each gap must be genuinely grounded in the analyzed papers — do not invent gaps that aren't supported.\n"
            "- Gaps should be DISTINCT from each other — avoid overlapping or near-duplicate gaps.\n"
            "- Search queries must contain specific technical keywords to find relevant evidence in a vector search.\n"
            "- Consider gaps across categories: METHODOLOGICAL gaps, DATASET/EVALUATION gaps, RECURRING LIMITATIONS, and FUTURE WORK OPPORTUNITIES.\n"
            "- Look for cross-paper patterns: where multiple papers report similar limitations, or where one paper's approach could address another's weakness."
        )

    def _build_synthesize_deep_gap_prompt(self, candidate_gap: dict, retrieved_chunks_text: str) -> str:
        """Construct user prompt for deep evidence-grounded gap synthesis (Stage 2)."""
        return (
            f"Candidate Gap:\nTitle: {candidate_gap['title']}\nDescription: {candidate_gap['description']}\n\n"
            f"Retrieved Evidence Chunks (from full text of project papers):\n{retrieved_chunks_text}\n\n"
            "Synthesize a deep, evidence-grounded research gap using ONLY the provided retrieved chunks.\n"
            "Return a JSON object with the following schema. For EVERY field, provide thorough, substantive content — "
            "not brief placeholders. A researcher should be able to read this and understand exactly what the gap is, "
            "why it matters, and how to address it.\n\n"
            "{\n"
            '  "title": "Clear, specific title for the research gap",\n'
            '  "category": "METHODOLOGICAL | DATASET_EVALUATION | RECURRING_LIMITATION | FUTURE_WORK_OPPORTUNITY",\n'
            '  "description": "Detailed narrative description of the gap: what has been done, what is missing, '
            'which papers contribute evidence, and why this gap is significant. Write this as a coherent paragraph '
            'that a researcher could cite in a literature review",\n'
            '  "impact_score": "(float) Between 0.0 and 1.0 reflecting the severity and frequency of this gap across the papers (e.g. 0.4 for minor/rare, 0.6 for moderate, 0.9 for critical/frequent)",\n'
            '  "supporting_evidence": [\n'
            "    {\n"
            '      "paper_id": "exact Paper Alias (e.g., P1, P2) from retrieved chunks",\n'
            '      "evidence_id": "exact Evidence Alias (e.g., E1, E2) from retrieved chunks",\n'
            '      "evidence_type": "LIMITATION | FUTURE_WORK | METHODOLOGY | FINDING",\n'
            '      "explanation": "Detailed explanation of why this specific piece of evidence supports the gap — '
            'what does it demonstrate, what limitation does it reveal, or what direction does it suggest"\n'
            "    }\n"
            "  ],\n"
            '  "suggested_directions": ["List of concrete, actionable, novel research directions to address this gap. '
            'Each direction should be specific enough that a researcher knows what to investigate. '
            'Include innovative methodological ideas, not generic suggestions"],\n'
            '  "gap_details": {\n'
            '    "domain": "Primary research domain",\n'
            '    "subdomain": "Specific subdomain",\n'
            '    "problem_statement": "Clearly articulate the specific research problem or deficiency: '
            'what has been tried, what is insufficient, and what needs to be addressed. '
            'Ground this in the evidence from the retrieved chunks",\n'
            '    "existing_literature_shows": "Synthesize what the analyzed papers have collectively demonstrated, '
            'established, or achieved relevant to this gap. Reference specific findings, methods, '
            'and results from the papers",\n'
            '    "cross_paper_synthesis": "Compare and contrast how different papers relate to this gap: '
            'where they agree, where they diverge, what complementary evidence they provide, '
            'and how their collective findings point to this gap. This should read like a mini literature review",\n'
            '    "what_is_missing": "Precisely describe what is missing, insufficient, or unexplored. '
            'Be specific about the nature of the gap — is it a methodological limitation, '
            'a missing evaluation, an unexplored application, or an unaddressed challenge?",\n'
            '    "why_this_matters": "Explain the scientific and practical significance of addressing this gap. '
            'What impact would filling this gap have on the field? What downstream applications would benefit? '
            'Why should researchers prioritize this?",\n'
            '    "proposed_direction": "Propose a concrete, novel research direction to address this gap. '
            'Describe the approach in detail: what makes it distinct from existing work, '
            'what specific innovations it would introduce, and why it could succeed where current approaches fall short. '
            'Provide genuinely novel ideas — not generic platitudes",\n'
            '    "step_by_step_plan": ["Provide a detailed, actionable research plan with concrete steps '
            'a researcher could follow. Each step should be specific and actionable, '
            'e.g., Step 1: Collect and curate a dataset of X by doing Y..., '
            'Step 2: Implement a framework that combines Z with W..., etc."],\n'
            '    "suggested_methodology": "Recommend specific methodologies, frameworks, experimental designs, '
            'or technical approaches suitable for investigating this gap. Include enough detail '
            'that a researcher could use this as a starting point for their research design",\n'
            '    "suggested_datasets": ["Suggest specific, real datasets or data collection strategies. '
            'Include dataset names, sources, and why each is appropriate for this research"],\n'
            '    "evaluation_metrics": ["Recommend specific evaluation metrics, benchmarks, '
            'and success criteria to measure progress on this gap"],\n'
            '    "expected_contribution": "Describe the expected scientific contribution: '
            'what new knowledge, capabilities, or insights would this research produce? '
            'How would it advance the state of the art?",\n'
            '    "uncertainty_notes": "Honestly note any uncertainties, assumptions, or caveats. '
            'What aspects of this gap are well-established vs. speculative? '
            'Are there conflicting findings in the literature?"\n'
            "  }\n"
            "}\n\n"
            "CRITICAL CONSTRAINTS:\n"
            "- Reference specific Paper Aliases (P1, P2) and Evidence Aliases (E1, E2) when citing evidence.\n"
            "- Use precise academic wording: 'evidence-grounded research gaps and proposed research directions'.\n"
            "- DO NOT claim proven novelty or scientific correctness for the proposed direction.\n"
            "- DO NOT invent, fabricate, or hallucinate evidence, datasets, or metrics not found in the chunks.\n"
            "- If the retrieved chunks DO NOT provide enough evidence, use 'Not established by the analyzed papers.' or null.\n"
            "- Explicitly separate what papers state vs what is synthesized vs what is proposed.\n"
            "- Provide ACTIONABLE, NOVEL ideas in proposed_direction and step_by_step_plan — a researcher should "
            "read these and immediately understand what to do and how it differs from existing work."
        )

