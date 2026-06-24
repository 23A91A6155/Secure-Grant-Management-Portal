"""
RBAC and security tests.

Tests for missing tokens, invalid tokens, and role-based access control enforcement.
"""

import pytest
from httpx import AsyncClient

from app.models.user import User


@pytest.mark.asyncio
async def test_missing_token_returns_401(client: AsyncClient):
    """Accessing a protected endpoint without a token returns 401."""
    response = await client.get("/api/grants")
    assert response.status_code in (401, 403)


@pytest.mark.asyncio
async def test_invalid_token_returns_401(client: AsyncClient):
    """Accessing a protected endpoint with a garbage token returns 401."""
    response = await client.get(
        "/api/grants",
        headers={"Authorization": "Bearer invalid.garbage.token"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_wrong_role_returns_403(
    client: AsyncClient, grantee_token: str
):
    """A GRANTEE trying to create a grant (GRANTOR-only) gets 403."""
    response = await client.post(
        "/api/grants",
        json={
            "title": "Unauthorized Grant",
            "description": "Should not work",
            "amount": 5000,
        },
        headers={"Authorization": f"Bearer {grantee_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_admin_can_access_admin_endpoint(
    client: AsyncClient, admin_token: str
):
    """An ADMIN can access admin-only endpoints (list users)."""
    response = await client.get(
        "/api/users",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_grantor_cannot_access_admin_endpoint(
    client: AsyncClient, grantor_token: str
):
    """A GRANTOR cannot access admin-only endpoints."""
    response = await client.get(
        "/api/users",
        headers={"Authorization": f"Bearer {grantor_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_grantee_cannot_access_admin_endpoint(
    client: AsyncClient, grantee_token: str
):
    """A GRANTEE cannot access admin-only endpoints."""
    response = await client.get(
        "/api/users",
        headers={"Authorization": f"Bearer {grantee_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_grantor_cannot_apply_for_grant(
    client: AsyncClient, grantor_token: str, sample_grant
):
    """A GRANTOR cannot apply for a grant (GRANTEE-only)."""
    response = await client.post(
        f"/api/grants/{sample_grant.id}/apply",
        json={"proposal": "This should fail"},
        headers={"Authorization": f"Bearer {grantor_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_expired_token_returns_401(client: AsyncClient):
    """An expired JWT returns 401."""
    from datetime import datetime, timedelta, timezone
    from jose import jwt as jose_jwt
    from app.core.config import get_settings

    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": "test-sub",
        "userId": "550e8400-e29b-41d4-a716-446655440000",
        "roles": ["GRANTEE"],
        "iat": now - timedelta(hours=2),
        "exp": now - timedelta(hours=1),
    }
    expired_token = jose_jwt.encode(
        payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM
    )

    response = await client.get(
        "/api/grants",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert response.status_code == 401
