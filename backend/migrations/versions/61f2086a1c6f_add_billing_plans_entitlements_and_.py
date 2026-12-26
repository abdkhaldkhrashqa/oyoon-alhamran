"""Add billing plans, entitlements and subscriptions."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "61f2086a1c6f"
down_revision: Union[str, Sequence[str], None] = "0af37d6ea8b4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


FREE_ID = "00000000-0000-4000-8000-000000000001"
BASIC_ID = "00000000-0000-4000-8000-000000000002"
ADVANCED_ID = "00000000-0000-4000-8000-000000000003"
PREMIUM_ID = "00000000-0000-4000-8000-000000000004"


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS billing")

    op.create_table(
        "plans",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(40), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("sort_order", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("price_minor", sa.Integer(), nullable=True),
        sa.Column("currency", sa.CHAR(3), nullable=True),
        sa.Column("billing_interval", sa.String(10), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "billing_interval IS NULL OR billing_interval IN ('month', 'year')",
            name="ck_plans_valid_billing_interval",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_plans"),
        sa.UniqueConstraint("code", name="uq_plans_code"),
        schema="billing",
    )

    op.create_table(
        "plan_limits",
        sa.Column("plan_id", sa.Uuid(), nullable=False),
        sa.Column("limit_key", sa.String(40), nullable=False),
        sa.Column("limit_value", sa.BigInteger(), nullable=False),
        sa.Column("period", sa.String(10), nullable=False),
        sa.CheckConstraint(
            "limit_key IN ('ai_messages', 'file_uploads', 'max_file_size_bytes', 'quiz_generations', 'study_spaces')",
            name="ck_plan_limits_valid_limit_key",
        ),
        sa.CheckConstraint("period IN ('day', 'month', 'lifetime', 'none')", name="ck_plan_limits_valid_period"),
        sa.CheckConstraint("limit_value >= 0", name="ck_plan_limits_nonnegative_limit_value"),
        sa.ForeignKeyConstraint(
            ["plan_id"], ["billing.plans.id"],
            name="fk_plan_limits_plan_id_plans", ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("plan_id", "limit_key", name="pk_plan_limits"),
        schema="billing",
    )

    op.create_table(
        "plan_translations",
        sa.Column("plan_id", sa.Uuid(), nullable=False),
        sa.Column("language_code", sa.String(10), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("description", sa.String(500), nullable=True),
        sa.ForeignKeyConstraint(
            ["language_code"], ["ref.languages.code"],
            name="fk_plan_translations_language_code_languages",
        ),
        sa.ForeignKeyConstraint(
            ["plan_id"], ["billing.plans.id"],
            name="fk_plan_translations_plan_id_plans", ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("plan_id", "language_code", name="pk_plan_translations"),
        schema="billing",
    )

    op.create_table(
        "subscriptions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("plan_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(20), server_default=sa.text("'active'"), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("source", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "source IN ('admin_grant', 'payment')",
            name="ck_subscriptions_valid_source",
        ),
        sa.CheckConstraint(
            "status IN ('active', 'canceled', 'expired')",
            name="ck_subscriptions_valid_status",
        ),
        sa.ForeignKeyConstraint(
            ["plan_id"],
            ["billing.plans.id"],
            name="fk_subscriptions_plan_id_plans",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["identity.users.id"],
            name="fk_subscriptions_user_id_users",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_subscriptions"),
        schema="billing",
    )

    op.create_index(
        "uq_billing_active_subscription_user",
        "subscriptions",
        ["user_id"],
        unique=True,
        schema="billing",
        postgresql_where=sa.text("status = 'active'"),
    )

    # Seed plans.
    op.execute(sa.text("""
        INSERT INTO billing.plans (id, code, is_active, sort_order)
        VALUES
            (CAST(:free_id AS uuid), 'free', TRUE, 0),
            (CAST(:basic_id AS uuid), 'basic', FALSE, 1),
            (CAST(:advanced_id AS uuid), 'advanced', FALSE, 2),
            (CAST(:premium_id AS uuid), 'premium', FALSE, 3)
    """).bindparams(
        free_id=FREE_ID,
        basic_id=BASIC_ID,
        advanced_id=ADVANCED_ID,
        premium_id=PREMIUM_ID,
    ))

    # Seed Arabic and English translations.
    op.execute(sa.text("""
        INSERT INTO billing.plan_translations
            (plan_id, language_code, name, description)
        VALUES
            (CAST(:free_id AS uuid), 'ar', 'مجانية', NULL),
            (CAST(:free_id AS uuid), 'en', 'Free', NULL),
            (CAST(:basic_id AS uuid), 'ar', 'أساسية', NULL),
            (CAST(:basic_id AS uuid), 'en', 'Basic', NULL),
            (CAST(:advanced_id AS uuid), 'ar', 'متقدمة', NULL),
            (CAST(:advanced_id AS uuid), 'en', 'Advanced', NULL),
            (CAST(:premium_id AS uuid), 'ar', 'مميزة', NULL),
            (CAST(:premium_id AS uuid), 'en', 'Premium', NULL)
    """).bindparams(
        free_id=FREE_ID,
        basic_id=BASIC_ID,
        advanced_id=ADVANCED_ID,
        premium_id=PREMIUM_ID,
    ))

    # Seed free-plan limits.
    op.execute(sa.text("""
        INSERT INTO billing.plan_limits
            (plan_id, limit_key, limit_value, period)
        VALUES
            (CAST(:free_id AS uuid), 'ai_messages', 50, 'day'),
            (CAST(:free_id AS uuid), 'file_uploads', 20, 'month'),
            (CAST(:free_id AS uuid), 'max_file_size_bytes', 26214400, 'none'),
            (CAST(:free_id AS uuid), 'quiz_generations', 10, 'day'),
            (CAST(:free_id AS uuid), 'study_spaces', 20, 'lifetime')
    """).bindparams(free_id=FREE_ID))

    # Seed billing.manage permission.
    op.execute(sa.text("""
        INSERT INTO identity.permissions (name, description)
        VALUES ('billing.manage', 'Manage plans and user subscriptions')
        ON CONFLICT (name) DO UPDATE
        SET description = EXCLUDED.description
    """))

    # Grant billing.manage to admin and owner roles.
    op.execute(sa.text("""
        INSERT INTO identity.role_permissions (role_id, permission_id)
        SELECT r.id, p.id
        FROM identity.roles r
        CROSS JOIN identity.permissions p
        WHERE r.name IN ('admin', 'owner')
          AND p.name = 'billing.manage'
        ON CONFLICT DO NOTHING
    """))

    # Application database privileges.
    op.execute("GRANT USAGE ON SCHEMA billing TO oyoon_app")
    op.execute("GRANT SELECT, INSERT, UPDATE ON billing.plans TO oyoon_app")
    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE "
        "ON billing.plan_translations, billing.plan_limits TO oyoon_app"
    )
    op.execute("GRANT SELECT, INSERT, UPDATE ON billing.subscriptions TO oyoon_app")


def downgrade() -> None:
    op.execute("REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA billing FROM oyoon_app")
    op.execute("REVOKE USAGE ON SCHEMA billing FROM oyoon_app")

    op.execute("""
        DELETE FROM identity.role_permissions
        WHERE permission_id = (
            SELECT id FROM identity.permissions WHERE name = 'billing.manage'
        )
    """)
    op.execute("DELETE FROM identity.permissions WHERE name = 'billing.manage'")

    op.drop_index(
        "uq_billing_active_subscription_user",
        table_name="subscriptions",
        schema="billing",
    )
    op.drop_table("subscriptions", schema="billing")
    op.drop_table("plan_translations", schema="billing")
    op.drop_table("plan_limits", schema="billing")
    op.drop_table("plans", schema="billing")
    op.execute("DROP SCHEMA billing")
