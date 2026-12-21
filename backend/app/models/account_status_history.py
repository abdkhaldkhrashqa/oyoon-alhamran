import uuid
from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AccountStatusHistory(Base):
    __tablename__ = "account_status_history"

    __table_args__ = (
        CheckConstraint(
            "new_status IN "
            "('active', 'suspended', 'restricted', "
            "'pending_deletion', 'deleted')",
            name="valid_new_status",
        ),
        CheckConstraint(
            "old_status IS NULL OR old_status IN "
            "('active', 'suspended', 'restricted', "
            "'pending_deletion', 'deleted')",
            name="valid_old_status",
        ),
        Index(
            "ix_identity_account_status_history_user_date",
            "user_id",
            "occurred_at",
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

    old_status: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    new_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    actor_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("identity.users.id"),
        nullable=True,
    )

    reason_code: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    details: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )