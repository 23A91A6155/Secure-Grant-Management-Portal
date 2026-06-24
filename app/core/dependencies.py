"""
FastAPI dependency functions for authentication and authorization.
"""

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.core.security import decode_access_token
from app.database.session import get_db

security_scheme = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
) -> dict:
    """Extract and validate the current user from the ``Authorization`` header.

    The bearer token is decoded as a JWT.  If decoding fails or the token
    is missing required claims, an :class:`UnauthorizedException` is raised.

    Returns
    -------
    dict
        Decoded JWT payload containing at least ``userId`` and ``roles``.
    """
    try:
        payload = decode_access_token(credentials.credentials)
    except JWTError:
        raise UnauthorizedException(message="Invalid or expired token")

    if payload.get("userId") is None:
        raise UnauthorizedException(message="Token payload missing userId")

    return payload


def require_roles(*allowed_roles: str):
    """Return a FastAPI dependency that enforces role-based access control.

    Parameters
    ----------
    *allowed_roles:
        One or more role strings.  The authenticated user must possess
        **at least one** of these roles to proceed.

    Returns
    -------
    Callable
        An async dependency function suitable for use with ``Depends()``.

    Raises
    ------
    ForbiddenException
        If the user does not hold any of the *allowed_roles*.

    Example
    -------
    .. code-block:: python

        @router.get("/admin-only")
        async def admin_view(
            user: dict = Depends(require_roles("admin")),
        ):
            ...
    """

    async def role_checker(
        current_user: dict = Depends(get_current_user),
    ) -> dict:
        user_roles: list[str] = current_user.get("roles", [])
        if not any(role in allowed_roles for role in user_roles):
            raise ForbiddenException(
                message="You do not have permission to access this resource"
            )
        return current_user

    return role_checker
