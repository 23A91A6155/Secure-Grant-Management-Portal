"""
User management API routes.

Handles user listing and role assignment (ADMIN only).
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.core.dependencies import require_roles
from app.services.user_service import UserService
from app.schemas.user import (
    AssignRoleRequest,
    AssignRoleResponse,
    UserResponse,
)

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.get(
    "",
    response_model=list[UserResponse],
    summary="List all users",
    description="Retrieve a list of all registered users. Admin only.",
)
async def get_users(
    current_user: dict = Depends(require_roles("ADMIN")),
    db: AsyncSession = Depends(get_db),
) -> list[UserResponse]:
    """Get all users (ADMIN only)."""
    service = UserService(db)
    return await service.get_all_users()


@router.post(
    "/{user_id}/roles",
    response_model=AssignRoleResponse,
    summary="Assign a role to a user",
    description="Assign a role (ADMIN, GRANTOR, or GRANTEE) to a specified user. Admin only.",
)
async def assign_role(
    user_id: str,
    data: AssignRoleRequest,
    current_user: dict = Depends(require_roles("ADMIN")),
    db: AsyncSession = Depends(get_db),
) -> AssignRoleResponse:
    """Assign a role to a user (ADMIN only)."""
    import uuid
    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        from app.core.exceptions import BadRequestException
        raise BadRequestException(message="Invalid user ID format")

    service = UserService(db)
    return await service.assign_role(uid, data)
