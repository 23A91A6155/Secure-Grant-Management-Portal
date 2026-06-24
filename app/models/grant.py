"""Grant model – represents a funding opportunity created by a grantor."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database.base import Base, GUID


class Grant(Base):
    """A funding opportunity posted by a GRANTOR.

    Attributes:
        id:         Primary key (UUID v4).
        title:      Short title of the grant.
        description: Detailed description of the funding opportunity.
        amount:     Monetary value of the grant (max 12 digits, 2 decimal).
        grantor_id: FK → ``users.id`` – the user who created this grant.
        created_at: Row creation timestamp.
        updated_at: Last-modified timestamp.
    """

    __tablename__ = "grants"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    grantor_id: Mapped[uuid.UUID] = mapped_column(
        GUID(),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # ── relationships ──────────────────────────────────────────────
    grantor = relationship("User", back_populates="grants")
    applications = relationship(
        "Application",
        back_populates="grant",
        lazy="selectin",
        cascade="all, delete-orphan",
    )
