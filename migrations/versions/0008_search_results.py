"""Retain unverified search hits separately from extracted evidence."""

from alembic import op

revision = "0008_search_results"
down_revision = "0007_catalogs"


def upgrade() -> None:
    """Leave existing jobs intact until their next discovery attempt."""
    op.execute("""
        ALTER TABLE enrichment_jobs ADD search_results jsonb NOT NULL DEFAULT '[]'
        CHECK (jsonb_typeof(search_results) = 'array'
               AND jsonb_array_length(search_results) <= 5)
    """)


def downgrade() -> None:
    """Discard search hits while preserving selected candidates."""
    op.drop_column("enrichment_jobs", "search_results")
