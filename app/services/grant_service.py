"""Grant management service – CRUD for funding opportunities."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenException, NotFoundException
from app.models.grant import Grant
from app.repositories.grant_repository import GrantRepository
from app.schemas.grant import GrantCreate, GrantResponse, GrantUpdate


class GrantService:
    """Business logic for grant lifecycle management."""

    def __init__(self, db: AsyncSession) -> None:
        self.grant_repo = GrantRepository(db)

    # ── helpers ────────────────────────────────────────────────────────

    @staticmethod
    def _to_response(grant: Grant) -> GrantResponse:
        """Convert a Grant ORM instance to its Pydantic response schema."""
        return GrantResponse(
            id=grant.id,
            title=grant.title,
            description=grant.description,
            amount=float(grant.amount),
            grantor_id=grant.grantor_id,
            created_at=grant.created_at,
            updated_at=grant.updated_at,
        )

    # ── public methods ────────────────────────────────────────────────

    async def create_grant(
        self,
        data: GrantCreate,
        grantor_id: uuid.UUID,
    ) -> GrantResponse:
        """Create a new grant owned by the authenticated grantor.

        Parameters
        ----------
        data:
            Validated grant payload (title, description, amount).
        grantor_id:
            The UUID of the currently authenticated user (from the JWT).

        Returns
        -------
        GrantResponse
            The newly persisted grant.
        """
        grant = Grant(
            title=data.title,
            description=data.description,
            amount=data.amount,
            grantor_id=grantor_id,
        )
        grant = await self.grant_repo.create(grant)
        return self._to_response(grant)

    async def get_all_grants(self) -> list[GrantResponse]:
        """Return all grants ordered by creation date (newest first).

        Returns
        -------
        list[GrantResponse]
            Every grant in the system.
        """
        grants = await self.grant_repo.get_all()
        return [self._to_response(g) for g in grants]

    async def get_grant(self, grant_id: uuid.UUID) -> GrantResponse:
        """Retrieve a single grant by its primary key.

        Raises
        ------
        NotFoundException
            If no grant exists with the given id.
        """
        grant = await self.grant_repo.get_by_id(grant_id)
        if grant is None:
            raise NotFoundException(message=f"Grant with id '{grant_id}' not found")
        return self._to_response(grant)

    async def update_grant(
        self,
        grant_id: uuid.UUID,
        data: GrantUpdate,
        user_id: uuid.UUID,
    ) -> GrantResponse:
        """Update an existing grant's mutable fields.

        Only the grant owner (grantor) is allowed to perform updates.

        Parameters
        ----------
        grant_id:
            PK of the grant to update.
        data:
            Partial update payload – ``None`` fields are skipped.
        user_id:
            The authenticated user attempting the update.

        Raises
        ------
        NotFoundException
            If the grant does not exist.
        ForbiddenException
            If the authenticated user is not the grant owner.
        """
        grant = await self.grant_repo.get_by_id(grant_id)
        if grant is None:
            raise NotFoundException(message=f"Grant with id '{grant_id}' not found")

        if grant.grantor_id != user_id:
            raise ForbiddenException(
                message="You do not have permission to update this grant"
            )

        update_data = data.model_dump(exclude_unset=True)
        grant = await self.grant_repo.update(grant, update_data)
        return self._to_response(grant)

    async def delete_grant(
        self,
        grant_id: uuid.UUID,
        user_id: uuid.UUID,
        user_roles: list[str],
    ) -> None:
        """Delete a grant by its primary key.

        Deletion is permitted when the requesting user is:
        * the grant owner (GRANTOR who created it), **or**
        * an ``ADMIN``.

        Parameters
        ----------
        grant_id:
            PK of the grant to delete.
        user_id:
            The authenticated user attempting the deletion.
        user_roles:
            Role names of the authenticated user (from the JWT).

        Raises
        ------
        NotFoundException
            If the grant does not exist.
        ForbiddenException
            If the user is neither the owner nor an admin.
        """
        grant = await self.grant_repo.get_by_id(grant_id)
        if grant is None:
            raise NotFoundException(message=f"Grant with id '{grant_id}' not found")

        is_owner = grant.grantor_id == user_id
        is_admin = "ADMIN" in user_roles

        if not is_owner and not is_admin:
            raise ForbiddenException(
                message="You do not have permission to delete this grant"
            )

        await self.grant_repo.delete(grant)
