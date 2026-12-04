"""
Integration tests for backend Project REST API routes.
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_project_lifecycle():
    # 1. Create a project (POST /projects)
    create_payload = {
        "name": "Automated Test Project",
        "description": "Created during automated backend tests",
    }
    response = client.post("/projects", json=create_payload)
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["name"] == create_payload["name"]
    assert data["description"] == create_payload["description"]
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data

    project_id = data["id"]

    # 2. Get single project (GET /projects/{project_id})
    get_response = client.get(f"/projects/{project_id}")
    assert get_response.status_code == 200
    get_data = get_response.json()
    assert get_data["id"] == project_id
    assert get_data["name"] == create_payload["name"]

    # 3. List projects (GET /projects)
    list_response = client.get("/projects")
    assert list_response.status_code == 200
    projects_list = list_response.json()
    assert isinstance(projects_list, list)
    matching = [p for p in projects_list if p["id"] == project_id]
    assert len(matching) == 1

    # 4. Delete project (DELETE /projects/{project_id})
    delete_response = client.delete(f"/projects/{project_id}")
    assert delete_response.status_code == 204

    # 5. Verify project is deleted (GET /projects/{project_id} should return 404)
    get_deleted = client.get(f"/projects/{project_id}")
    assert get_deleted.status_code == 404


def test_get_nonexistent_project():
    fake_uuid = "00000000-0000-0000-0000-000000000000"
    response = client.get(f"/projects/{fake_uuid}")
    assert response.status_code == 404
    assert response.json()["detail"] == f"Project {fake_uuid} not found"


def test_delete_nonexistent_project():
    fake_uuid = "00000000-0000-0000-0000-000000000000"
    response = client.delete(f"/projects/{fake_uuid}")
    assert response.status_code == 404
    assert response.json()["detail"] == f"Project {fake_uuid} not found"


def test_create_project_validation():
    # Empty name should fail validation (min_length=1)
    response = client.post("/projects", json={"name": ""})
    assert response.status_code == 422
