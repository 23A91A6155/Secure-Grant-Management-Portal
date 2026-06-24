"""
Authentication API routes.

Handles user registration, login, and Google OAuth2 authentication flows.
"""

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.services.auth_service import AuthService
from app.schemas.auth import (
    RegisterRequest,
    RegisterResponse,
    LoginRequest,
    TokenResponse,
)
from app.core.oauth import get_google_auth_url, get_google_tokens, get_google_user_info

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="Register a new user with email and password. The user is automatically assigned the GRANTEE role.",
)
async def register(
    data: RegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> RegisterResponse:
    """Register a new user account."""
    service = AuthService(db)
    return await service.register(data)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login with email and password",
    description="Authenticate with email and password to receive a JWT access token.",
)
async def login(
    data: LoginRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Authenticate user and return JWT token."""
    service = AuthService(db)
    return await service.login(data)


@router.get(
    "/google",
    summary="Initiate Google OAuth2 login",
    description="Redirects the user to Google's OAuth2 consent screen.",
)
async def google_login() -> RedirectResponse:
    """Redirect to Google OAuth2 authorization page."""
    auth_url = get_google_auth_url()
    return RedirectResponse(url=auth_url)


@router.get(
    "/google/callback",
    response_model=TokenResponse,
    summary="Google OAuth2 callback",
    description="Handles the OAuth2 callback from Google. Exchanges the authorization code for user info and returns a JWT.",
)
async def google_callback(
    code: str,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Handle Google OAuth2 callback and return JWT token."""
    # Exchange authorization code for tokens
    tokens = await get_google_tokens(code)
    access_token = tokens.get("access_token")

    if not access_token:
        from app.core.exceptions import BadRequestException
        raise BadRequestException(message="Failed to obtain access token from Google")

    # Fetch user profile from Google
    user_info = await get_google_user_info(access_token)

    email = user_info.get("email")
    name = user_info.get("name", email.split("@")[0] if email else "Google User")
    oauth_id = user_info.get("id")

    if not email or not oauth_id:
        from app.core.exceptions import BadRequestException
        raise BadRequestException(message="Failed to retrieve user information from Google")

    # Create or update user and return JWT
    service = AuthService(db)
    return await service.oauth_login(
        email=email,
        name=name,
        oauth_provider="google",
        oauth_id=oauth_id,
    )
