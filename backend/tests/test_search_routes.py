"""
Integration tests for backend Semantic Search REST API routes.
"""

import io
from uuid import uuid4

import pymupdf  # type: ignore[import-untyped]
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _create_test_project() -> str:
    """Helper: create a project and return its ID string."""
    response = client.post(
        "/projects",
        json={"name": "Search Test Project", "description": "For semantic search route tests"},
    )
    assert response.status_code == 201
    return response.json()["id"]


def _create_test_pdf(text: str = "Sample content for semantic search") -> io.BytesIO:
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


class TestSearchAPIRoutes:
    def test_search_nonexistent_project_returns_404(self):
        fake_id = str(uuid4())
        response = client.post(
            f"/projects/{fake_id}/search",
            json={"query": "quantum computing", "top_k": 5},
        )
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_search_empty_query_returns_validation_error(self):
        project_id = _create_test_project()
        try:
            response = client.post(
                f"/projects/{project_id}/search",
                json={"query": "   ", "top_k": 5},
            )
            assert response.status_code in (400, 422)
        finally:
            _cleanup_project(project_id)

    def test_search_empty_project_returns_200_empty_results(self):
        project_id = _create_test_project()
        try:
            response = client.post(
                f"/projects/{project_id}/search",
                json={"query": "machine learning research", "top_k": 5},
            )
            assert response.status_code == 200
            data = response.json()
            assert data["query"] == "machine learning research"
            assert data["total_results"] == 0
            assert data["results"] == []
        finally:
            _cleanup_project(project_id)

    def test_upload_paper_and_search_end_to_end(self):
        project_id = _create_test_project()
        try:
            # Step 1: Upload PDF paper
            pdf_text = "Transformers are neural network architectures designed for natural language processing."
            pdf_file = _create_test_pdf(text=pdf_text)
            files = {"file": ("nlp_paper.pdf", pdf_file, "application/pdf")}

            upload_res = client.post(f"/projects/{project_id}/papers", files=files)
            assert upload_res.status_code == 201
            paper_data = upload_res.json()
            assert paper_data["processing_status"] == "COMPLETED"

            # Step 2: Query semantic search endpoint
            search_res = client.post(
                f"/projects/{project_id}/search",
                json={"query": "transformer natural language processing", "top_k": 5},
            )
            assert search_res.status_code == 200
            data = search_res.json()

            assert data["query"] == "transformer natural language processing"
            assert data["total_results"] > 0
            first_result = data["results"][0]
            assert first_result["paper_id"] == paper_data["id"]
            assert first_result["project_id"] == project_id
            assert "Transformers" in first_result["text"]
            assert isinstance(first_result["score"], float)
        finally:
            _cleanup_project(project_id)
