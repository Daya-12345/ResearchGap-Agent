"""
Unit tests for LLMService.
Tests cover mock, ollama, and env-var configuration providers.
All Ollama tests use mocked HTTP responses; no live Ollama server required.
"""

import json
from typing import Any
from unittest.mock import patch, MagicMock

import httpx
import pytest

from app.schemas.paper_analysis import ResearchContext, StructuredPaperExtraction
from app.schemas.research_gap import (
    CandidateGapReport,
    StructuredResearchGapReport,
    StructuredResearchGap,
)
from app.services.llm_service import LLMService


class TestLLMServiceMock:
    """Tests for the mock provider (deterministic, no external calls)."""

    def test_mock_provider_initialization_and_extraction(self):
        service = LLMService(provider="mock")
        assert service.provider == "mock"

        result = service.extract_structured_analysis(
            context_text="Sample text content", paper_title="Test Neural Paper"
        )

        assert isinstance(result, StructuredPaperExtraction)
        assert result.summary is not None
        assert "Test Neural Paper" in result.summary
        assert isinstance(result.objectives, list)
        assert len(result.objectives) > 0
        assert isinstance(result.datasets, list)
        assert isinstance(result.algorithms, list)

    def test_mock_provider_returns_research_context_with_evidence(self):
        service = LLMService(provider="mock")
        result = service.extract_structured_analysis(
            context_text="Sample text", paper_title="Domain Test Paper"
        )

        assert result.research_context is not None
        rc = result.research_context
        assert isinstance(rc, ResearchContext)
        assert rc.domain is not None
        assert rc.subdomain is not None
        assert isinstance(rc.methods, list)
        assert isinstance(rc.keywords, list)
        assert isinstance(rc.domain_evidence, list)
        assert len(rc.domain_evidence) > 0
        assert rc.domain_evidence[0].snippet is not None
        assert rc.domain_evidence[0].explanation is not None

    def test_structured_paper_extraction_schema_defaults(self):
        extraction = StructuredPaperExtraction()
        assert extraction.summary is None
        assert extraction.methodology is None
        assert extraction.objectives == []
        assert extraction.datasets == []
        assert extraction.algorithms == []
        assert extraction.key_findings == []
        assert extraction.limitations == []
        assert extraction.future_work == []
        assert extraction.research_context is None

    def test_env_var_key_loading(self, monkeypatch):
        monkeypatch.setenv("LLM_PROVIDER", "mock")
        monkeypatch.setenv("OPENAI_API_KEY", "test-key-12345")
        monkeypatch.setenv("LLM_MODEL", "gpt-4o-mini")

        service = LLMService()
        assert service.api_key == "test-key-12345"
        assert service.model == "gpt-4o-mini"


class TestLLMServiceOllamaInit:
    """Tests for Ollama provider initialization and configuration."""

    def test_ollama_provider_initialization_defaults(self, monkeypatch):
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        monkeypatch.delenv("OLLAMA_MODEL", raising=False)
        monkeypatch.delenv("OLLAMA_BASE_URL", raising=False)

        service = LLMService(provider="ollama")
        assert service.provider == "ollama"
        assert service.model == "qwen2.5:7b"
        assert service.ollama_base_url == "http://localhost:11434"

    def test_ollama_provider_from_env(self, monkeypatch):
        monkeypatch.setenv("LLM_PROVIDER", "ollama")
        monkeypatch.setenv("OLLAMA_MODEL", "phi3:latest")
        monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)

        service = LLMService()
        assert service.provider == "ollama"
        assert service.model == "phi3:latest"
        assert service.ollama_base_url == "http://127.0.0.1:11434"

    def test_ollama_base_url_trailing_slash_stripped(self):
        service = LLMService(provider="ollama", ollama_base_url="http://localhost:11434/")
        assert service.ollama_base_url == "http://localhost:11434"

    def test_ollama_constructor_arg_override(self):
        service = LLMService(
            provider="ollama",
            model="custom-model:v2",
            ollama_base_url="http://myhost:9999",
        )
        assert service.model == "custom-model:v2"
        assert service.ollama_base_url == "http://myhost:9999"


