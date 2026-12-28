"""Add AI request tracking."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a7c31f9d2b10"
down_revision: Union[str, Sequence[str], None] = "61f2086a1c6f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS ai")

    op.create_table(
        "ai_requests",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("purpose", sa.String(30), nullable=False),
        sa.Column("status", sa.String(20), server_default=sa.text("'pending'"), nullable=False),
        sa.Column("language_code", sa.String(10), nullable=False),
        sa.Column("provider", sa.String(40), nullable=False),
        sa.Column("model", sa.String(100), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=True),
        sa.Column("output_tokens", sa.Integer(), nullable=True),
        sa.Column("error_code", sa.String(50), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "purpose IN ('tutor', 'language_check', 'whiteboard_explain')",
            name="ck_ai_requests_valid_purpose",
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'succeeded', 'failed')",
            name="ck_ai_requests_valid_status",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["identity.users.id"],
            name="fk_ai_requests_user_id_users", ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["language_code"], ["ref.languages.code"],
            name="fk_ai_requests_language_code_languages", ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_ai_requests"),
        schema="ai",
    )
    op.create_index(
        "ix_ai_requests_user_created",
        "ai_requests",
        ["user_id", "created_at"],
        schema="ai",
    )

    op.execute("GRANT USAGE ON SCHEMA ai TO oyoon_app")
    op.execute("GRANT SELECT, INSERT, UPDATE ON ai.ai_requests TO oyoon_app")


def downgrade() -> None:
    op.execute("REVOKE ALL PRIVILEGES ON ai.ai_requests FROM oyoon_app")
    op.execute("REVOKE USAGE ON SCHEMA ai FROM oyoon_app")
    op.drop_index("ix_ai_requests_user_created", table_name="ai_requests", schema="ai")
    op.drop_table("ai_requests", schema="ai")
    op.execute("DROP SCHEMA ai")
