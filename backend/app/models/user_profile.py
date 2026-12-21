from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from uuid import UUID

from app.db.base import Base


class UserProfile(Base):
    __tablename__ = "user_profiles"

    __table_args__ = (
        CheckConstraint(
            "username ~ '^[A-Za-z0-9_]{3,30}$'",
            name="valid_username_format",
        ),
        Index(
            "uq_identity_user_profiles_username_lower",
            text("lower(username)"),
            unique=True,
        ),
        {"schema": "identity"},
    )

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("identity.users.id"),
        primary_key=True,
    )

    username: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    display_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    preferred_language: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    timezone: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )

    avatar_key: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    username_changed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )