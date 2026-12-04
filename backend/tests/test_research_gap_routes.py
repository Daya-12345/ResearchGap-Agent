"""
Integration tests for backend Research Gap Detection REST API routes.
"""

import io
from uuid import uuid4
import pytest

import pymupdf  # type: ignore[import-untyped]
from fastapi.testclient import TestClient

from app.main import app

from app.routes.paper_analysis import get_paper_analysis_service
from app.routes.research_gap import get_research_gap_service
from app.services.llm_service import LLMService
from app.services.paper_analysis_service import PaperAnalysisService
from app.services.research_gap_service import ResearchGapService

# Override dependencies to use mock LLM provider in tests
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

@pytest.fixture(autouse=True, scope="module")
def override_dependencies():
    app.dependency_overrides[get_paper_analysis_service] = lambda: _mock_analysis_service
    app.dependency_overrides[get_research_gap_service] = lambda: _mock_gap_service
    app.dependency_overrides[get_search_service] = lambda: _mock_search_service
    yield
    app.dependency_overrides.pop(get_paper_analysis_service, None)
    app.dependency_overrides.pop(get_research_gap_service, None)
    app.dependency_overrides.pop(get_search_service, None)

client = TestClient(app)


def _create_test_project() -> str:
    """Helper: create a project and return its ID string."""
    response = client.post(
        "/projects",
        json={"name": "Gap Route Test Project", "description": "For gap detection route tests"},
    )
    assert response.status_code == 201
    return response.json()["id"]


def _create_test_pdf(text: str = "Sample content for gap detection") -> io.BytesIO:
    """Helper: create a minimal valid PDF in-memory using PyMuPDF."""
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return io.BytesIO(pdf_bytes)


def _cleanup_project(project_id: str):
    """Helper: delete a project."""
    client.delete(f"/projects/{project_id}")


class TestResearchGapAPIRoutes:
    def test_detect_nonexistent_project_returns_404(self):
        fake_id = str(uuid4())
        response = client.post(f"/projects/{fake_id}/research-gaps/detect")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_get_latest_report_nonexistent_project_returns_404(self):
        fake_id = str(uuid4())
        response = client.get(f"/projects/{fake_id}/research-gaps")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_detect_fewer_than_2_papers_returns_400(self):
        project_id = _create_test_project()
        try:
            # Upload 1 paper only
            f1 = _create_test_pdf("Single paper content.")
            u_res = client.post(f"/projects/{project_id}/papers", files={"file": ("p1.pdf", f1, "application/pdf")})
            paper_id = u_res.json()["id"]

            # Analyze single paper
            client.post(f"/papers/{paper_id}/analyze")

            # Detect gaps must fail with 400
            detect_res = client.post(f"/projects/{project_id}/research-gaps/detect")
            assert detect_res.status_code == 400
            assert "at least 2 analyzed papers" in detect_res.json()["detail"].lower()
        finally:
            _cleanup_project(project_id)

    def test_detect_and_get_research_gaps_end_to_end(self):
        project_id = _create_test_project()
        try:
            # 1. Upload 2 PDF papers
            f1 = _create_test_pdf("Paper 1: Deep learning vision networks evaluated on synthetic images.")
            f2 = _create_test_pdf("Paper 2: Transformer language models evaluated on clean synthetic text.")
            client.post(f"/projects/{project_id}/papers", files={"file": ("p1.pdf", f1, "application/pdf")})
            client.post(f"/projects/{project_id}/papers", files={"file": ("p2.pdf", f2, "application/pdf")})

            # 2. Batch analyze all papers in project
            batch_res = client.post(f"/projects/{project_id}/analyze-all")
            assert batch_res.status_code == 200
            assert batch_res.json()["completed_papers"] == 2

            # 3. Detect research gaps
            detect_res = client.post(f"/projects/{project_id}/research-gaps/detect")
            assert detect_res.status_code == 200
            report_data = detect_res.json()

            assert report_data["project_id"] == project_id
            assert report_data["status"] == "COMPLETED"
            assert report_data["total_papers_analyzed"] == 2
            assert len(report_data["gaps"]) > 0

            gap_item = report_data["gaps"][0]
            assert "title" in gap_item
            assert "supporting_evidence" in gap_item
            assert len(gap_item["supporting_evidence"]) > 0

            # 4. Get latest research gap report
            latest_res = client.get(f"/projects/{project_id}/research-gaps")
            assert latest_res.status_code == 200
            assert latest_res.json()["id"] == report_data["id"]

            # 5. Get single gap by ID
            gap_id = gap_item["id"]
            single_gap_res = client.get(f"/projects/{project_id}/research-gaps/{gap_id}")
            assert single_gap_res.status_code == 200
            assert single_gap_res.json()["id"] == gap_id
            assert single_gap_res.json()["title"] == gap_item["title"]
        finally:
            _cleanup_project(project_id)
