import uuid
from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    Boolean,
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


class Track(Base):
    __tablename__ = "tracks"

    __table_args__ = (
        CheckConstraint(
            "track_type IN ('academic', 'btec')",
            name="track_type",
        ),
        CheckConstraint(
            "(track_type = 'academic' AND btec_level IS NULL) OR (track_type = 'btec' AND btec_level IN (2, 3))",
            name="btec_level",
        ),
        UniqueConstraint(
            "grade_id",
            "code",
            name="uq_tracks_grade_code",
        ),
        UniqueConstraint(
            "id",
            "grade_id",
            name="uq_tracks_id_grade",
        ),
        {"schema": "academic"},
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    grade_id: Mapped[UUID] = mapped_column(
        ForeignKey("academic.grades.id", ondelete="RESTRICT"),
        nullable=False,
    )

    track_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="academic",
        server_default="academic",
    )

    btec_level: Mapped[int | None] = mapped_column(
        SmallInteger,
        nullable=True,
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

    description: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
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
