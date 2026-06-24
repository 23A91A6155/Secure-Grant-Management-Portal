"""Authentication service – registration, login, and OAuth flows."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    BadRequestException,
    ConflictException,
    UnauthorizedException,
)
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.repositories.role_repository import RoleRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
)


class AuthService:
    """Encapsulates authentication and identity management business logic."""

    def __init__(self, db: AsyncSession) -> None:
        self.user_repo = UserRepository(db)
        self.role_repo = RoleRepository(db)

    # ── public methods ────────────────────────────────────────────────

    async def register(self, data: RegisterRequest) -> RegisterResponse:
        """Register a new user with email/password credentials.

        Steps
        -----
        1. Verify the e-mail is not already taken.
        2. Hash the plain-text password with bcrypt.
        3. Persist the new ``User`` row.
        4. Assign the default ``GRANTEE`` role.
        5. Return a slim registration response.

        Raises
        ------
        ConflictException
            If a user with the same e-mail already exists.
        BadRequestException
            If the default GRANTEE role has not been seeded in the database.
        """
        existing_user = await self.user_repo.get_by_email(data.email)
        if existing_user is not None:
            raise ConflictException(message="A user with this email already exists")

        hashed = hash_password(data.password)

        user = User(
            name=data.name,
            email=data.email,
            password_hash=hashed,
        )
        user = await self.user_repo.create(user)

        # Assign default GRANTEE role
        grantee_role = await self.role_repo.get_by_name("GRANTEE")
        if grantee_role is None:
            raise BadRequestException(
                message="Default role GRANTEE is not configured. Please contact an administrator."
            )
        await self.user_repo.add_role(user, grantee_role)

        return RegisterResponse(
            id=user.id,
            name=user.name,
            email=user.email,
        )

    async def login(self, data: LoginRequest) -> TokenResponse:
        """Authenticate a user via email + password and return a JWT.

        Raises
        ------
        UnauthorizedException
            If the email is not registered or the password is incorrect.
        """
        user = await self.user_repo.get_by_email(data.email)
        if user is None:
            raise UnauthorizedException(message="Invalid email or password")

        if user.password_hash is None or not verify_password(data.password, user.password_hash):
            raise UnauthorizedException(message="Invalid email or password")

        role_names: list[str] = [role.name for role in user.roles]

        token = create_access_token(
            user_id=str(user.id),
            roles=role_names,
        )

        return TokenResponse(accessToken=token)

    async def oauth_login(
        self,
        email: str,
        name: str,
        oauth_provider: str,
        oauth_id: str,
    ) -> TokenResponse:
        """Create or update a user from an OAuth provider and return a JWT.

        If the e-mail does not exist yet a new ``User`` is created with no
        password and the default ``GRANTEE`` role is assigned.  If the user
        already exists, the OAuth provider fields are updated so they stay in
        sync with the identity provider.

        Parameters
        ----------
        email:
            E-mail address reported by the OAuth provider.
        name:
            Display name reported by the OAuth provider.
        oauth_provider:
            Provider identifier (e.g. ``"google"``).
        oauth_id:
            Unique user identifier issued by the provider.

        Returns
        -------
        TokenResponse
            A freshly signed JWT containing user id and role list.
        """
        user = await self.user_repo.get_by_email(email)

        if user is None:
            # First-time OAuth login – create user without a password
            user = User(
                name=name,
                email=email,
                oauth_provider=oauth_provider,
                oauth_id=oauth_id,
            )
            user = await self.user_repo.create(user)

            # Assign default GRANTEE role
            grantee_role = await self.role_repo.get_by_name("GRANTEE")
            if grantee_role is not None:
                await self.user_repo.add_role(user, grantee_role)
        else:
            # Returning user – update provider info if it changed
            needs_update = False
            if user.oauth_provider != oauth_provider:
                user.oauth_provider = oauth_provider
                needs_update = True
            if user.oauth_id != oauth_id:
                user.oauth_id = oauth_id
                needs_update = True
            if needs_update:
                await self.user_repo.db.commit()
                await self.user_repo.db.refresh(user)

        role_names: list[str] = [role.name for role in user.roles]

        token = create_access_token(
            user_id=str(user.id),
            roles=role_names,
        )

        return TokenResponse(accessToken=token)
