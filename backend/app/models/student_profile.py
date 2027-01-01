import uuid
from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    String,
    Uuid,
    func,
    ForeignKeyConstraint,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    __table_args__ = (
        ForeignKeyConstraint(
            ["grade_id", "curriculum_id"],
            ["academic.grades.id", "academic.grades.curriculum_id"],
            name="fk_student_profiles_grade_curriculum",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["track_id", "grade_id"],
            ["academic.tracks.id", "academic.tracks.grade_id"],
            name="fk_student_profiles_track_grade",
            ondelete="RESTRICT",
        ),
        UniqueConstraint(
            "id",
            "grade_id",
            name="uq_student_profiles_id_grade",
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
        unique=True,
    )

    date_of_birth: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    country_code: Mapped[str | None] = mapped_column(
        String(2),
        nullable=True,
    )

    city: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    curriculum_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("academic.curricula.id", ondelete="RESTRICT"),
        nullable=True,
    )

    grade_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )

    track_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("academic.tracks.id", ondelete="RESTRICT"),
        nullable=True,
    )

    academic_year: Mapped[str | None] = mapped_column(
        String(20),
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
