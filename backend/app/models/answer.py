import uuid
from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, Uuid, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Answer(Base):
    __tablename__ = "answers"
    __table_args__ = (
        CheckConstraint(
            "char_length(body) BETWEEN 10 AND 8000",
            name="valid_answer_body_length",
        ),
        CheckConstraint(
            "status IN ('submitted', 'accepted', 'rejected', 'withdrawn')",
            name="valid_answer_status",
        ),
        CheckConstraint(
            "external_video_url IS NULL OR external_video_url LIKE 'https://%'",
            name="valid_external_video_url",
        ),
        Index(
            "uq_teaching_answers_active_teacher",
            "question_id",
            "teacher_user_id",
            unique=True,
            postgresql_where=text("status IN ('submitted', 'accepted')"),
        ),
        {"schema": "teaching"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    question_id: Mapped[UUID] = mapped_column(
        ForeignKey("teaching.student_questions.id", ondelete="CASCADE"), nullable=False
    )
    teacher_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("identity.users.id", ondelete="RESTRICT"), nullable=False
    )
    body: Mapped[str] = mapped_column(Text, nullable=False)
    external_video_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="submitted", server_default=text("'submitted'")
    )
    reviewed_by_user_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("identity.users.id", ondelete="RESTRICT"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    review_note: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
