import uuid
from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class UserRole(Base):
    __tablename__ = "user_roles"

    __table_args__ = (
        Index(
            "uq_identity_user_roles_active",
            "user_id",
            "role_id",
            unique=True,
            postgresql_where=text("revoked_at IS NULL"),
        ),
        Index(
            "ix_identity_user_roles_role_id",
            "role_id",
        ),
        {"schema": "identity"},
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("identity.users.id"),
        nullable=False,
    )

    role_id: Mapped[int] = mapped_column(
        ForeignKey("identity.roles.id"),
        nullable=False,
    )

    assigned_by_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("identity.users.id"),
        nullable=True,
    )

    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    revoked_by_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("identity.users.id"),
        nullable=True,
    )
