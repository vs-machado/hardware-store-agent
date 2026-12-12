"""Create the inventory import history and staging metadata."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0004_create_import_runs"
down_revision = "0003_create_users"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create import runs with an owner and a foreign-key lookup index."""
    op.create_table(
        "import_runs",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("filename", sa.Text(), nullable=False),
        sa.Column("file_hash", sa.Text(), nullable=False),
        sa.Column("catalog_hash", sa.Text()),
        sa.Column("status", sa.String(8), nullable=False, server_default="pending"),
        sa.Column("counts", JSONB()),
        sa.Column("error", sa.Text()),
        sa.Column("temporary_path", sa.Text()),
        sa.Column(
            "user_id", sa.BigInteger(), sa.ForeignKey("public.users.id"), nullable=False
        ),
        sa.Column(
            "started_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint(
            "status IN ('pending', 'ready', 'applying', 'applied', 'failed')",
            name="import_run_status",
        ),
        schema="public",
    )
    op.create_index(
        "ix_public_import_runs_user_id", "import_runs", ["user_id"], schema="public"
    )


def downgrade() -> None:
    """Drop import history before dropping its referenced users."""
    op.drop_table("import_runs", schema="public")
