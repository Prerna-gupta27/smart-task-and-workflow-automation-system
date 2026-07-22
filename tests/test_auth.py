"""
Tests for Auth endpoints: register, login, refresh, logout.
"""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_success(client: AsyncClient):
    response = await client.post("/api/auth/register", json={
        "name": "John Doe",
        "email": "john@example.com",
        "password": "SecurePass123",
        "role": "employee",
    })
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "john@example.com"
    assert data["role"] == "employee"
    assert "password_hash" not in data


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient):
    payload = {
        "name": "Duplicate User",
        "email": "dup@example.com",
        "password": "SecurePass123",
        "role": "employee",
    }
    await client.post("/api/auth/register", json=payload)
    response = await client.post("/api/auth/register", json=payload)
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_register_weak_password(client: AsyncClient):
    response = await client.post("/api/auth/register", json={
        "name": "Weak Pwd",
        "email": "weak@example.com",
        "password": "short",
        "role": "employee",
    })
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient):
    # Register first
    await client.post("/api/auth/register", json={
        "name": "Login Test",
        "email": "logintest@example.com",
        "password": "SecurePass123",
        "role": "employee",
    })
    response = await client.post("/api/auth/login", json={
        "email": "logintest@example.com",
        "password": "SecurePass123",
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient):
    response = await client.post("/api/auth/login", json={
        "email": "logintest@example.com",
        "password": "WrongPassword",
    })
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_nonexistent_user(client: AsyncClient):
    response = await client.post("/api/auth/login", json={
        "email": "nobody@example.com",
        "password": "SomePass123",
    })
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_me_authenticated(client: AsyncClient):
    await client.post("/api/auth/register", json={
        "name": "Me User",
        "email": "me@example.com",
        "password": "SecurePass123",
        "role": "employee",
    })
    login_resp = await client.post("/api/auth/login", json={
        "email": "me@example.com",
        "password": "SecurePass123",
    })
    token = login_resp.json()["access_token"]
    response = await client.get("/api/users/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["email"] == "me@example.com"


@pytest.mark.asyncio
async def test_protected_endpoint_without_token(client: AsyncClient):
    response = await client.get("/api/users/me")
    assert response.status_code in (401, 403)
