"""Claim work in short transactions and fence writes from expired workers."""

import json
from dataclasses import asdict, dataclass

from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.enrichment.extraction import Candidate
from backend.scraping.search import SearchResult


@dataclass(frozen=True)
class Claim:
    """Identify one lease by the immutable job ID and increasing attempt number."""

    id: int
    attempts: int
    original_description: str
    gtin: str | None


def claim(session: Session) -> Claim | None:
    """Reserve one due job, retiring repeatedly interrupted jobs along the way."""
    statement = text("""
        WITH candidate AS (
            SELECT id FROM enrichment_jobs
            WHERE status IN ('queued', 'running')
              AND coalesce(lease_until, next_attempt_at) <= statement_timestamp()
            ORDER BY coalesce(lease_until, next_attempt_at), id
            LIMIT 1 FOR UPDATE SKIP LOCKED
        )
        UPDATE enrichment_jobs j SET
            status = CASE WHEN attempts >= 3 THEN 'failed' ELSE 'running' END,
            lease_until = CASE WHEN attempts < 3 THEN clock_timestamp() + interval '60 seconds' END,
            error = CASE WHEN attempts >= 3 THEN 'LeaseExpired' END,
            attempts = least(attempts + 1, 3), updated_at = clock_timestamp()
        FROM candidate c, products p
        WHERE j.id = c.id AND p.id = j.product_id
        RETURNING j.id, j.attempts, j.status, p.original_description, p.gtin
    """)
    while row := session.execute(statement).first():
        if row.status == "running":
            return Claim(row.id, row.attempts, row.original_description, row.gtin)
    return None


def finish(
    session: Session,
    job: Claim,
    *,
    search_results: list[SearchResult] | None = None,
    queries: list[str] | None = None,
    candidate: Candidate | None = None,
    error: str | None = None,
) -> bool:
    """Publish a candidate or schedule a retry while the lease is current."""
    if error:
        if queries or candidate:
            raise ValueError("Cannot publish a failed discovery")
    elif not queries or not candidate:
        raise ValueError("Discovery requires queries and a candidate")
    result = session.execute(
        text("""
            UPDATE enrichment_jobs SET
                status = CASE WHEN CAST(:error AS text) IS NULL THEN 'ready'
                              WHEN attempts >= 3 THEN 'failed' ELSE 'queued' END,
                search_results = CAST(:search_results AS jsonb),
                queries = :queries, candidate = CAST(:candidate AS jsonb),
                error = :error, lease_until = NULL,
                next_attempt_at = clock_timestamp() + interval '10 seconds' * attempts,
                updated_at = clock_timestamp()
            WHERE id = :id AND attempts = :attempts AND status = 'running'
              AND lease_until > clock_timestamp()
            RETURNING id
        """),
        dict(
            id=job.id,
            attempts=job.attempts,
            search_results=json.dumps([asdict(hit) for hit in search_results or []]),
            queries=queries,
            error=error,
            candidate=candidate.model_dump_json() if candidate else None,
        ),
    )
    return result.scalar_one_or_none() is not None
