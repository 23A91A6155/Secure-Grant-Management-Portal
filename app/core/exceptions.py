"""
Custom application exceptions mapped to HTTP status codes.

Every exception carries a machine-friendly ``status_code``, a human-readable
``message``, and an optional ``errors`` list for field-level validation details.
"""

from fastapi import HTTPException, status


class AppException(HTTPException):
    """Base exception for all application-level HTTP errors."""

    def __init__(
        self,
        status_code: int,
        message: str,
        errors: list | None = None,
    ) -> None:
        self.message = message
        self.errors = errors or []
        super().__init__(status_code=status_code, detail=message)


class NotFoundException(AppException):
    """Raised when the requested resource does not exist (HTTP 404)."""

    def __init__(
        self,
        message: str = "Resource not found",
        errors: list | None = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            message=message,
            errors=errors,
        )


class UnauthorizedException(AppException):
    """Raised when authentication is missing or invalid (HTTP 401)."""

    def __init__(
        self,
        message: str = "Authentication required",
        errors: list | None = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            message=message,
            errors=errors,
        )


class ForbiddenException(AppException):
    """Raised when the user lacks the required permissions (HTTP 403)."""

    def __init__(
        self,
        message: str = "You do not have permission to access this resource",
        errors: list | None = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            message=message,
            errors=errors,
        )


class BadRequestException(AppException):
    """Raised when the request is malformed or invalid (HTTP 400)."""

    def __init__(
        self,
        message: str = "Bad request",
        errors: list | None = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            message=message,
            errors=errors,
        )


class ConflictException(AppException):
    """Raised when the request conflicts with existing state (HTTP 409)."""

    def __init__(
        self,
        message: str = "Conflict with existing resource",
        errors: list | None = None,
    ) -> None:
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            message=message,
            errors=errors,
        )
