"""
Integration tests for backend Paper REST API routes.
"""

import io
import os

import pymupdf  # type: ignore[import-untyped]  # PyMuPDF (no type stubs)
from fastapi.testclient import TestClient

from app.main import app
from app.routes.papers import UPLOADS_DIR

client = TestClient(app)


def _create_test_project() -> str:
    """Helper: create a project and return its ID."""
    response = client.post(
        "/projects",
        json={"name": "Paper Test Project", "description": "For paper upload tests"},
    )
    assert response.status_code == 201
    return response.json()["id"]


def _create_test_pdf(text: str = "Hello from test PDF", num_pages: int = 1) -> io.BytesIO:
    """Helper: create a minimal valid PDF in-memory using PyMuPDF."""
    doc = pymupdf.open()
    for i in range(num_pages):
        page = doc.new_page()
        page_text = text if num_pages == 1 else f"{text} page {i + 1}"
        page.insert_text((72, 72), page_text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return io.BytesIO(pdf_bytes)


def _cleanup_project(project_id: str):
    """Helper: delete a project (cascades to papers)."""
    client.delete(f"/projects/{project_id}")


# ── Upload Tests ─────────────────────────────────────────────────────────────


def test_upload_paper_success():
    project_id = _create_test_project()
    try:
        pdf_file = _create_test_pdf("Research content here")
        response = client.post(
            f"/projects/{project_id}/papers",
            files={"file": ("research.pdf", pdf_file, "application/pdf")},
        )
        assert response.status_code == 201, response.text
        data = response.json()
        assert data["project_id"] == project_id
        assert data["title"] == "research"
        assert data["original_filename"] == "research.pdf"
        assert data["page_count"] == 1
        assert "Research content here" in data["extracted_text"]
        assert data["processing_status"] == "COMPLETED"
        assert data["processing_error"] is None
        assert "id" in data
        assert "created_at" in data
        assert "updated_at" in data

        # Clean up the uploaded file
        if os.path.exists(data["file_path"]):
            os.remove(data["file_path"])
    finally:
        _cleanup_project(project_id)


def test_upload_non_pdf_rejected():
    project_id = _create_test_project()
    try:
        response = client.post(
            f"/projects/{project_id}/papers",
            files={"file": ("notes.txt", io.BytesIO(b"plain text"), "text/plain")},
        )
        assert response.status_code == 400
        assert "Only PDF files are accepted" in response.json()["detail"]
    finally:
        _cleanup_project(project_id)


def test_upload_to_nonexistent_project():
    fake_uuid = "00000000-0000-0000-0000-000000000000"
    pdf_file = _create_test_pdf()
    response = client.post(
        f"/projects/{fake_uuid}/papers",
        files={"file": ("test.pdf", pdf_file, "application/pdf")},
    )
    assert response.status_code == 404
    assert f"Project {fake_uuid} not found" in response.json()["detail"]


def test_upload_empty_file_rejected():
    """An empty PDF upload should be rejected with 400."""
    project_id = _create_test_project()
    try:
        response = client.post(
            f"/projects/{project_id}/papers",
            files={"file": ("empty.pdf", io.BytesIO(b""), "application/pdf")},
        )
        assert response.status_code == 400
        assert "empty" in response.json()["detail"].lower()
    finally:
        _cleanup_project(project_id)


def test_upload_corrupted_pdf_fails_gracefully():
    """A corrupted PDF should create a Paper record with FAILED status."""
    project_id = _create_test_project()
    try:
        corrupted = io.BytesIO(b"this is definitely not a valid pdf file content")
        response = client.post(
            f"/projects/{project_id}/papers",
            files={"file": ("bad.pdf", corrupted, "application/pdf")},
        )
        assert response.status_code == 201, response.text
        data = response.json()
        assert data["processing_status"] == "FAILED"
        assert data["processing_error"] is not None
        assert len(data["processing_error"]) > 0
        assert data["extracted_text"] is None
        assert data["page_count"] is None
    finally:
        _cleanup_project(project_id)


def test_upload_multipage_pdf_page_count():
    """A multi-page PDF should report the correct page count."""
    project_id = _create_test_project()
    try:
        pdf_file = _create_test_pdf("Multi-page content", num_pages=3)
        response = client.post(
            f"/projects/{project_id}/papers",
            files={"file": ("multipage.pdf", pdf_file, "application/pdf")},
        )
        assert response.status_code == 201, response.text
        data = response.json()
        assert data["page_count"] == 3
        assert data["processing_status"] == "COMPLETED"
        assert "Multi-page content page 1" in data["extracted_text"]
        assert "Multi-page content page 3" in data["extracted_text"]

        if os.path.exists(data["file_path"]):
            os.remove(data["file_path"])
    finally:
        _cleanup_project(project_id)


# ── List Tests ───────────────────────────────────────────────────────────────


def test_list_papers():
    project_id = _create_test_project()
    uploaded_files = []
    try:
        # Upload two papers
        for name in ["paper_a.pdf", "paper_b.pdf"]:
            pdf_file = _create_test_pdf(f"Content of {name}")
            resp = client.post(
                f"/projects/{project_id}/papers",
                files={"file": (name, pdf_file, "application/pdf")},
            )
            assert resp.status_code == 201
            uploaded_files.append(resp.json()["file_path"])

        # List papers
        list_resp = client.get(f"/projects/{project_id}/papers")
        assert list_resp.status_code == 200
        papers = list_resp.json()
        assert len(papers) >= 2

        # PaperList schema should NOT include extracted_text but SHOULD include processing_status
        for p in papers:
            assert "extracted_text" not in p
            assert "title" in p
            assert "processing_status" in p
    finally:
        for fp in uploaded_files:
            if os.path.exists(fp):
                os.remove(fp)
        _cleanup_project(project_id)


def test_list_papers_nonexistent_project():
    fake_uuid = "00000000-0000-0000-0000-000000000000"
    response = client.get(f"/projects/{fake_uuid}/papers")
    assert response.status_code == 404


# ── Get Single Paper Tests ───────────────────────────────────────────────────


def test_get_paper():
    project_id = _create_test_project()
    try:
        pdf_file = _create_test_pdf("Detailed content")
        upload_resp = client.post(
            f"/projects/{project_id}/papers",
            files={"file": ("detail.pdf", pdf_file, "application/pdf")},
        )
        assert upload_resp.status_code == 201
        paper_id = upload_resp.json()["id"]
        file_path = upload_resp.json()["file_path"]

        # Get single paper
        get_resp = client.get(f"/papers/{paper_id}")
        assert get_resp.status_code == 200
        data = get_resp.json()
        assert data["id"] == paper_id
        assert data["title"] == "detail"
        assert "Detailed content" in data["extracted_text"]
        assert data["processing_status"] == "COMPLETED"
        assert data["processing_error"] is None

        if os.path.exists(file_path):
            os.remove(file_path)
    finally:
        _cleanup_project(project_id)


def test_get_nonexistent_paper():
    fake_uuid = "00000000-0000-0000-0000-000000000000"
    response = client.get(f"/papers/{fake_uuid}")
    assert response.status_code == 404
    assert f"Paper {fake_uuid} not found" in response.json()["detail"]


# ── Delete Tests ─────────────────────────────────────────────────────────────


def test_delete_paper():
    project_id = _create_test_project()
    try:
        pdf_file = _create_test_pdf("Delete me")
        upload_resp = client.post(
            f"/projects/{project_id}/papers",
            files={"file": ("deletable.pdf", pdf_file, "application/pdf")},
        )
        assert upload_resp.status_code == 201
        paper_id = upload_resp.json()["id"]
        file_path = upload_resp.json()["file_path"]

        # Verify file exists on disk
        assert os.path.exists(file_path)

        # Delete the paper
        del_resp = client.delete(f"/papers/{paper_id}")
        assert del_resp.status_code == 204

        # Verify paper is gone from DB
        get_resp = client.get(f"/papers/{paper_id}")
        assert get_resp.status_code == 404

        # Verify file is removed from disk
        assert not os.path.exists(file_path)
    finally:
        _cleanup_project(project_id)


def test_delete_nonexistent_paper():
    fake_uuid = "00000000-0000-0000-0000-000000000000"
    response = client.delete(f"/papers/{fake_uuid}")
    assert response.status_code == 404
    assert f"Paper {fake_uuid} not found" in response.json()["detail"]

