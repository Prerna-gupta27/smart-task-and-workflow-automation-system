"""
Integration tests for Task management endpoints.
"""
import pytest
from httpx import AsyncClient


async def _setup(client: AsyncClient, role: str = "manager") -> tuple[str, str]:
    """Create a user + project, return (token, project_id)."""
    import uuid
    email = f"{role}_{uuid.uuid4().hex[:6]}@tasks.com"
    await client.post("/api/auth/register", json={
        "name": "Task Tester", "email": email, "password": "SecurePass123", "role": role,
    })
    resp = await client.post("/api/auth/login", json={"email": email, "password": "SecurePass123"})
    token = resp.json()["access_token"]
    proj = await client.post(
        "/api/projects",
        json={"project_name": "Task Project"},
        headers={"Authorization": f"Bearer {token}"},
    )
    return token, proj.json()["project_id"]


@pytest.mark.asyncio
async def test_create_task(client: AsyncClient):
    token, project_id = await _setup(client)
    resp = await client.post(
        "/api/tasks",
        json={"project_id": project_id, "title": "Fix Bug #42", "priority": "high"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "Fix Bug #42"
    assert data["priority"] == "high"
    assert data["status"] == "pending"


@pytest.mark.asyncio
async def test_list_tasks_with_filter(client: AsyncClient):
    token, project_id = await _setup(client)
    # Create 2 tasks
    for title in ["Task A", "Task B"]:
        await client.post(
            "/api/tasks",
            json={"project_id": project_id, "title": title, "priority": "medium"},
            headers={"Authorization": f"Bearer {token}"},
        )
    resp = await client.get(
        f"/api/tasks?project_id={project_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["total"] >= 2


@pytest.mark.asyncio
async def test_update_task(client: AsyncClient):
    token, project_id = await _setup(client)
    create = await client.post(
        "/api/tasks",
        json={"project_id": project_id, "title": "Old Title", "priority": "low"},
        headers={"Authorization": f"Bearer {token}"},
    )
    task_id = create.json()["task_id"]
    update = await client.put(
        f"/api/tasks/{task_id}",
        json={"title": "New Title", "priority": "critical"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert update.status_code == 200
    assert update.json()["title"] == "New Title"
    assert update.json()["priority"] == "critical"


@pytest.mark.asyncio
async def test_delete_task(client: AsyncClient):
    token, project_id = await _setup(client)
    create = await client.post(
        "/api/tasks",
        json={"project_id": project_id, "title": "To Delete", "priority": "low"},
        headers={"Authorization": f"Bearer {token}"},
    )
    task_id = create.json()["task_id"]
    resp = await client.delete(
        f"/api/tasks/{task_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["success"] is True


@pytest.mark.asyncio
async def test_task_not_found(client: AsyncClient):
    token, _ = await _setup(client)
    import uuid
    resp = await client.get(
        f"/api/tasks/{uuid.uuid4()}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 404
