"""
Security utilities – password hashing and JWT token management.
"""

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import get_settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Return a bcrypt hash of *password*."""
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    """Return ``True`` if *plain* matches the bcrypt *hashed* value."""
    return pwd_context.verify(plain, hashed)


def create_access_token(user_id: str, roles: list[str]) -> str:
    """Create a signed JWT containing the user's id and roles.

    The token includes:
    * ``sub``   – a unique JWT ID (``uuid4``)
    * ``userId`` – the caller-supplied user identifier
    * ``roles`` – list of role strings
    * ``iat``   – issued-at timestamp (UTC)
    * ``exp``   – expiration timestamp (UTC), controlled by
      :pyattr:`Settings.JWT_EXPIRE_MINUTES`

    Returns
    -------
    str
        The encoded JWT string.
    """
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)

    payload: dict[str, Any] = {
        "sub": str(uuid4()),
        "userId": user_id,
        "roles": roles,
        "iat": now,
        "exp": expire,
    }

    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT, returning its payload.

    Parameters
    ----------
    token:
        The raw JWT string (without the ``Bearer`` prefix).

    Returns
    -------
    dict[str, Any]
        The decoded payload dictionary.

    Raises
    ------
    JWTError
        If the token is invalid, expired, or cannot be decoded.
    """
    settings = get_settings()
    try:
        payload: dict[str, Any] = jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
        )
        if payload.get("userId") is None:
            raise JWTError("Token payload missing userId claim")
        return payload
    except JWTError:
        raise
