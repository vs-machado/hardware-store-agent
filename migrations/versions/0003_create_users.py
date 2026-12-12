"""Create local users for administrative actions."""

import sqlalchemy as sa
from alembic import op

revision = "0003_create_users"
down_revision = "0002_create_products"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create the users table."""
    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("username", sa.Text(), nullable=False, unique=True),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.CheckConstraint("role IN ('admin', 'user')", name="ck_users_role"),
        schema="public",
    )


def downgrade() -> None:
    """Drop the users table."""
    op.drop_table("users", schema="public")
