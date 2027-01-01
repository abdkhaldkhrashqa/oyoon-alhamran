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


class StudentSubject(Base):
    __tablename__ = "student_subjects"

    __table_args__ = (
        UniqueConstraint(
            "student_profile_id",
            "grade_subject_id",
            name="uq_student_subjects_profile_grade_subject",
        ),
        ForeignKeyConstraint(
            ["student_profile_id", "grade_id"],
            ["identity.student_profiles.id", "identity.student_profiles.grade_id"],
            name="fk_student_subjects_profile_grade",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["grade_subject_id", "grade_id"],
            ["academic.grade_subjects.id", "academic.grade_subjects.grade_id"],
            name="fk_student_subjects_grade_subject",
            ondelete="RESTRICT",
        ),
        {"schema": "identity"},
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    student_profile_id: Mapped[UUID] = mapped_column(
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