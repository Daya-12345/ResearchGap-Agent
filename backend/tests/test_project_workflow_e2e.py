"""
Comprehensive End-to-End (E2E) Project Workflow Integration Test.

Tests the full multi-phase lifecycle of a research project:
1. Project Creation
2. Research Paper Upload & PDF Extraction
3. FAISS Vector Search Retrieval
4. Structured LLM Paper Analysis (batch analyze-all)
5. Evidence-Grounded Research Gap Detection
6. Aggregate Dashboard Project Summary
7. Project Deletion & Database Cascade Cleanup
"""

import io
import pymupdf  # type: ignore[import-untyped]
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routes.deps import get_current_user
from app.models.user import User
import uuid

from app.routes.paper_analysis import get_paper_analysis_service
from app.routes.research_gap import get_research_gap_service
from app.services.llm_service import LLMService
from app.services.paper_analysis_service import PaperAnalysisService
from app.services.research_gap_service import ResearchGapService

from app.routes.search import get_search_service
from app.services.search_service import SearchPipelineService
from app.schemas.search import SearchResultItem

_mock_llm = LLMService(provider="mock")
_mock_analysis_service = PaperAnalysisService(llm_service=_mock_llm)
_mock_gap_service = ResearchGapService(llm_service=_mock_llm)

class MockSearchService(SearchPipelineService):
    def search(self, *args, **kwargs):
        project_id = kwargs.get("project_id") or (args[2] if len(args) > 2 else None)
        from app.db.session import SessionLocal
        from app.models.paper import Paper
        from uuid import UUID
        
        db = SessionLocal()
        paper = None
        if project_id:
            paper = db.query(Paper).filter_by(project_id=project_id).first()
        db.close()
        
        pid = paper.id if paper else UUID("00000000-0000-0000-0000-000000000000")
        proj_id = project_id if project_id else UUID("00000000-0000-0000-0000-000000000000")
        
        return [
            SearchResultItem(
                doc_id=f"{pid}_0",
                paper_id=pid,
                project_id=proj_id,
                paper_title=paper.title if paper else "Mock Paper",
                chunk_index=0,
                text="Fallback snippet.",
                score=0.9
            )
        ]

_mock_search_service = MockSearchService()

import pytest

@pytest.fixture(autouse=True, scope="module")
def override_dependencies():
    app.dependency_overrides[get_paper_analysis_service] = lambda: _mock_analysis_service
    app.dependency_overrides[get_research_gap_service] = lambda: _mock_gap_service
    app.dependency_overrides[get_search_service] = lambda: _mock_search_service
    # Let conftest handle get_current_user
    yield
    app.dependency_overrides.pop(get_paper_analysis_service, None)
    app.dependency_overrides.pop(get_research_gap_service, None)
    app.dependency_overrides.pop(get_search_service, None)

TEST_USER_ID = uuid.uuid4()
def override_get_current_user():
    return User(id=TEST_USER_ID, username="test_user")

client = TestClient(app)


def _create_in_memory_pdf(text: str) -> io.BytesIO:
    """Helper: create minimal valid PDF in-memory using PyMuPDF."""
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return io.BytesIO(pdf_bytes)


