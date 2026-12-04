"""
Integration tests for backend Paper Analysis REST API routes.
"""

import io
from uuid import uuid4

import pymupdf  # type: ignore[import-untyped]
from fastapi.testclient import TestClient

from app.db.base import Base
from app.db.session import engine
from app.main import app
from app.routes.paper_analysis import get_paper_analysis_service
from app.services.llm_service import LLMService
from app.services.paper_analysis_service import PaperAnalysisService

Base.metadata.create_all(bind=engine)

_mock_analysis_service = PaperAnalysisService(llm_service=LLMService(provider="mock"))
import pytest
@pytest.fixture(autouse=True, scope="module")
def override_analysis_dependencies():
    app.dependency_overrides[get_paper_analysis_service] = lambda: _mock_analysis_service
    yield
    app.dependency_overrides.pop(get_paper_analysis_service, None)

client = TestClient(app)

# Create test user and get auth token
_test_username = f"analysis_route_test_{uuid4().hex[:8]}"
_test_password = "testpass123"
_signup_res = client.post("/auth/signup", json={"username": _test_username, "password": _test_password})
_login_res = client.post("/auth/login", data={"username": _test_username, "password": _test_password})
_auth_token = _login_res.json()["access_token"]
_auth_headers = {"Authorization": f"Bearer {_auth_token}"}


def _create_test_project() -> str:
    """Helper: create a project and return its ID string."""
    response = client.post(
        "/projects",
        json={"name": "Analysis Route Test Project", "description": "For analysis API tests"},
        headers=_auth_headers,
    )
    assert response.status_code == 201
    return response.json()["id"]


def _create_test_pdf(text: str = "Sample research paper content for analysis") -> io.BytesIO:
    """Helper: create a minimal valid PDF in-memory using PyMuPDF."""
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return io.BytesIO(pdf_bytes)


def _cleanup_project(project_id: str):
    """Helper: delete a project."""
    client.delete(f"/projects/{project_id}", headers=_auth_headers)


class TestPaperAnalysisAPIRoutes:
    def test_analyze_nonexistent_paper_returns_404(self):
        fake_id = str(uuid4())
        response = client.post(f"/papers/{fake_id}/analyze", headers=_auth_headers)
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_get_nonexistent_paper_analysis_returns_404(self):
        fake_id = str(uuid4())
        response = client.get(f"/papers/{fake_id}/analysis", headers=_auth_headers)
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_upload_paper_and_trigger_analysis_end_to_end(self):
        project_id = _create_test_project()
        try:
            # 1. Upload PDF paper
            pdf_file = _create_test_pdf("Neural network architectures for literature analysis.")
            files = {"file": ("analysis_sample.pdf", pdf_file, "application/pdf")}
            upload_res = client.post(f"/projects/{project_id}/papers", files=files, headers=_auth_headers)
            assert upload_res.status_code == 201
            paper_id = upload_res.json()["id"]

            # 2. Trigger paper analysis
            analyze_res = client.post(f"/papers/{paper_id}/analyze", headers=_auth_headers)
            assert analyze_res.status_code == 200
            data = analyze_res.json()

            assert data["paper_id"] == paper_id
            assert data["analysis_status"] == "COMPLETED"
            assert data["summary"] is not None
            assert isinstance(data["objectives"], list)
            assert isinstance(data["datasets"], list)
            assert isinstance(data["algorithms"], list)
            assert isinstance(data["key_findings"], list)

            # 3. Retrieve paper analysis
            get_res = client.get(f"/papers/{paper_id}/analysis", headers=_auth_headers)
            assert get_res.status_code == 200
            get_data = get_res.json()
            assert get_data["id"] == data["id"]
            assert get_data["analysis_status"] == "COMPLETED"
        finally:
            _cleanup_project(project_id)

    def test_batch_analyze_all_project_papers_route(self):
        project_id = _create_test_project()
        try:
            # Upload 2 papers
            f1 = _create_test_pdf("Paper 1: Deep learning models.")
            f2 = _create_test_pdf("Paper 2: Reinforcement learning models.")
            client.post(f"/projects/{project_id}/papers", files={"file": ("p1.pdf", f1, "application/pdf")}, headers=_auth_headers)
            client.post(f"/projects/{project_id}/papers", files={"file": ("p2.pdf", f2, "application/pdf")}, headers=_auth_headers)

            # Trigger batch analysis
            batch_res = client.post(f"/projects/{project_id}/analyze-all", headers=_auth_headers)
            assert batch_res.status_code == 200
            b_data = batch_res.json()

            assert b_data["project_id"] == project_id
            assert b_data["total_papers"] == 2
            assert b_data["completed_papers"] == 2
            assert b_data["skipped_papers"] == 0
            assert b_data["failed_papers"] == 0
            assert len(b_data["results"]) == 2
        finally:
            _cleanup_project(project_id)

    def test_analyze_paper_response_includes_research_context(self):
        """Verify API response includes research_context with domain data."""
        project_id = _create_test_project()
        try:
            pdf_file = _create_test_pdf("Transformer architectures for scientific text generation.")
            files = {"file": ("domain_test.pdf", pdf_file, "application/pdf")}
            upload_res = client.post(f"/projects/{project_id}/papers", files=files, headers=_auth_headers)
            assert upload_res.status_code == 201
            paper_id = upload_res.json()["id"]

            analyze_res = client.post(f"/papers/{paper_id}/analyze", headers=_auth_headers)
            assert analyze_res.status_code == 200
            data = analyze_res.json()

            assert data["analysis_status"] == "COMPLETED"
            assert "research_context" in data
            rc = data["research_context"]
            assert rc is not None
            assert "domain" in rc
            assert "subdomain" in rc
            assert "domain_evidence" in rc
            assert isinstance(rc["domain_evidence"], list)

            # Verify GET also returns research_context
            get_res = client.get(f"/papers/{paper_id}/analysis", headers=_auth_headers)
            assert get_res.status_code == 200
            get_data = get_res.json()
            assert get_data["research_context"] is not None
        finally:
            _cleanup_project(project_id)

    def test_backward_compat_null_research_context_api(self):
        """Verify API handles existing analysis with null research_context."""
        project_id = _create_test_project()
        try:
            pdf_file = _create_test_pdf("Legacy paper content.")
            files = {"file": ("legacy.pdf", pdf_file, "application/pdf")}
            upload_res = client.post(f"/projects/{project_id}/papers", files=files, headers=_auth_headers)
            assert upload_res.status_code == 201
            paper_id = upload_res.json()["id"]

            # First analyze to create the record
            analyze_res = client.post(f"/papers/{paper_id}/analyze", headers=_auth_headers)
            assert analyze_res.status_code == 200

            # Manually set research_context to None in DB to simulate legacy data
            from app.db.session import SessionLocal
            from app.models.paper_analysis import PaperAnalysis
            from uuid import UUID
            db = SessionLocal()
            try:
                analysis = db.query(PaperAnalysis).filter(PaperAnalysis.paper_id == UUID(paper_id)).first()
                analysis.research_context = None
                db.commit()
            finally:
                db.close()

            # Verify GET returns null research_context without error
            get_res = client.get(f"/papers/{paper_id}/analysis", headers=_auth_headers)
            assert get_res.status_code == 200
            get_data = get_res.json()
            assert get_data["research_context"] is None
            assert get_data["analysis_status"] == "COMPLETED"
        finally:
            _cleanup_project(project_id)


