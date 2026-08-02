"""
AlphaQuant AI - Base Models

Base declarative classes and mixins for all SQLAlchemy 2.x domain models.
Provides common fields, timestamps, soft delete, and validation. Fully compatible with SQLite & PostgreSQL.
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, ClassVar, Optional

from sqlalchemy import DateTime, ForeignKey, Index, String, event
from sqlalchemy.orm import DeclarativeBase, Mapped, declared_attr, mapped_column, validates
from sqlalchemy.sql import func


class Base(DeclarativeBase):
    """
    Base declarative class for all models.

    Provides:
    - Automatic table naming from class name (snake_case plural)
    - Default 36-character UUID string primary key compatible with SQLite and PostgreSQL
    - Common metadata configuration
    """

    # Type annotation map for common types
    type_annotation_map: ClassVar[dict] = {
        uuid.UUID: String(36),
        datetime: DateTime(timezone=True),
    }

    @declared_attr.directive
    def __tablename__(cls) -> str:
        """Generate table name from class name: ClassName -> class_names."""
        name = re.sub(r"([A-Z]+)", r"_\1", cls.__name__)
        name = re.sub(r"_+", "_", name).strip("_").lower()
        if name.endswith("y"):
            return f"{name[:-1]}ies"
        elif name.endswith("s"):
            return f"{name}es"
        return f"{name}s"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
        comment="Unique identifier UUID string",
    )

    def __repr__(self) -> str:
        """Standard representation showing class name and ID."""
        return f"<{self.__class__.__name__}(id={self.id})>"


class TimestampMixin:
    """
    Mixin adding created_at and updated_at timestamps.

    Uses timezone-aware UTC timestamps with database-level defaults.
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
        comment="Record creation timestamp (UTC)",
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        onupdate=lambda: datetime.now(timezone.utc),
        server_onupdate=func.now(),
        nullable=False,
        comment="Record last update timestamp (UTC)",
    )


class SoftDeleteMixin:
    """
    Mixin adding soft delete capability.

    Records are not physically deleted but marked with deleted_at timestamp.
    """

    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        comment="Soft delete timestamp (UTC)",
    )

    @property
    def is_deleted(self) -> bool:
        """Check if record is soft deleted."""
        return self.deleted_at is not None

    def soft_delete(self) -> None:
        """Mark record as deleted."""
        self.deleted_at = datetime.now(timezone.utc)

    def restore(self) -> None:
        """Restore soft deleted record."""
        self.deleted_at = None


class AuditMixin:
    """
    Mixin adding audit fields for tracking changes.
    """

    created_by: Mapped[Optional[str]] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        comment="User ID who created this record",
    )

    updated_by: Mapped[Optional[str]] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        comment="User ID who last updated this record",
    )


class VersionMixin:
    """
    Mixin adding optimistic locking via version counter.
    """

    version: Mapped[int] = mapped_column(
        default=1,
        nullable=False,
        comment="Optimistic lock version",
    )

    def increment_version(self) -> None:
        """Increment version for optimistic locking."""
        self.version += 1


class BaseModel(Base, TimestampMixin):
    """
    Base model with UUID primary key and timestamps.
    """

    __abstract__ = True


class AuditableModel(BaseModel, AuditMixin):
    """
    Base model with UUID, timestamps, and audit fields.
    """

    __abstract__ = True


class SoftDeletableModel(BaseModel, SoftDeleteMixin):
    """
    Base model with UUID, timestamps, and soft delete.
    """

    __abstract__ = True


class FullAuditModel(AuditableModel, SoftDeleteMixin, VersionMixin):
    """
    Full-featured base model with all mixins.
    """

    __abstract__ = True


# --- Validation Helpers ---

def validate_positive(value: float | int | Decimal, field_name: str) -> float | int | Decimal:
    """Validate that a numeric value is positive."""
    if value is not None and value <= 0:
        raise ValueError(f"{field_name} must be positive")
    return value


def validate_percentage(value: float | Decimal, field_name: str) -> float | Decimal:
    """Validate that a value is a valid percentage (0-100)."""
    if value is not None and not (0 <= value <= 100):
        raise ValueError(f"{field_name} must be between 0 and 100")
    return value


# --- Event Listeners for Automatic Behavior ---

@event.listens_for(BaseModel, "before_insert", propagate=True)
def set_created_at(mapper, connection, target):
    """Ensure created_at is set on insert."""
    if getattr(target, "created_at", None) is None:
        target.created_at = datetime.now(timezone.utc)


@event.listens_for(BaseModel, "before_update", propagate=True)
def set_updated_at(mapper, connection, target):
    """Ensure updated_at is set on update."""
    target.updated_at = datetime.now(timezone.utc)