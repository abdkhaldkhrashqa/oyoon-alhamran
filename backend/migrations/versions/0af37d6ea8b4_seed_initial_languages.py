"""Seed initial supported languages."""

from alembic import op
import sqlalchemy as sa


revision = "0af37d6ea8b4"
down_revision = "1757f16c6cee"
branch_labels = None
depends_on = None


def upgrade() -> None:
    languages = sa.table(
        "languages",
        sa.column("code", sa.String(10)),
        sa.column("name", sa.String(100)),
        sa.column("enabled", sa.Boolean()),
        schema="ref",
    )

    op.bulk_insert(
        languages,
        [
            {"code": "ar", "name": "Arabic", "enabled": True},
            {"code": "en", "name": "English", "enabled": True},
        ],
    )


def downgrade() -> None:
    op.execute(
        sa.text(
            "DELETE FROM ref.languages WHERE code IN ('ar', 'en')"
        )
    )