import uuid
from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class UserConsent(Base):
    __tablename__ = "user_consents"

    __table_args__ = (
        CheckConstraint(
            "document_type IN ('terms', 'privacy_policy')",
            name="valid_document_type",
        ),
        CheckConstraint(
            "consent_status IN ('granted', 'revoked')",
            name="valid_consent_status",
        ),
        Index(
            "ix_identity_user_consents_user_occurred",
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

    document_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    document_version: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    consent_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    source: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )