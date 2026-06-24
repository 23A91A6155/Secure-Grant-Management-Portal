"""
Google OAuth2 helpers – URL generation, token exchange, and profile fetch.
"""

from urllib.parse import urlencode

import httpx

from app.core.config import get_settings

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"


def get_google_auth_url() -> str:
    """Build the Google OAuth2 authorization URL.

    The returned URL will redirect the user to Google's consent screen
    requesting ``email`` and ``profile`` scopes.

    Returns
    -------
    str
        Fully-qualified Google OAuth2 authorization URL.
    """
    settings = get_settings()
    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "offline",
        "prompt": "consent",
    }
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"


async def get_google_tokens(code: str) -> dict:
    """Exchange an authorization *code* for Google OAuth2 tokens.

    Parameters
    ----------
    code:
        The authorization code returned by Google after user consent.

    Returns
    -------
    dict
        Token response containing ``access_token``, ``id_token``,
        ``refresh_token`` (if granted), ``expires_in``, and ``token_type``.

    Raises
    ------
    httpx.HTTPStatusError
        If Google responds with a non-2xx status code.
    """
    settings = get_settings()
    payload = {
        "code": code,
        "client_id": settings.GOOGLE_CLIENT_ID,
        "client_secret": settings.GOOGLE_CLIENT_SECRET,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "grant_type": "authorization_code",
    }
    async with httpx.AsyncClient() as client:
        response = await client.post(GOOGLE_TOKEN_URL, data=payload)
        response.raise_for_status()
        return response.json()


async def get_google_user_info(access_token: str) -> dict:
    """Fetch the authenticated user's profile from Google.

    Parameters
    ----------
    access_token:
        A valid Google OAuth2 access token.

    Returns
    -------
    dict
        User profile containing at least ``id``, ``email``,
        ``verified_email``, ``name``, and ``picture``.

    Raises
    ------
    httpx.HTTPStatusError
        If Google responds with a non-2xx status code.
    """
    headers = {"Authorization": f"Bearer {access_token}"}
    async with httpx.AsyncClient() as client:
        response = await client.get(GOOGLE_USERINFO_URL, headers=headers)
        response.raise_for_status()
        return response.json()
