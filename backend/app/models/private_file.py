import uuid
from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CHAR,
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PrivateFile(Base):
    """File metadata. Rows are never removed: uploads stay countable after deletion."""

    __tablename__ = "private_files"
    __table_args__ = (
        CheckConstraint("size_bytes > 0", name="positive_size"),
        CheckConstraint("sha256 ~ '^[0-9a-f]{64}$'", name="valid_sha256"),
        CheckConstraint(
            "storage_key ~ '^[0-9a-f]{2}/[0-9a-f]{32}$'", name="valid_storage_key"
        ),
        CheckConstraint(
            "purged_at IS NULL OR deleted_at IS NOT NULL", name="purged_only_if_deleted"
        ),
        Index("ix_private_files_owner_created", "owner_user_id", "created_at"),
        Index(
            "uq_private_files_owner_active_content",
            "owner_user_id",
            "sha256",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
        {"schema": "files"},
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    owner_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("identity.users.id", ondelete="RESTRICT"), nullable=False
    )
    original_name: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    purged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PrivateFileEvent(Base):
    """Append-only audit trail."""

    __tablename__ = "private_file_events"
    __table_args__ = (
        CheckConstraint(
            "action IN ('uploaded', 'downloaded', 'deleted')", name="valid_action"
        ),
        Index("ix_private_file_events_file_occurred", "file_id", "occurred_at"),
        {"schema": "files"},
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    file_id: Mapped[UUID] = mapped_column(
        ForeignKey("files.private_files.id", ondelete="CASCADE"), nullable=False
    )
    actor_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("identity.users.id", ondelete="RESTRICT"), nullable=False
    )
    action: Mapped[str] = mapped_column(String(20), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
