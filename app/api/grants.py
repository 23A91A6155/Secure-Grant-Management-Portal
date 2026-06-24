"""
Grant management API routes.

Handles CRUD operations for grants with role-based access control.
"""

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.core.dependencies import require_roles
from app.core.exceptions import BadRequestException
from app.services.grant_service import GrantService
from app.schemas.grant import (
    GrantCreate,
    GrantUpdate,
    GrantResponse,
)

router = APIRouter(prefix="/api/grants", tags=["Grants"])


@router.post(
    "",
    response_model=GrantResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new grant",
    description="Create a new grant. The logged-in user is automatically set as the grantor. GRANTOR role required.",
)
async def create_grant(
    data: GrantCreate,
    current_user: dict = Depends(require_roles("GRANTOR")),
    db: AsyncSession = Depends(get_db),
) -> GrantResponse:
    """Create a new grant (GRANTOR only)."""
    service = GrantService(db)
    grantor_id = uuid.UUID(current_user["userId"])
    return await service.create_grant(data, grantor_id)


@router.get(
    "",
    response_model=list[GrantResponse],
    summary="List all grants",
    description="Retrieve a list of all available grants. Accessible by ADMIN, GRANTOR, and GRANTEE roles.",
)
async def get_grants(
    current_user: dict = Depends(require_roles("ADMIN", "GRANTOR", "GRANTEE")),
    db: AsyncSession = Depends(get_db),
) -> list[GrantResponse]:
    """Get all grants."""
    service = GrantService(db)
    return await service.get_all_grants()


@router.get(
    "/{grant_id}",
    response_model=GrantResponse,
    summary="Get grant details",
    description="Retrieve details of a specific grant by ID. Accessible by ADMIN, GRANTOR, and GRANTEE roles.",
)
async def get_grant(
    grant_id: str,
    current_user: dict = Depends(require_roles("ADMIN", "GRANTOR", "GRANTEE")),
    db: AsyncSession = Depends(get_db),
) -> GrantResponse:
    """Get a specific grant by ID."""
    try:
        gid = uuid.UUID(grant_id)
    except ValueError:
        raise BadRequestException(message="Invalid grant ID format")

    service = GrantService(db)
    return await service.get_grant(gid)


@router.put(
    "/{grant_id}",
    response_model=GrantResponse,
    summary="Update a grant",
    description="Update an existing grant. Only the grant owner (GRANTOR) can update their own grants.",
)
async def update_grant(
    grant_id: str,
    data: GrantUpdate,
    current_user: dict = Depends(require_roles("GRANTOR")),
    db: AsyncSession = Depends(get_db),
) -> GrantResponse:
    """Update a grant (owner GRANTOR only)."""
    try:
        gid = uuid.UUID(grant_id)
    except ValueError:
        raise BadRequestException(message="Invalid grant ID format")

    service = GrantService(db)
    user_id = uuid.UUID(current_user["userId"])
    return await service.update_grant(gid, data, user_id)


@router.delete(
    "/{grant_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a grant",
    description="Delete a grant. Allowed for the grant owner (GRANTOR) or any ADMIN.",
)
async def delete_grant(
    grant_id: str,
    current_user: dict = Depends(require_roles("ADMIN", "GRANTOR")),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Delete a grant (owner GRANTOR or ADMIN)."""
    try:
        gid = uuid.UUID(grant_id)
    except ValueError:
        raise BadRequestException(message="Invalid grant ID format")

    service = GrantService(db)
    user_id = uuid.UUID(current_user["userId"])
    user_roles = current_user.get("roles", [])
    await service.delete_grant(gid, user_id, user_roles)
