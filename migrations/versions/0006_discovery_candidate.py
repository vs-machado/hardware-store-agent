"""Retain the first readable source for identity verification."""

from alembic import op

revision = "0006_discovery_candidate"
down_revision = "0005_enrichment_jobs"


def upgrade() -> None:
    """Reschedule legacy jobs that only prepared query strings."""
    op.execute("ALTER TABLE enrichment_jobs ADD candidate jsonb")
    op.execute("""
        UPDATE enrichment_jobs SET status = 'queued', attempts = 0,
            next_attempt_at = now(), updated_at = now()
        WHERE status = 'ready'
    """)


def downgrade() -> None:
    """Keep prepared queries and discard unverified source text."""
    op.drop_column("enrichment_jobs", "candidate")
