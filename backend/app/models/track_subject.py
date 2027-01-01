import uuid
from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    DateTime,
    ForeignKeyConstraint,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class TrackSubject(Base):
    __tablename__ = "track_subjects"

    __table_args__ = (
        UniqueConstraint(
            "id",
            "track_id",
            name="uq_track_subjects_id_track",
        ),
        UniqueConstraint(
            "track_id",
            "grade_subject_id",
            name="uq_track_subjects_track_grade_subject",
        ),
        ForeignKeyConstraint(
            ["track_id", "grade_id"],
            ["academic.tracks.id", "academic.tracks.grade_id"],
            name="fk_track_subjects_track_grade",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["grade_subject_id", "grade_id"],
            ["academic.grade_subjects.id", "academic.grade_subjects.grade_id"],
            name="fk_track_subjects_grade_subject",
            ondelete="RESTRICT",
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

    grade_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    grade_subject_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )