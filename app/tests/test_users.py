"""
User management API tests.

Tests for listing users, assigning roles, and RBAC enforcement.
"""

import uuid

import pytest
from httpx import AsyncClient

from app.models.user import User


@pytest.mark.asyncio
async def test_list_users_admin(client: AsyncClient, admin_token: str, admin_user: User):
    """ADMIN can list all users."""
    response = await client.get(
        "/api/users",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    # Check user structure
    user_data = data[0]
    assert "id" in user_data
    assert "name" in user_data
    assert "email" in user_data
    assert "roles" in user_data


@pytest.mark.asyncio
async def test_list_users_non_admin(client: AsyncClient, grantor_token: str):
    """Non-ADMIN users cannot list users (403)."""
    response = await client.get(
        "/api/users",
        headers={"Authorization": f"Bearer {grantor_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_assign_role_success(
    client: AsyncClient,
    admin_token: str,
    grantee_user: User,
):
    """ADMIN can assign a role to a user."""
    response = await client.post(
        f"/api/users/{grantee_user.id}/roles",
        json={"roleName": "GRANTOR"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Role assigned successfully"


@pytest.mark.asyncio
async def test_assign_role_invalid_role(
    client: AsyncClient,
    admin_token: str,
    grantee_user: User,
):
    """Assigning an invalid role name returns 422."""
    response = await client.post(
        f"/api/users/{grantee_user.id}/roles",
        json={"roleName": "SUPERADMIN"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_assign_role_user_not_found(client: AsyncClient, admin_token: str):
    """Assigning a role to a non-existent user returns 404."""
    fake_id = str(uuid.uuid4())
    response = await client.post(
        f"/api/users/{fake_id}/roles",
        json={"roleName": "GRANTOR"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_assign_role_non_admin(
    client: AsyncClient,
    grantor_token: str,
    grantee_user: User,
):
    """Non-ADMIN users cannot assign roles (403)."""
    response = await client.post(
        f"/api/users/{grantee_user.id}/roles",
        json={"roleName": "ADMIN"},
        headers={"Authorization": f"Bearer {grantor_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_assign_role_case_insensitive(
    client: AsyncClient,
    admin_token: str,
    grantee_user: User,
):
    """Role name assignment is case-insensitive (grantor -> GRANTOR)."""
    response = await client.post(
        f"/api/users/{grantee_user.id}/roles",
        json={"roleName": "grantor"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200
