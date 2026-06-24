"""
JWT token tests.

Tests for JWT creation, decoding, validation, and payload structure.
"""

import pytest
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError

from app.core.security import create_access_token, decode_access_token
from app.core.config import get_settings


@pytest.mark.asyncio
async def test_create_and_decode_token():
    """A created token can be decoded and contains the correct userId and roles."""
    user_id = "550e8400-e29b-41d4-a716-446655440000"
    roles = ["GRANTOR", "GRANTEE"]

    token = create_access_token(user_id, roles)
    payload = decode_access_token(token)

    assert payload["userId"] == user_id
    assert payload["roles"] == roles


@pytest.mark.asyncio
async def test_decode_invalid_token():
    """Decoding a garbage token raises JWTError."""
    with pytest.raises(JWTError):
        decode_access_token("this.is.not.a.valid.jwt")


@pytest.mark.asyncio
async def test_decode_expired_token():
    """An expired token raises JWTError on decode."""
    settings = get_settings()

    # Create a token that expired 1 hour ago
    now = datetime.now(timezone.utc)
    payload = {
        "sub": "test-sub",
        "userId": "550e8400-e29b-41d4-a716-446655440000",
        "roles": ["GRANTEE"],
        "iat": now - timedelta(hours=2),
        "exp": now - timedelta(hours=1),
    }
    expired_token = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

    with pytest.raises(JWTError):
        decode_access_token(expired_token)


@pytest.mark.asyncio
async def test_token_contains_required_fields():
    """JWT payload must contain userId, roles, iat, and exp."""
    token = create_access_token("test-user-id", ["ADMIN"])
    payload = decode_access_token(token)

    assert "userId" in payload
    assert "roles" in payload
    assert "iat" in payload
    assert "exp" in payload
    assert "sub" in payload


@pytest.mark.asyncio
async def test_token_with_wrong_secret():
    """A token signed with a different secret cannot be decoded."""
    settings = get_settings()

    # Create token with a different secret
    now = datetime.now(timezone.utc)
    payload = {
        "sub": "test-sub",
        "userId": "test-id",
        "roles": ["GRANTEE"],
        "iat": now,
        "exp": now + timedelta(hours=1),
    }
    bad_token = jwt.encode(payload, "wrong-secret-key", algorithm=settings.JWT_ALGORITHM)

    with pytest.raises(JWTError):
        decode_access_token(bad_token)


@pytest.mark.asyncio
async def test_token_missing_user_id():
    """A token without userId claim should raise JWTError."""
    settings = get_settings()

    now = datetime.now(timezone.utc)
    payload = {
        "sub": "test-sub",
        "roles": ["GRANTEE"],
        "iat": now,
        "exp": now + timedelta(hours=1),
    }
    token = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

    with pytest.raises(JWTError):
        decode_access_token(token)
