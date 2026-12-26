import uuid
from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, SmallInteger, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AnswerRating(Base):
    __tablename__ = "answer_ratings"
    __table_args__ = (
        CheckConstraint("rating BETWEEN 1 AND 5", name="valid_answer_rating"),
        {"schema": "teaching"},
    )

    answer_id: Mapped[UUID] = mapped_column(
        ForeignKey("teaching.answers.id", ondelete="CASCADE"), primary_key=True
    )
    rater_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("identity.users.id", ondelete="RESTRICT"), primary_key=True
    )
    rating: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    comment: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