class TestLLMServiceGroqInit:
    """Tests for Groq provider initialization and configuration."""

    def test_groq_provider_initialization_defaults(self, monkeypatch):
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        monkeypatch.delenv("GROQ_API_KEY", raising=False)
        monkeypatch.delenv("GROQ_MODEL", raising=False)
        monkeypatch.delenv("GROQ_BASE_URL", raising=False)

        service = LLMService(provider="groq")
        assert service.provider == "groq"
        assert service.model == "openai/gpt-oss-120b"
        assert service.base_url == "https://api.groq.com/openai/v1"

    def test_groq_provider_from_env(self, monkeypatch):
        monkeypatch.setenv("LLM_PROVIDER", "groq")
        monkeypatch.setenv("GROQ_API_KEY", "gsk_test123")
        monkeypatch.setenv("GROQ_MODEL", "openai/gpt-oss-120b")

        service = LLMService()
        assert service.provider == "groq"
        assert service.api_key == "gsk_test123"
        assert service.model == "openai/gpt-oss-120b"


class TestLLMServiceOllamaExtraction:
    """Tests for structured paper extraction via the Ollama provider."""

    @staticmethod
    def _mock_ollama_stream(content_json: Any, status_code: int = 200) -> MagicMock:
        """Helper to build a mocked httpx.stream response context manager matching Ollama /api/chat format."""
        if content_json == "":
            chunk_line = json.dumps({"model": "qwen2.5:7b", "message": {"role": "assistant", "content": ""}, "done": True})
        elif isinstance(content_json, dict):
            chunk_line = json.dumps({"model": "qwen2.5:7b", "message": {"role": "assistant", "content": json.dumps(content_json)}, "done": True})
        else:
            chunk_line = json.dumps({"model": "qwen2.5:7b", "message": {"role": "assistant", "content": str(content_json)}, "done": True})

        mock_resp = MagicMock()
        mock_resp.status_code = status_code
        mock_resp.text = status_code != 200 and "HTTP 500 Internal Server Error" or ""
        mock_resp.iter_lines.return_value = [chunk_line]

        cm = MagicMock()
        cm.__enter__.return_value = mock_resp
        return cm

    def test_ollama_extraction_success(self):
        """Verify Ollama extraction parses valid JSON into StructuredPaperExtraction."""
        mock_extraction = {
            "summary": "A study on transformer architectures.",
            "objectives": ["Improve attention efficiency"],
            "methodology": "Sparse attention mechanism",
            "datasets": ["WikiText-103"],
            "algorithms": ["Sparse Transformer"],
            "key_findings": ["20% speedup on long sequences"],
            "limitations": ["Limited to English corpora"],
            "future_work": ["Extend to multilingual settings"],
        }

        service = LLMService(provider="ollama")

        with patch("httpx.stream", return_value=self._mock_ollama_stream(mock_extraction)):
            result = service.extract_structured_analysis(
                context_text="Full paper text here...",
                paper_title="Efficient Sparse Transformers",
            )

        assert isinstance(result, StructuredPaperExtraction)
        assert result.summary == "A study on transformer architectures."
        assert result.objectives == ["Improve attention efficiency"]
        assert result.methodology == "Sparse attention mechanism"
        assert result.datasets == ["WikiText-103"]
        assert result.algorithms == ["Sparse Transformer"]
        assert result.key_findings == ["20% speedup on long sequences"]
        assert result.limitations == ["Limited to English corpora"]
        assert result.future_work == ["Extend to multilingual settings"]

    def test_ollama_extraction_with_research_context(self):
        """Verify Ollama extraction parses research_context with evidence."""
        mock_extraction = {
            "summary": "NLP study on text generation.",
            "objectives": ["Controlled generation"],
            "methodology": "Transformer-based LM",
            "datasets": ["C4"],
            "algorithms": ["GPT-2"],
            "key_findings": ["Better control"],
            "limitations": ["English only"],
            "future_work": ["Multilingual"],
            "research_context": {
                "domain": "Natural Language Processing",
                "subdomain": "Text Generation",
                "research_problem": "Controlled language generation",
                "research_task": "Conditional text generation",
                "methods": ["Transformer-based language models"],
                "application_area": "Scientific text generation",
                "keywords": ["NLP", "text generation", "transformers"],
                "domain_evidence": [
                    {
                        "snippet": "We propose a controlled generation approach using transformer language models.",
                        "explanation": "This indicates the paper focuses on NLP and text generation.",
                    }
                ],
            },
        }

        service = LLMService(provider="ollama")

        with patch("httpx.stream", return_value=self._mock_ollama_stream(mock_extraction)):
            result = service.extract_structured_analysis(
                context_text="Full paper text...",
                paper_title="Controlled Text Generation",
            )

        assert isinstance(result, StructuredPaperExtraction)
        assert result.research_context is not None
        rc = result.research_context
        assert rc.domain == "Natural Language Processing"
        assert rc.subdomain == "Text Generation"
        assert rc.research_problem == "Controlled language generation"
        assert rc.research_task == "Conditional text generation"
        assert rc.methods == ["Transformer-based language models"]
        assert rc.application_area == "Scientific text generation"
        assert len(rc.domain_evidence) == 1
        assert rc.domain_evidence[0].snippet is not None

    def test_ollama_extraction_missing_research_context(self):
        """Verify null research_context when LLM omits it."""
        mock_extraction = {
            "summary": "A basic study.",
            "objectives": [],
            "methodology": None,
            "datasets": [],
            "algorithms": [],
            "key_findings": [],
            "limitations": [],
            "future_work": [],
        }

        service = LLMService(provider="ollama")

        with patch("httpx.stream", return_value=self._mock_ollama_stream(mock_extraction)):
            result = service.extract_structured_analysis(
                context_text="Minimal content",
                paper_title="Vague Paper",
            )

        assert isinstance(result, StructuredPaperExtraction)
        assert result.research_context is None

    def test_ollama_extraction_with_null_domain_fields(self):
        """Verify research_context with null domain fields is handled cleanly."""
        mock_extraction = {
            "summary": "Study.",
            "objectives": [],
            "methodology": None,
            "datasets": [],
            "algorithms": [],
            "key_findings": [],
            "limitations": [],
            "future_work": [],
            "research_context": {
                "domain": None,
                "subdomain": None,
                "research_problem": None,
                "research_task": None,
                "methods": [],
                "application_area": None,
                "keywords": [],
                "domain_evidence": [],
            },
        }

        service = LLMService(provider="ollama")

        with patch("httpx.stream", return_value=self._mock_ollama_stream(mock_extraction)):
            result = service.extract_structured_analysis(
                context_text="Unclear content",
                paper_title="Unclear Paper",
            )

        assert isinstance(result, StructuredPaperExtraction)
        assert result.research_context is not None
        assert result.research_context.domain is None
        assert result.research_context.subdomain is None
        assert result.research_context.methods == []
        assert result.research_context.domain_evidence == []

    def test_ollama_extraction_with_optional_nulls(self):
        """Verify null/missing fields are handled with Pydantic defaults."""
        mock_extraction = {
            "summary": None,
            "objectives": [],
            "methodology": None,
            "datasets": [],
            "algorithms": [],
            "key_findings": [],
            "limitations": [],
            "future_work": [],
        }

        service = LLMService(provider="ollama")

        with patch("httpx.stream", return_value=self._mock_ollama_stream(mock_extraction)):
            result = service.extract_structured_analysis(
                context_text="Minimal content",
                paper_title="Sparse Paper",
            )

        assert isinstance(result, StructuredPaperExtraction)
        assert result.summary is None
        assert result.objectives == []


class TestLLMServiceOllamaGapDetection:
    """Tests for research gap detection via the Ollama provider."""

    _PAPER_ID = "11111111-1111-1111-1111-111111111111"

    @staticmethod
    def _mock_ollama_stream(content_json: Any, status_code: int = 200) -> MagicMock:
        if content_json == "":
            chunk_line = json.dumps({"model": "qwen2.5:7b", "message": {"role": "assistant", "content": ""}, "done": True})
        elif isinstance(content_json, dict):
            chunk_line = json.dumps({"model": "qwen2.5:7b", "message": {"role": "assistant", "content": json.dumps(content_json)}, "done": True})
        else:
            chunk_line = json.dumps({"model": "qwen2.5:7b", "message": {"role": "assistant", "content": str(content_json)}, "done": True})

        mock_resp = MagicMock()
        mock_resp.status_code = status_code
        mock_resp.text = status_code != 200 and "HTTP 500 Internal Server Error" or ""
        mock_resp.iter_lines.return_value = [chunk_line]

        cm = MagicMock()
        cm.__enter__.return_value = mock_resp
        return cm

    def test_detect_candidate_gaps_success(self):
        """Verify Ollama parses valid JSON into CandidateGapReport."""
        mock_report = {
            "summary": "Cross-paper analysis identified methodological gaps.",
            "candidate_gaps": [
                {
                    "title": "Missing real-world evaluation",
                    "description": "Models not tested on real-world data.",
                    "search_queries": ["real-world data evaluation"]
                }
            ],
        }

        service = LLMService(provider="ollama")

        with patch("httpx.stream", return_value=self._mock_ollama_stream(mock_report)):
            result = service.detect_candidate_gaps(
                project_name="Test Project",
                multi_paper_context="Context...",
                max_candidates=2
            )

        assert isinstance(result, CandidateGapReport)
        assert result.summary == "Cross-paper analysis identified methodological gaps."
        assert len(result.candidate_gaps) == 1
        assert result.candidate_gaps[0].title == "Missing real-world evaluation"
        assert result.candidate_gaps[0].search_queries == ["real-world data evaluation"]

    def test_synthesize_deep_gap_success(self):
        """Verify Ollama parses valid JSON into StructuredResearchGap."""
        mock_gap = {
            "title": "Deep Gap",
            "category": "METHODOLOGICAL",
            "description": "Deep desc",
            "impact_score": 0.9,
            "supporting_evidence": [
                {
                    "paper_id": "P1",
                    "evidence_id": "E1",
                    "evidence_type": "LIMITATION",
                    "explanation": "Explains limitation"
                }
            ],
            "suggested_directions": ["Evaluate on real-world clinical data."],
            "gap_details": {
                "domain": "AI",
                "subdomain": "ML",
                "problem_statement": "prob",
                "existing_literature_shows": "lit",
                "cross_paper_synthesis": "synth",
                "what_is_missing": "missing",
                "why_this_matters": "matters",
                "proposed_direction": "dir",
                "step_by_step_plan": ["step 1"],
                "suggested_methodology": "meth",
                "suggested_datasets": ["ds"],
                "evaluation_metrics": ["acc"],
                "expected_contribution": "contrib",
                "uncertainty_notes": "notes"
            }
        }
        
        from app.schemas.research_gap import CandidateGap
        candidate = CandidateGap(
            title="Candidate", 
            description="Desc", 
            search_queries=["query"]
        )

        service = LLMService(provider="ollama")

        with patch("httpx.stream", return_value=self._mock_ollama_stream(mock_gap)):
            result = service.synthesize_deep_gap(
                candidate_gap=candidate,
                retrieved_chunks=[{"paper_id": self._PAPER_ID, "paper_title": "Paper A", "text": "Only evaluated on synthetic benchmarks."}],
                alias_map={self._PAPER_ID: "P1"},
                reverse_alias_map={"P1": self._PAPER_ID}
            )

        assert isinstance(result, StructuredResearchGap)
        assert result.title == "Deep Gap"
        assert result.impact_score == 0.9
        assert len(result.supporting_evidence) == 1
        assert str(result.supporting_evidence[0].paper_id) == self._PAPER_ID
        assert result.gap_details is not None

    def test_synthesize_deep_gap_rejects_unknown_alias(self):
        """Verify unknown or hallucinated alias like P4 is rejected cleanly without erroring."""
        mock_gap = {
            "title": "Deep Gap",
            "category": "METHODOLOGICAL",
            "description": "Deep desc",
            "impact_score": 0.9,
            "supporting_evidence": [
                {
                    "paper_id": "P4",  # Hallucinated / unknown alias
                    "evidence_id": "E99", # Hallucinated / unknown alias
                    "evidence_type": "LIMITATION",
                    "explanation": "Explains limitation"
                }
            ],
            "suggested_directions": [],
        }
        
        from app.schemas.research_gap import CandidateGap
        candidate = CandidateGap(
            title="Candidate", 
            description="Desc", 
            search_queries=["query"]
        )

        service = LLMService(provider="ollama")

        with patch("httpx.stream", return_value=self._mock_ollama_stream(mock_gap)):
            result = service.synthesize_deep_gap(
                candidate_gap=candidate,
                retrieved_chunks=[{"paper_id": self._PAPER_ID, "paper_title": "Paper A", "text": "Real snippet."}],
                alias_map={self._PAPER_ID: "P1"},
                reverse_alias_map={"P1": self._PAPER_ID}
            )

        assert isinstance(result, StructuredResearchGap)
        # It shouldn't drop it here anymore, but returns it with invalid real_uuid or text_snippet
        assert len(result.supporting_evidence) == 1
        assert str(result.supporting_evidence[0].paper_id) == "00000000-0000-0000-0000-000000000000"
        assert result.supporting_evidence[0].text_snippet == ""

    def test_detect_candidate_gaps_raises_on_invalid_json(self):
        """When Ollama returns unparseable JSON for candidate gap detection, raise ValueError."""
        service = LLMService(provider="ollama")

        with patch("httpx.stream", return_value=self._mock_ollama_stream("Not valid JSON")):
            with pytest.raises(ValueError, match="Candidate gap detection error"):
                service.detect_candidate_gaps(
                    project_name="Test Project",
                    multi_paper_context="Context...",
                )


class TestLLMServiceOllamaErrors:
    """Tests for Ollama provider error handling."""

    def test_ollama_connection_error(self):
        """Verify clear error when Ollama server is unreachable."""
        service = LLMService(provider="ollama")

        with patch("httpx.stream", side_effect=httpx.ConnectError("Connection refused")):
            with pytest.raises(ValueError, match="Cannot connect to Ollama server"):
                service.extract_structured_analysis(
                    context_text="Some text",
                    paper_title="Test Paper",
                )

    def test_ollama_timeout_error(self):
        """Verify clear error when Ollama request times out."""
        service = LLMService(provider="ollama")

        with patch("httpx.stream", side_effect=httpx.ReadTimeout("Read timed out")):
            with pytest.raises(ValueError, match="Ollama extraction error"):
                service.extract_structured_analysis(
                    context_text="Some text",
                    paper_title="Test Paper",
                )

    def test_ollama_http_500_error(self):
        """Verify error on Ollama HTTP 500 response."""
        service = LLMService(provider="ollama")

        with patch("httpx.stream", return_value=TestLLMServiceOllamaExtraction._mock_ollama_stream("Error", status_code=500)):
            with pytest.raises(ValueError, match="HTTP 500"):
                service.extract_structured_analysis(
                    context_text="Some text",
                    paper_title="Test Paper",
                )

    def test_ollama_empty_response_content(self):
        """Verify error when Ollama returns empty content."""
        service = LLMService(provider="ollama")

        with patch("httpx.stream", return_value=TestLLMServiceOllamaExtraction._mock_ollama_stream("")):
            with pytest.raises(ValueError, match="empty response"):
                service.extract_structured_analysis(
                    context_text="Some text",
                    paper_title="Test Paper",
                )

    def test_ollama_extraction_invalid_json_raises(self):
        """Verify ValueError when Ollama returns non-JSON content for extraction."""
        service = LLMService(provider="ollama")

        with patch("httpx.stream", return_value=TestLLMServiceOllamaExtraction._mock_ollama_stream("Not JSON")):
            with pytest.raises(ValueError):
                service.extract_structured_analysis(
                    context_text="Some text",
                    paper_title="Test Paper",
                )


class TestCleanJsonResponse:
    """Tests for _clean_json_response static utility."""

    def test_plain_json_passthrough(self):
        raw = '{"summary": "test"}'
        assert LLMService._clean_json_response(raw) == '{"summary": "test"}'

    def test_strips_json_code_fence(self):
        raw = '```json\n{"summary": "test"}\n```'
        assert LLMService._clean_json_response(raw) == '{"summary": "test"}'

    def test_strips_plain_code_fence(self):
        raw = '```\n{"key": "value"}\n```'
        assert LLMService._clean_json_response(raw) == '{"key": "value"}'

    def test_strips_whitespace(self):
        raw = '  \n  {"key": "value"}  \n  '
        assert LLMService._clean_json_response(raw) == '{"key": "value"}'

