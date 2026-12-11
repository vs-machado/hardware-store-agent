"""Create the inventory product catalog."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0002_create_products"
down_revision = "0001_enable_vector"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create the products table and its GTIN lookup index."""
    op.create_table(
        "products",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("internal_code", sa.Text(), nullable=False),
        sa.Column("gtin", sa.Text()),
        sa.Column("original_description", sa.Text(), nullable=False),
        sa.Column("unit", sa.Text()),
        sa.Column("price", sa.Numeric(), nullable=False),
        sa.Column("quantity", sa.Numeric(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "enrichment", JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")
        ),
        sa.Column(
            "enrichment_status", sa.Text(), nullable=False, server_default="pending"
        ),
        sa.Column("semantic_text", sa.Text()),
        sa.Column("content_hash", sa.Text()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("enriched_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("internal_code", name="uq_products_internal_code"),
        sa.CheckConstraint("price >= 0", name="ck_products_price_nonnegative"),
        sa.CheckConstraint(
            "NOT active OR quantity > 0", name="ck_products_active_stock"
        ),
        sa.CheckConstraint(
            "enrichment_status IN ('pending', 'enriched', 'failed')",
            name="ck_products_enrichment_status",
        ),
        schema="public",
    )
    op.create_index("ix_public_products_gtin", "products", ["gtin"], schema="public")


def downgrade() -> None:
    """Drop the catalog and its associated constraints and indexes."""
    op.drop_table("products", schema="public")
