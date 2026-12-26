from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PlanLimit(Base):
    __tablename__ = "plan_limits"

    __table_args__ = (
        CheckConstraint(
            "limit_key IN ('ai_messages', 'file_uploads', "
            "'max_file_size_bytes', 'quiz_generations', 'study_spaces')",
            name="valid_limit_key",
        ),
        CheckConstraint(
            "limit_value >= 0",
            name="nonnegative_limit_value",
        ),
        CheckConstraint(
            "period IN ('day', 'month', 'lifetime', 'none')",
            name="valid_period",
        ),
        {"schema": "billing"},
    )

    plan_id: Mapped[object] = mapped_column(
        ForeignKey("billing.plans.id", ondelete="CASCADE"),
        primary_key=True,
    )

    limit_key: Mapped[str] = mapped_column(
        String(40),
        primary_key=True,
    )

    limit_value: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )

    period: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )
