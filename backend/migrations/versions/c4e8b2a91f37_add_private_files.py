"""Add private files, file audit events and the files.manage permission."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c4e8b2a91f37"
down_revision: Union[str, Sequence[str], None] = "a7c31f9d2b10"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS files")

    op.create_table(
        "private_files",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("original_name", sa.String(255), nullable=False),
        sa.Column("content_type", sa.String(100), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("sha256", sa.CHAR(64), nullable=False),
        sa.Column("storage_key", sa.String(40), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("purged_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("size_bytes > 0", name="ck_private_files_positive_size"),
        sa.CheckConstraint("sha256 ~ '^[0-9a-f]{64}$'", name="ck_private_files_valid_sha256"),
        sa.CheckConstraint(
            "storage_key ~ '^[0-9a-f]{2}/[0-9a-f]{32}$'",
            name="ck_private_files_valid_storage_key",
        ),
        sa.CheckConstraint(
            "purged_at IS NULL OR deleted_at IS NOT NULL",
            name="ck_private_files_purged_only_if_deleted",
        ),
        sa.ForeignKeyConstraint(
            ["owner_user_id"], ["identity.users.id"],
            name="fk_private_files_owner_user_id_users", ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_private_files"),
        sa.UniqueConstraint("storage_key", name="uq_private_files_storage_key"),
        schema="files",
    )
    op.create_index(
        "ix_private_files_owner_created",
        "private_files",
        ["owner_user_id", "created_at"],
        schema="files",
    )
    op.create_index(
        "uq_private_files_owner_active_content",
        "private_files",
        ["owner_user_id", "sha256"],
        unique=True,
        schema="files",
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    op.create_table(
        "private_file_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("file_id", sa.Uuid(), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), nullable=False),
        sa.Column("action", sa.String(20), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "action IN ('uploaded', 'downloaded', 'deleted')",
            name="ck_private_file_events_valid_action",
        ),
        sa.ForeignKeyConstraint(
            ["file_id"], ["files.private_files.id"],
            name="fk_private_file_events_file_id_private_files", ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["actor_user_id"], ["identity.users.id"],
            name="fk_private_file_events_actor_user_id_users", ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_private_file_events"),
        schema="files",
    )
    op.create_index(
        "ix_private_file_events_file_occurred",
        "private_file_events",
        ["file_id", "occurred_at"],
        schema="files",
    )

    op.execute("""
        INSERT INTO identity.permissions (name, description)
        VALUES ('files.manage', 'Access and delete any private file')
        ON CONFLICT (name) DO UPDATE SET description = EXCLUDED.description
    """)
    op.execute("""
        INSERT INTO identity.role_permissions (role_id, permission_id)
        SELECT r.id, p.id
        FROM identity.roles r
        CROSS JOIN identity.permissions p
        WHERE r.name = 'owner' AND p.name = 'files.manage'
        ON CONFLICT DO NOTHING
    """)

    op.execute("GRANT USAGE ON SCHEMA files TO oyoon_app")
    op.execute("GRANT SELECT, INSERT, UPDATE ON files.private_files TO oyoon_app")
    op.execute("GRANT SELECT, INSERT ON files.private_file_events TO oyoon_app")


def downgrade() -> None:
    op.execute("REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA files FROM oyoon_app")
    op.execute("REVOKE USAGE ON SCHEMA files FROM oyoon_app")
    op.execute("""
        DELETE FROM identity.role_permissions
        WHERE permission_id = (
            SELECT id FROM identity.permissions WHERE name = 'files.manage'
        )
    """)
    op.execute("DELETE FROM identity.permissions WHERE name = 'files.manage'")
    op.drop_table("private_file_events", schema="files")
    op.drop_table("private_files", schema="files")
    op.execute("DROP SCHEMA files")
