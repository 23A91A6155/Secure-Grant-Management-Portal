"""Application model – represents a grantee's proposal for a specific grant."""

import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database.base import Base, GUID


class ApplicationStatus(str, enum.Enum):
    """Lifecycle states for a grant application."""

    SUBMITTED = "SUBMITTED"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class Application(Base):
    """A grantee's proposal submitted against a :class:`Grant`.

    Attributes:
        id:         Primary key (UUID v4).
        grant_id:   FK → ``grants.id`` – the targeted funding opportunity.
        grantee_id: FK → ``users.id`` – the applicant.
        proposal:   Free-text proposal body.
        status:     Current review status (defaults to ``SUBMITTED``).
        created_at: Row creation timestamp.
        updated_at: Last-modified timestamp.
    """

    __tablename__ = "applications"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    grant_id: Mapped[uuid.UUID] = mapped_column(
        GUID(),
        ForeignKey("grants.id", ondelete="CASCADE"),
        nullable=False,
    )
    grantee_id: Mapped[uuid.UUID] = mapped_column(
        GUID(),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    proposal: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), default=ApplicationStatus.SUBMITTED.value, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # ── relationships ──────────────────────────────────────────────
    grant = relationship("Grant", back_populates="applications")
    grantee = relationship("User", back_populates="applications")
