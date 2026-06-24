"""Role model – defines the available user roles (ADMIN, GRANTOR, GRANTEE)."""

import uuid

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, GUID


class Role(Base):
    """A named role used for RBAC authorization.

    Attributes:
        id:   Primary key (UUID v4).
        name: Unique role identifier (e.g. ``"ADMIN"``).
    """

    __tablename__ = "roles"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)

    # ── relationships ──────────────────────────────────────────────
    users = relationship(
        "User",
        secondary="user_roles",
        back_populates="roles",
    )
