"""
Application API integration tests.

Tests for applying to grants, viewing applications, and access control enforcement.
"""

import uuid

import pytest
from httpx import AsyncClient

from app.models.application import Application
from app.models.grant import Grant
from app.models.user import User


@pytest.mark.asyncio
async def test_apply_for_grant_success(
    client: AsyncClient,
    grantee_token: str,
    sample_grant: Grant,
):
    """A GRANTEE can apply for a grant and receives 201 with SUBMITTED status."""
    response = await client.post(
        f"/api/grants/{sample_grant.id}/apply",
        json={"proposal": "My detailed research proposal for this grant."},
        headers={"Authorization": f"Bearer {grantee_token}"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["proposal"] == "My detailed research proposal for this grant."
    assert data["status"] == "SUBMITTED"
    assert data["grant_id"] == str(sample_grant.id)
    assert "id" in data


@pytest.mark.asyncio
async def test_apply_duplicate(
    client: AsyncClient,
    grantee_token: str,
    sample_grant: Grant,
):
    """Applying for the same grant twice returns 409 Conflict."""
    payload = {"proposal": "First proposal"}
    resp1 = await client.post(
        f"/api/grants/{sample_grant.id}/apply",
        json=payload,
        headers={"Authorization": f"Bearer {grantee_token}"},
    )
    assert resp1.status_code == 201

    resp2 = await client.post(
        f"/api/grants/{sample_grant.id}/apply",
        json={"proposal": "Second attempt"},
        headers={"Authorization": f"Bearer {grantee_token}"},
    )
    assert resp2.status_code == 409


@pytest.mark.asyncio
async def test_apply_nonexistent_grant(client: AsyncClient, grantee_token: str):
    """Applying for a non-existent grant returns 404."""
    fake_id = str(uuid.uuid4())
    response = await client.post(
        f"/api/grants/{fake_id}/apply",
        json={"proposal": "Proposal for ghost grant"},
        headers={"Authorization": f"Bearer {grantee_token}"},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_apply_empty_proposal(
    client: AsyncClient,
    grantee_token: str,
    sample_grant: Grant,
):
    """An empty proposal returns 422."""
    response = await client.post(
        f"/api/grants/{sample_grant.id}/apply",
        json={"proposal": ""},
        headers={"Authorization": f"Bearer {grantee_token}"},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_get_grant_applications_owner(
    client: AsyncClient,
    grantor_token: str,
    sample_application: Application,
    sample_grant: Grant,
):
    """The grant owner (GRANTOR) can view applications for their grant."""
    response = await client.get(
        f"/api/grants/{sample_grant.id}/applications",
        headers={"Authorization": f"Bearer {grantor_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1


@pytest.mark.asyncio
async def test_get_grant_applications_non_owner(
    client: AsyncClient,
    db_session,
    seed_roles,
    sample_grant: Grant,
):
    """A GRANTOR who doesn't own the grant gets 403."""
    from app.core.security import create_access_token, hash_password
    from sqlalchemy import insert
    from app.models.user_role import user_roles

    other_grantor = User(
        name="Other Grantor",
        email="other_grantor_apps@test.com",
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

    response = await client.get(
        f"/api/grants/{sample_grant.id}/applications",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_get_application_by_owner(
    client: AsyncClient,
    grantee_token: str,
    sample_application: Application,
):
    """The application owner (GRANTEE) can view their application."""
    response = await client.get(
        f"/api/applications/{sample_application.id}",
        headers={"Authorization": f"Bearer {grantee_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(sample_application.id)


@pytest.mark.asyncio
async def test_get_application_by_admin(
    client: AsyncClient,
    admin_token: str,
    sample_application: Application,
):
    """An ADMIN can view any application."""
    response = await client.get(
        f"/api/applications/{sample_application.id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_get_application_by_grant_owner(
    client: AsyncClient,
    grantor_token: str,
    sample_application: Application,
):
    """The grant owner (GRANTOR) can view applications for their grant."""
    response = await client.get(
        f"/api/applications/{sample_application.id}",
        headers={"Authorization": f"Bearer {grantor_token}"},
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_get_application_not_found(client: AsyncClient, admin_token: str):
    """Getting a non-existent application returns 404."""
    fake_id = str(uuid.uuid4())
    response = await client.get(
        f"/api/applications/{fake_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 404
