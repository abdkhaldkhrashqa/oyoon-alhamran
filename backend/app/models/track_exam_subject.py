import uuid
from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.schema import conv

from app.db.base import Base


class TrackExamSubject(Base):
    __tablename__ = "track_exam_subjects"

    __table_args__ = (
        ForeignKeyConstraint(
            ["track_subject_id", "track_id"],
            ["academic.track_subjects.id", "academic.track_subjects.track_id"],
            name="fk_exam_subject_track_subject",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["group_id", "track_id"],
            ["academic.track_exam_subject_groups.id", "academic.track_exam_subject_groups.track_id"],
            name="fk_exam_subject_group",
            ondelete="RESTRICT",
        ),
        UniqueConstraint(
            "track_id",
            "track_subject_id",
            name="uq_exam_subject_track_subject",
        ),
        CheckConstraint(
            "(exam_type = 'required' AND group_id IS NULL) OR "
            "(exam_type = 'choice' AND group_id IS NOT NULL)",
            name=conv("ck_exam_subject_type"),
        ),
        {"schema": "academic"},
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    track_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    track_subject_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    exam_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    group_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

