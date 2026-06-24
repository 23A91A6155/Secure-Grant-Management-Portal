"""
Grant CRUD integration tests.

Tests for creating, reading, updating, and deleting grants with proper RBAC enforcement.
"""

import uuid

import pytest
from httpx import AsyncClient

from app.models.grant import Grant
from app.models.user import User


@pytest.mark.asyncio
async def test_create_grant_success(client: AsyncClient, grantor_token: str):
    """A GRANTOR can create a grant and receives 201."""
    response = await client.post(
        "/api/grants",
        json={
            "title": "Research Grant",
            "description": "Funding for AI research",
            "amount": 50000.00,
        },
        headers={"Authorization": f"Bearer {grantor_token}"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Research Grant"
    assert data["description"] == "Funding for AI research"
    assert float(data["amount"]) == 50000.00
    assert "id" in data
    assert "grantor_id" in data
    assert "created_at" in data


@pytest.mark.asyncio
async def test_create_grant_unauthorized(client: AsyncClient, grantee_token: str):
    """A GRANTEE cannot create a grant and receives 403."""
    response = await client.post(
        "/api/grants",
        json={
            "title": "Unauthorized Grant",
            "description": "Should fail",
            "amount": 1000,
        },
        headers={"Authorization": f"Bearer {grantee_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_create_grant_invalid_amount(client: AsyncClient, grantor_token: str):
    """A grant with amount <= 0 returns 422."""
    response = await client.post(
        "/api/grants",
        json={
            "title": "Bad Grant",
            "description": "Negative amount",
            "amount": -100,
        },
        headers={"Authorization": f"Bearer {grantor_token}"},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_grant_empty_title(client: AsyncClient, grantor_token: str):
    """A grant with empty title returns 422."""
    response = await client.post(
        "/api/grants",
        json={
            "title": "",
            "description": "Some description",
            "amount": 1000,
        },
        headers={"Authorization": f"Bearer {grantor_token}"},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_list_grants(
    client: AsyncClient, grantor_token: str, sample_grant: Grant
):
    """Listing grants returns 200 with at least one grant."""
    response = await client.get(
        "/api/grants",
        headers={"Authorization": f"Bearer {grantor_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1


@pytest.mark.asyncio
async def test_get_grant_by_id(
    client: AsyncClient, grantor_token: str, sample_grant: Grant
):
    """Getting a grant by ID returns 200 with correct data."""
    response = await client.get(
        f"/api/grants/{sample_grant.id}",
        headers={"Authorization": f"Bearer {grantor_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Test Grant"


@pytest.mark.asyncio
async def test_get_grant_not_found(client: AsyncClient, grantor_token: str):
    """Getting a non-existent grant returns 404."""
    fake_id = str(uuid.uuid4())
    response = await client.get(
        f"/api/grants/{fake_id}",
        headers={"Authorization": f"Bearer {grantor_token}"},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_grant_owner(
    client: AsyncClient, grantor_token: str, sample_grant: Grant
):
    """Grant owner can update their own grant."""
    response = await client.put(
        f"/api/grants/{sample_grant.id}",
        json={"title": "Updated Grant Title", "amount": 20000.00},
        headers={"Authorization": f"Bearer {grantor_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Updated Grant Title"
    assert float(data["amount"]) == 20000.00


@pytest.mark.asyncio
async def test_update_grant_non_owner(
    client: AsyncClient,
    db_session,
    seed_roles,
    sample_grant: Grant,
):
    """A different GRANTOR cannot update another's grant (403)."""
    from app.core.security import create_access_token, hash_password
    from app.models.user import User
    from sqlalchemy import insert
    from app.models.user_role import user_roles

    # Create another grantor
    other_grantor = User(
        name="Other Grantor",
        email="other_grantor@test.com",
        password_hash=hash_password("Other@123"),
    )
    db_session.add(other_grantor)
    await db_session.commit()
    await db_session.refresh(other_grantor)

    # Assign GRANTOR role via association table (avoids lazy-load greenlet issue)
    await db_session.execute(
        insert(user_roles).values(
            user_id=other_grantor.id, role_id=seed_roles["GRANTOR"].id
        )
    )
    await db_session.commit()

    other_token = create_access_token(str(other_grantor.id), ["GRANTOR"])

    response = await client.put(
        f"/api/grants/{sample_grant.id}",
        json={"title": "Hijacked Title"},
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_delete_grant_owner(client: AsyncClient, grantor_token: str, sample_grant: Grant):
    """Grant owner can delete their own grant."""
    response = await client.delete(
        f"/api/grants/{sample_grant.id}",
        headers={"Authorization": f"Bearer {grantor_token}"},
    )
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_delete_grant_admin(
    client: AsyncClient, admin_token: str, sample_grant: Grant
):
    """ADMIN can delete any grant."""
    response = await client.delete(
        f"/api/grants/{sample_grant.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_grantee_can_view_grants(
    client: AsyncClient, grantee_token: str, sample_grant: Grant
):
    """A GRANTEE can view grants list."""
    response = await client.get(
        "/api/grants",
        headers={"Authorization": f"Bearer {grantee_token}"},
    )
    assert response.status_code == 200
