"""Read dashboard data without claiming jobs or publishing product knowledge."""

from collections import Counter

from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.schemas.enrichment import (
    EnrichmentCounts,
    EnrichmentDashboard,
    EnrichmentItem,
)

_DASHBOARD = text("""
    SELECT p.internal_code AS code, p.original_description AS name,
           CASE
               WHEN p.enrichment_status = 'enriched' THEN 'confirmed'
               WHEN p.enrichment_status = 'failed' OR j.status = 'failed' THEN 'failed'
               WHEN j.status = 'ready' AND j.candidate->>'identity' = 'confirmed'
                   THEN 'confirmed'
               WHEN j.status = 'ready' AND j.candidate IS NOT NULL THEN 'candidate'
               ELSE 'pending'
           END AS status,
           CASE WHEN j.status = 'ready' THEN j.candidate->>'url' END AS source,
           CASE WHEN j.status = 'ready' THEN
               left(coalesce(nullif(trim(j.candidate->>'markdown'), ''),
                             j.candidate->>'title'), 300)
           END AS excerpt,
           CASE WHEN j.status = 'failed' THEN j.error END AS error
    FROM products p
    LEFT JOIN enrichment_jobs j ON j.product_id = p.id
    WHERE p.active
    ORDER BY p.internal_code
""")


def read_dashboard(session: Session) -> EnrichmentDashboard:
    """Count the returned rows so concurrent job updates cannot skew totals."""
    items = [
        EnrichmentItem.model_validate(row)
        for row in session.execute(_DASHBOARD).mappings()
    ]
    counts = Counter(item.status for item in items)
    return EnrichmentDashboard(
        items=items, counts=EnrichmentCounts.model_validate(counts)
    )
