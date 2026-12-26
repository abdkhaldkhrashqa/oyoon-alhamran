from uuid import UUID

from sqlalchemy import ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PlanTranslation(Base):
    __tablename__ = "plan_translations"
    __table_args__ = {"schema": "billing"}

    plan_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("billing.plans.id", ondelete="CASCADE"),
        primary_key=True,
    )

    language_code: Mapped[str] = mapped_column(
        String(10),
        ForeignKey("ref.languages.code"),
        primary_key=True,
    )

    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
