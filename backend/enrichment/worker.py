"""Prepare search inputs for pending inventory without holding database locks."""

import logging
import signal
from threading import Event

from backend.db import SessionFactory
from backend.enrichment.jobs import Claim, claim, finish


def prepare_queries(job: Claim) -> list[str]:
    """Prefer a checksum-valid GTIN and keep the normalized description as fallback."""
    description = " ".join(job.original_description.split())
    if not description:
        raise ValueError("Missing product description")
    gtin = (job.gtin or "").strip()
    if len(gtin) in (8, 12, 13, 14) and gtin.isascii() and gtin.isdigit() and int(gtin):
        checksum = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(gtin[::-1]))
        if checksum % 10 == 0 and gtin != description:
            return [gtin, description]
    return [description]


def run_once() -> bool:
    """Process one lease and return false when no job is due."""
    with SessionFactory.begin() as session:
        job = claim(session)
    if job is None:
        return False
    try:
        queries = prepare_queries(job)
    except Exception as exc:
        code = type(exc).__name__
        logging.warning("Job %d attempt %d: %s", job.id, job.attempts, code)
        with SessionFactory.begin() as session:
            finish(session, job, error=code)
    else:
        with SessionFactory.begin() as session:
            finish(session, job, queries=queries)
    return True


def main() -> None:
    """Poll until shutdown, allowing the current attempt to finish."""
    stop = Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: stop.set())
    while not stop.is_set():
        if not run_once():
            stop.wait(3)


if __name__ == "__main__":
    main()
