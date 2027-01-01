import uuid
from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class TrackExamSubjectGroup(Base):
    __tablename__ = "track_exam_subject_groups"

    __table_args__ = (
        UniqueConstraint(
            "track_id",
            "code",
            name="uq_exam_groups_track_code",
        ),
        UniqueConstraint(
            "id",
            "track_id",
            name="uq_exam_groups_id_track",
        ),
        CheckConstraint(
            "selection_count > 0",
            name="ck_exam_groups_selection_count",
        ),
        {"schema": "academic"},
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    track_id: Mapped[UUID] = mapped_column(
        ForeignKey("academic.tracks.id", ondelete="RESTRICT"),
        nullable=False,
    )

    code: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    name_ar: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    name_en: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    selection_count: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        default=1,
        server_default="1",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
