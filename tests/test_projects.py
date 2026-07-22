"""
Integration tests for Projects endpoints.
"""
import pytest
from httpx import AsyncClient


async def _register_and_login(client: AsyncClient, email: str, role: str = "manager") -> str:
    await client.post("/api/auth/register", json={
        "name": "Test User",
        "email": email,
        "password": "SecurePass123",
        "role": role,
    })
    resp = await client.post("/api/auth/login", json={"email": email, "password": "SecurePass123"})
    return resp.json()["access_token"]


@pytest.mark.asyncio
async def test_create_project(client: AsyncClient):
    token = await _register_and_login(client, "mgr@proj.com", "manager")
    resp = await client.post(
        "/api/projects",
        json={"project_name": "Alpha Project", "description": "Test project"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["project_name"] == "Alpha Project"
    assert data["status"] == "active"


@pytest.mark.asyncio
async def test_employee_cannot_create_project(client: AsyncClient):
    token = await _register_and_login(client, "emp@proj.com", "employee")
    resp = await client.post(
        "/api/projects",
        json={"project_name": "Forbidden Project"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_list_projects(client: AsyncClient):
    token = await _register_and_login(client, "mgr2@proj.com", "manager")
    # Create two projects
    for name in ["Project X", "Project Y"]:
        await client.post(
            "/api/projects",
            json={"project_name": name},
            headers={"Authorization": f"Bearer {token}"},
        )
    resp = await client.get("/api/projects", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["total"] >= 2


@pytest.mark.asyncio
async def test_update_project(client: AsyncClient):
    token = await _register_and_login(client, "mgr3@proj.com", "manager")
    create_resp = await client.post(
        "/api/projects",
        json={"project_name": "Old Name"},
        headers={"Authorization": f"Bearer {token}"},
    )
    project_id = create_resp.json()["project_id"]
    update_resp = await client.put(
        f"/api/projects/{project_id}",
        json={"project_name": "New Name"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["project_name"] == "New Name"


@pytest.mark.asyncio
async def test_archive_project(client: AsyncClient):
    token = await _register_and_login(client, "mgr4@proj.com", "manager")
    create_resp = await client.post(
        "/api/projects",
        json={"project_name": "To Archive"},
        headers={"Authorization": f"Bearer {token}"},
    )
    project_id = create_resp.json()["project_id"]
    resp = await client.delete(
        f"/api/projects/{project_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "archived"
