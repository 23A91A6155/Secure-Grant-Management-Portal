"""
SQLAlchemy declarative base and portable UUID type for all ORM models.

The GUID type automatically picks the right storage backend:
PostgreSQL → native UUID column,  everything else → CHAR(36).
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, TypeDecorator, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class GUID(TypeDecorator):
    """Platform-independent UUID column type.

    Uses PostgreSQL's native UUID when available, falls back to CHAR(36)
    for SQLite and other databases.
    """

    impl = String(36)
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PG_UUID(as_uuid=True))
        return dialect.type_descriptor(String(36))

    def process_bind_param(self, value, dialect):
        if value is not None:
            if isinstance(value, uuid.UUID):
                return str(value) if dialect.name != "postgresql" else value
            return str(value)
        return value

    def process_result_value(self, value, dialect):
        if value is not None:
            if not isinstance(value, uuid.UUID):
                return uuid.UUID(str(value))
        return value


class Base(DeclarativeBase):
    """Application-wide declarative base.

    Provides no columns by default – individual models opt-in to
    whatever primary-key / timestamp strategy they need.
    """

    pass
