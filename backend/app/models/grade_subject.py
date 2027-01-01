import uuid
from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    DateTime,
    ForeignKey,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class GradeSubject(Base):
    __tablename__ = "grade_subjects"

    __table_args__ = (
        UniqueConstraint(
            "grade_id",
            "subject_id",
            name="uq_grade_subjects_grade_subject",
        ),
        UniqueConstraint(
            "id",
            "grade_id",
            name="uq_grade_subjects_id_grade",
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

    subject_id: Mapped[UUID] = mapped_column(
        ForeignKey("academic.subjects.id", ondelete="RESTRICT"),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )