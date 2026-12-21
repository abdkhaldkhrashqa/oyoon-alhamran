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


class TeacherApplicationHistory(Base):
    __tablename__ = "teacher_application_history"

    __table_args__ = (
        CheckConstraint(
            "old_status IS NULL OR old_status IN "
            "('draft', 'submitted', 'under_review', "
            "'approved', 'rejected', 'withdrawn')",
            name="valid_old_status",
        ),
        CheckConstraint(
            "new_status IN "
            "('draft', 'submitted', 'under_review', "
            "'approved', 'rejected', 'withdrawn')",
            name="valid_new_status",
        ),
        Index(
            "ix_identity_teacher_application_history_application_created",
            "application_id",
            "created_at",
        ),
        {"schema": "identity"},
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    application_id: Mapped[UUID] = mapped_column(
        ForeignKey("identity.teacher_applications.id"),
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

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )