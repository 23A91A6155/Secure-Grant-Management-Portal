"""Application service – grant proposal submission and retrieval."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictException, ForbiddenException, NotFoundException
from app.models.application import Application, ApplicationStatus
from app.repositories.application_repository import ApplicationRepository
from app.repositories.grant_repository import GrantRepository
from app.schemas.application import ApplicationCreate, ApplicationResponse


class ApplicationService:
    """Business logic for grant application management."""

    def __init__(self, db: AsyncSession) -> None:
        self.app_repo = ApplicationRepository(db)
        self.grant_repo = GrantRepository(db)

    # ── helpers ────────────────────────────────────────────────────────

    @staticmethod
    def _to_response(application: Application) -> ApplicationResponse:
        """Convert an Application ORM instance to its Pydantic response schema."""
        return ApplicationResponse(
            id=application.id,
            grant_id=application.grant_id,
            grantee_id=application.grantee_id,
            proposal=application.proposal,
            status=application.status if isinstance(application.status, str) else application.status.value,
            created_at=application.created_at,
            updated_at=application.updated_at,
        )

    # ── public methods ────────────────────────────────────────────────

    async def apply_for_grant(
        self,
        grant_id: uuid.UUID,
        data: ApplicationCreate,
        grantee_id: uuid.UUID,
    ) -> ApplicationResponse:
        """Submit a new application for a specific grant.

        Parameters
        ----------
        grant_id:
            The grant the user is applying to.
        data:
            Validated application payload containing the proposal text.
        grantee_id:
            The UUID of the authenticated applicant (from the JWT).

        Returns
        -------
        ApplicationResponse
            The newly created application.

        Raises
        ------
        NotFoundException
            If the targeted grant does not exist.
        ConflictException
            If the user has already submitted an application to this grant.
        """
        grant = await self.grant_repo.get_by_id(grant_id)
        if grant is None:
            raise NotFoundException(message=f"Grant with id '{grant_id}' not found")

        existing = await self.app_repo.get_by_grant_and_grantee(grant_id, grantee_id)
        if existing is not None:
            raise ConflictException(
                message="You have already submitted an application for this grant"
            )

        application = Application(
            grant_id=grant_id,
            grantee_id=grantee_id,
            proposal=data.proposal,
            status=ApplicationStatus.SUBMITTED.value,
        )
        application = await self.app_repo.create(application)
        return self._to_response(application)

    async def get_grant_applications(
        self,
        grant_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> list[ApplicationResponse]:
        """Return all applications submitted for a given grant.

        Only the grant owner (grantor) is permitted to view the full list
        of applications.

        Parameters
        ----------
        grant_id:
            PK of the grant whose applications to retrieve.
        user_id:
            The authenticated user making the request.

        Returns
        -------
        list[ApplicationResponse]
            All applications for the specified grant.

        Raises
        ------
        NotFoundException
            If the grant does not exist.
        ForbiddenException
            If the requesting user is not the grant owner.
        """
        grant = await self.grant_repo.get_by_id(grant_id)
        if grant is None:
            raise NotFoundException(message=f"Grant with id '{grant_id}' not found")

        if grant.grantor_id != user_id:
            raise ForbiddenException(
                message="Only the grant owner can view applications for this grant"
            )

        applications = await self.app_repo.get_by_grant_id(grant_id)
        return [self._to_response(app) for app in applications]

    async def get_application(
        self,
        app_id: uuid.UUID,
        user_id: uuid.UUID,
        user_roles: list[str],
    ) -> ApplicationResponse:
        """Retrieve a single application by its primary key.

        Access is granted if the requesting user is:
        * the **applicant** (grantee who submitted it),
        * the **grant owner** (grantor of the associated grant), or
        * an **ADMIN**.

        Parameters
        ----------
        app_id:
            PK of the application to retrieve.
        user_id:
            The authenticated user making the request.
        user_roles:
            Role names of the authenticated user (from the JWT).

        Returns
        -------
        ApplicationResponse
            The requested application.

        Raises
        ------
        NotFoundException
            If the application does not exist.
        ForbiddenException
            If the user has no authorization to view this application.
        """
        application = await self.app_repo.get_by_id(app_id)
        if application is None:
            raise NotFoundException(
                message=f"Application with id '{app_id}' not found"
            )

        is_applicant = application.grantee_id == user_id
        is_admin = "ADMIN" in user_roles

        # Check if the requesting user is the grant owner
        is_grant_owner = False
        if application.grant is not None:
            is_grant_owner = application.grant.grantor_id == user_id
        else:
            # Relationship not loaded – fall back to a direct lookup
            grant = await self.grant_repo.get_by_id(application.grant_id)
            if grant is not None:
                is_grant_owner = grant.grantor_id == user_id

        if not (is_applicant or is_grant_owner or is_admin):
            raise ForbiddenException(
                message="You do not have permission to view this application"
            )

        return self._to_response(application)
