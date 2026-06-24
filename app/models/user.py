"""User model – represents a portal user (grantor, grantee, or admin)."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database.base import Base, GUID


class User(Base):
    """A registered portal user.

    Attributes:
        id:             Primary key (UUID v4).
        name:           Full display name.
        email:          Unique login e-mail (indexed for fast lookup).
        password_hash:  bcrypt hash – ``None`` for pure OAuth users.
        oauth_provider: OAuth 2.0 provider name (e.g. ``"google"``).
        oauth_id:       Provider-specific user identifier.
        created_at:     Row creation timestamp (DB server clock).
        updated_at:     Last-modified timestamp (auto-updated on change).
    """

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True
    )
    password_hash: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    oauth_provider: Mapped[str | None] = mapped_column(String(50), nullable=True)
    oauth_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # ── relationships ──────────────────────────────────────────────
    roles = relationship(
        "Role",
        secondary="user_roles",
        back_populates="users",
        lazy="selectin",
    )
    grants = relationship(
        "Grant",
        back_populates="grantor",
        lazy="selectin",
    )
    applications = relationship(
        "Application",
        back_populates="grantee",
        lazy="selectin",
    )
