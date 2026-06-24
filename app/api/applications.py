"""
Application management API routes.

Handles grant application submission and retrieval with role-based access control.
"""

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.core.dependencies import require_roles
from app.core.exceptions import BadRequestException
from app.services.application_service import ApplicationService
from app.schemas.application import (
    ApplicationCreate,
    ApplicationResponse,
)

router = APIRouter(tags=["Applications"])


@router.post(
    "/api/grants/{grant_id}/apply",
    response_model=ApplicationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Apply for a grant",
    description="Submit a proposal/application for a specific grant. GRANTEE role required.",
)
async def apply_for_grant(
    grant_id: str,
    data: ApplicationCreate,
    current_user: dict = Depends(require_roles("GRANTEE")),
    db: AsyncSession = Depends(get_db),
) -> ApplicationResponse:
    """Apply for a grant (GRANTEE only)."""
    try:
        gid = uuid.UUID(grant_id)
    except ValueError:
        raise BadRequestException(message="Invalid grant ID format")

    service = ApplicationService(db)
    grantee_id = uuid.UUID(current_user["userId"])
    return await service.apply_for_grant(gid, data, grantee_id)


@router.get(
    "/api/grants/{grant_id}/applications",
    response_model=list[ApplicationResponse],
    summary="List applications for a grant",
    description="Retrieve all applications submitted for a specific grant. Only the grant owner (GRANTOR) can access this.",
)
async def get_grant_applications(
    grant_id: str,
    current_user: dict = Depends(require_roles("GRANTOR")),
    db: AsyncSession = Depends(get_db),
) -> list[ApplicationResponse]:
    """Get applications for a grant (grant owner GRANTOR only)."""
    try:
        gid = uuid.UUID(grant_id)
    except ValueError:
        raise BadRequestException(message="Invalid grant ID format")

    service = ApplicationService(db)
    user_id = uuid.UUID(current_user["userId"])
    return await service.get_grant_applications(gid, user_id)


@router.get(
    "/api/applications/{app_id}",
    response_model=ApplicationResponse,
    summary="Get application details",
    description="Retrieve details of a specific application. Accessible by the application owner, grant owner, or ADMIN.",
)
async def get_application(
    app_id: str,
    current_user: dict = Depends(require_roles("ADMIN", "GRANTOR", "GRANTEE")),
    db: AsyncSession = Depends(get_db),
) -> ApplicationResponse:
    """Get a specific application by ID."""
    try:
        aid = uuid.UUID(app_id)
    except ValueError:
        raise BadRequestException(message="Invalid application ID format")

    service = ApplicationService(db)
    user_id = uuid.UUID(current_user["userId"])
    user_roles = current_user.get("roles", [])
    return await service.get_application(aid, user_id, user_roles)
