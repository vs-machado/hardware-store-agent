"""Discover sources for pending inventory without holding database locks."""

import asyncio
import logging
import signal
from threading import Event
from urllib.parse import urlsplit

import httpx

from backend.db import SessionFactory
from backend.enrichment.jobs import Claim, claim, finish
from backend.scraping.crawl import CrawlResult, crawl
from backend.scraping.search import search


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


class NoReadableSource(Exception):
    """No candidate yielded readable HTML."""


async def discover(queries: list[str]) -> CrawlResult:
    """Try ranked sources sequentially, falling back to the next query."""
    seen = set()
    for query in queries:
        for hit in await search(query):
            if hit.url in seen or urlsplit(hit.url).path.lower().endswith(".pdf"):
                continue
            seen.add(hit.url)
            try:
                return await crawl(hit.url)
            except (
                httpx.HTTPError,
                httpx.InvalidURL,
                ValueError,
                OSError,
                asyncio.TimeoutError,
            ):
                continue
    raise NoReadableSource


async def _within_lease(queries: list[str]) -> CrawlResult:
    # Leave time to close Chromium and record failures before the 60s lease ends.
    return await asyncio.wait_for(discover(queries), timeout=50)


def run_once() -> bool:
    """Process one lease and return false when no job is due."""
    with SessionFactory.begin() as session:
        job = claim(session)
    if job is None:
        return False
    try:
        queries = prepare_queries(job)
        candidate = asyncio.run(_within_lease(queries))
    except Exception as exc:
        code = type(exc).__name__
        logging.warning("Job %d attempt %d: %s", job.id, job.attempts, code)
        with SessionFactory.begin() as session:
            finish(session, job, error=code)
    else:
        with SessionFactory.begin() as session:
            finish(session, job, queries=queries, candidate=candidate)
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