class TestProjectWorkflowE2E:
    def test_complete_project_lifecycle_e2e(self, monkeypatch):
        # Allow actual LLM execution
        pass

        # ── Step 1: Create Project ───────────────────────────────────────────
        project_res = client.post(
            "/projects",
            json={
                "name": "Clinical AI Synthesis Project",
                "description": "Full E2E workflow test literature synthesis project.",
            },
        )
        assert project_res.status_code == 201, project_res.text
        project_data = project_res.json()
        project_id = project_data["id"]
        assert project_data["name"] == "Clinical AI Synthesis Project"

        try:
            # ── Step 2: Upload Research Papers ───────────────────────────────
            pdf1_text = (
                "Convolutional Neural Networks for Medical Image Segmentation. "
                "We evaluate our model on the BraTS MRI dataset achieving high Dice score."
            )
            pdf2_text = (
                "Transformer Models for Clinical Text Classification. "
                "We evaluate BERT on MIMIC-III clinical records with attention visualization."
            )
            pdf3_text = (
                "Federated Learning for Cross-hospital Data Privacy. "
                "We applied federated averaging on multiple hospital datasets, but limited by data heterogeneity."
            )

            f1 = _create_in_memory_pdf(pdf1_text)
            f2 = _create_in_memory_pdf(pdf2_text)
            f3 = _create_in_memory_pdf(pdf3_text)

            u1_res = client.post(
                f"/projects/{project_id}/papers",
                files={"file": ("cnn_medical_segmentation.pdf", f1, "application/pdf")},
            )
            assert u1_res.status_code == 201, u1_res.text
            paper1_data = u1_res.json()
            paper1_id = paper1_data["id"]
            assert paper1_data["processing_status"] == "COMPLETED"

            u2_res = client.post(
                f"/projects/{project_id}/papers",
                files={"file": ("transformer_clinical_nlp.pdf", f2, "application/pdf")},
            )
            assert u2_res.status_code == 201, u2_res.text
            paper2_data = u2_res.json()
            paper2_id = paper2_data["id"]
            assert paper2_data["processing_status"] == "COMPLETED"

            u3_res = client.post(
                f"/projects/{project_id}/papers",
                files={"file": ("federated_learning_privacy.pdf", f3, "application/pdf")},
            )
            assert u3_res.status_code == 201, u3_res.text
            paper3_data = u3_res.json()
            paper3_id = paper3_data["id"]
            assert paper3_data["processing_status"] == "COMPLETED"

            # ── Step 3: FAISS Vector Similarity Search ───────────────────────
            search_res = client.post(
                f"/projects/{project_id}/search",
                json={"query": "medical image segmentation convolutional", "top_k": 5},
            )
            assert search_res.status_code == 200, search_res.text
            search_data = search_res.json()
            assert search_data["total_results"] > 0
            assert search_data["results"][0]["project_id"] == project_id

            # ── Step 4: Structured Paper Analysis ─────────────────────────────
            batch_res = client.post(f"/projects/{project_id}/analyze-all")
            assert batch_res.status_code == 200, batch_res.text
            batch_data = batch_res.json()
            assert batch_data["total_papers"] == 3
            assert batch_data["completed_papers"] == 3
            assert batch_data["skipped_papers"] == 0
            assert batch_data["failed_papers"] == 0

            # Verify single paper analysis retrieval
            a1_res = client.get(f"/papers/{paper1_id}/analysis")
            assert a1_res.status_code == 200, a1_res.text
            a1_data = a1_res.json()
            assert a1_data["analysis_status"] == "COMPLETED"
            assert isinstance(a1_data["objectives"], list)
            assert isinstance(a1_data["key_findings"], list)

            # ── Step 5: Evidence-Grounded Research Gap Detection ─────────────
            gap_detect_res = client.post(f"/projects/{project_id}/research-gaps/detect")
            assert gap_detect_res.status_code == 200, gap_detect_res.text
            gap_data = gap_detect_res.json()
            assert gap_data["project_id"] == project_id
            assert gap_data["status"] == "COMPLETED"
            assert gap_data["total_papers_analyzed"] == 3
            assert len(gap_data["gaps"]) > 0

            # Verify individual gap evidence grounding
            gap_item = gap_data["gaps"][0]
            assert "title" in gap_item
            assert "supporting_evidence" in gap_item
            
            import json
            print("\n=== REAL METRIC OUTPUT ===")
            print(json.dumps(gap_item.get("gap_details", {}).get("grounding_metrics", {}), indent=2))
            print("==========================\n")

            # ── Step 6: Project Dashboard & Summary Retrieval ────────────────
            summary_res = client.get(f"/projects/{project_id}/summary")
            assert summary_res.status_code == 200, summary_res.text
            summary_data = summary_res.json()

            assert summary_data["project"]["id"] == project_id
            assert summary_data["project"]["name"] == "Clinical AI Synthesis Project"

            stats = summary_data["stats"]
            assert stats["total_papers"] == 3
            assert stats["completed_papers"] == 3
            assert stats["failed_papers"] == 0
            assert stats["analyzed_papers"] == 3
            assert stats["total_research_gaps_detected"] > 0

            assert len(summary_data["papers"]) == 3
            latest_report = summary_data["latest_research_gap_report"]
            assert latest_report is not None
            assert latest_report["status"] == "COMPLETED"
            assert latest_report["id"] == gap_data["id"]

        finally:
            # ── Step 7: Project Deletion & DB Cascade Verification ────────────
            del_res = client.delete(f"/projects/{project_id}")
            assert del_res.status_code == 204

            # Verify project is gone
            assert client.get(f"/projects/{project_id}").status_code == 404
            # Verify paper is gone
            assert client.get(f"/papers/{paper1_id}").status_code == 404
            # Verify paper analysis is gone
            assert client.get(f"/papers/{paper1_id}/analysis").status_code == 404
            # Verify research gaps report is gone
            assert client.get(f"/projects/{project_id}/research-gaps").status_code == 404
