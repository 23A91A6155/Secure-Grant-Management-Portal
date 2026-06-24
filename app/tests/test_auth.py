"""
Authentication API tests.

Tests for user registration, login, and validation logic.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_success(client: AsyncClient, seed_roles):
    """Registration with valid data returns 201 and user info without password."""
    response = await client.post(
        "/api/auth/register",
        json={
            "name": "John Doe",
            "email": "john@example.com",
            "password": "Password123",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert data["name"] == "John Doe"
    assert data["email"] == "john@example.com"
    # Password must NEVER be returned
    assert "password" not in data
    assert "password_hash" not in data


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient, seed_roles):
    """Registering with an existing email returns 409 Conflict."""
    payload = {
        "name": "Jane",
        "email": "duplicate@example.com",
        "password": "Password123",
    }
    # First registration succeeds
    resp1 = await client.post("/api/auth/register", json=payload)
    assert resp1.status_code == 201

    # Second registration with same email fails
    resp2 = await client.post("/api/auth/register", json=payload)
    assert resp2.status_code == 409


@pytest.mark.asyncio
async def test_register_weak_password(client: AsyncClient, seed_roles):
    """Registration with a weak password returns 422."""
    response = await client.post(
        "/api/auth/register",
        json={
            "name": "Weak",
            "email": "weak@example.com",
            "password": "short",
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_register_password_no_uppercase(client: AsyncClient, seed_roles):
    """Registration without uppercase letter returns 422."""
    response = await client.post(
        "/api/auth/register",
        json={
            "name": "Test",
            "email": "test@example.com",
            "password": "password123",
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_register_password_no_digit(client: AsyncClient, seed_roles):
    """Registration without digit returns 422."""
    response = await client.post(
        "/api/auth/register",
        json={
            "name": "Test",
            "email": "test@example.com",
            "password": "PasswordOnly",
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_register_invalid_email(client: AsyncClient, seed_roles):
    """Registration with invalid email format returns 422."""
    response = await client.post(
        "/api/auth/register",
        json={
            "name": "Invalid Email",
            "email": "not-an-email",
            "password": "Password123",
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_register_empty_name(client: AsyncClient, seed_roles):
    """Registration with empty name returns 422."""
    response = await client.post(
        "/api/auth/register",
        json={
            "name": "",
            "email": "noname@example.com",
            "password": "Password123",
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient, seed_roles):
    """Successful login returns 200 with an access token."""
    # Register first
    await client.post(
        "/api/auth/register",
        json={
            "name": "Login User",
            "email": "login@example.com",
            "password": "Password123",
        },
    )

    # Login
    response = await client.post(
        "/api/auth/login",
        json={
            "email": "login@example.com",
            "password": "Password123",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "accessToken" in data
    assert len(data["accessToken"]) > 0


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient, seed_roles):
    """Login with wrong password returns 401."""
    # Register
    await client.post(
        "/api/auth/register",
        json={
            "name": "Wrong Pass",
            "email": "wrongpass@example.com",
            "password": "Password123",
        },
    )

    # Login with wrong password
    response = await client.post(
        "/api/auth/login",
        json={
            "email": "wrongpass@example.com",
            "password": "WrongPassword123",
        },
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_nonexistent_user(client: AsyncClient, seed_roles):
    """Login with non-existent email returns 401."""
    response = await client.post(
        "/api/auth/login",
        json={
            "email": "ghost@example.com",
            "password": "Password123",
        },
    )
    assert response.status_code == 401
