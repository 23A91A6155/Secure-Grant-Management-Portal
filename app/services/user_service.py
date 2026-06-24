"""User management service – listing and role assignment."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundException
from app.repositories.role_repository import RoleRepository
from app.repositories.user_repository import UserRepository
from app.schemas.user import AssignRoleRequest, AssignRoleResponse, UserResponse


class UserService:
    """Business logic for user administration (typically ADMIN-only)."""

    def __init__(self, db: AsyncSession) -> None:
        self.user_repo = UserRepository(db)
        self.role_repo = RoleRepository(db)

    # ── public methods ────────────────────────────────────────────────

    async def get_all_users(self) -> list[UserResponse]:
        """Return every registered user with their role names.

        The ``UserResponse`` schema expects ``roles`` as ``list[str]``, so
        we extract ``.name`` from each related ``Role`` ORM object.

        Returns
        -------
        list[UserResponse]
            All users in the system.
        """
        users = await self.user_repo.get_all()

        return [
            UserResponse(
                id=user.id,
                name=user.name,
                email=user.email,
                roles=[role.name for role in user.roles],
                created_at=user.created_at,
                updated_at=user.updated_at,
            )
            for user in users
        ]

    async def assign_role(
        self,
        user_id: uuid.UUID,
        data: AssignRoleRequest,
    ) -> AssignRoleResponse:
        """Assign a named role to an existing user.

        Parameters
        ----------
        user_id:
            The target user's primary key.
        data:
            Contains ``roleName`` (already uppercased by the schema validator).

        Returns
        -------
        AssignRoleResponse
            Confirmation message.

        Raises
        ------
        NotFoundException
            If the user or role does not exist.
        """
        user = await self.user_repo.get_by_id(user_id)
        if user is None:
            raise NotFoundException(message=f"User with id '{user_id}' not found")

        role = await self.role_repo.get_by_name(data.roleName)
        if role is None:
            raise NotFoundException(message=f"Role '{data.roleName}' not found")

        await self.user_repo.add_role(user, role)

        return AssignRoleResponse(
            message="Role assigned successfully",
        )
