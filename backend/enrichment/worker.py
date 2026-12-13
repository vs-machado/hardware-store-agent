"""Discover sources for pending inventory without holding database locks."""

import asyncio
import logging
import signal
from collections.abc import AsyncIterator
from dataclasses import replace
from threading import Event
from urllib.parse import urlsplit

import httpx

from backend.db import SessionFactory
from backend.enrichment.extraction import Candidate, extract, extract_structured
from backend.enrichment.identity import assess_identity
from backend.enrichment.jobs import Claim, claim, finish
from backend.gtin import canonical_gtin
from backend.scraping.crawl import crawl
from backend.scraping.search import SearchResult, search
from backend.services.catalogs import process_catalog


def prepare_queries(job: Claim) -> list[str]:
    """Prefer a checksum-valid GTIN and keep the normalized description as fallback."""
    description = " ".join(job.original_description.split())
    if not description:
        raise ValueError("Missing product description")
    gtin = (job.gtin or "").strip()
    if canonical_gtin(gtin) and gtin != description:
        return [gtin, description]
    return [description]


class NoReadableSource(Exception):
    """No readable candidate survived identity checks."""


async def _source_urls(
    queries: list[str], results: dict[str, SearchResult]
) -> AsyncIterator[str]:
    # Reserve one of the three fetches for the description if GTIN lookup fails.
    seen = set()
    for index, query in enumerate(queries):
        hits = await search(query)
        for hit in hits:
            if len(results) >= 5:
                break
            results.setdefault(hit.url, hit)
        for hit in hits:
            if hit.url in seen or urlsplit(hit.url).path.lower().endswith(".pdf"):
                continue
            seen.add(hit.url)
            yield hit.url
            if len(seen) == 3:
                return
            if len(seen) == 2 and index + 1 < len(queries):
                break


async def discover(
    job: Claim, queries: list[str], results: dict[str, SearchResult] | None = None
) -> Candidate:
    """Prefer a matching source and keep inconclusive evidence for review only."""
    fallback = None
    async for url in _source_urls(queries, results if results is not None else {}):
        try:
            page = await crawl(url)
        except (
            httpx.HTTPError,
            httpx.InvalidURL,
            ValueError,
            OSError,
            asyncio.TimeoutError,
        ):
            continue
        decision = assess_identity(job.original_description, job.gtin, page)
        if decision.product is not None:
            return extract_structured(page, decision.product)
        identity = decision.verdict
        if decision.evidence is not None:
            page = replace(page, markdown=decision.evidence)
        if identity == "confirmed":
            return extract(page, identity=identity)
        if identity == "uncertain" and fallback is None:
            fallback = page
    if fallback is not None:
        return extract(fallback, identity="uncertain")
    raise NoReadableSource


async def _within_lease(
    job: Claim, queries: list[str], results: dict[str, SearchResult]
) -> Candidate:
    # Leave time to close Chromium and record failures before the 60s lease ends.
    return await asyncio.wait_for(discover(job, queries, results), timeout=50)


def run_once() -> bool:
    """Process one lease and return false when no job is due."""
    with SessionFactory.begin() as session:
        job = claim(session)
    if job is None:
        return False
    results: dict[str, SearchResult] = {}
    try:
        queries = prepare_queries(job)
        candidate = asyncio.run(_within_lease(job, queries, results))
    except Exception as exc:
        code = type(exc).__name__
        logging.warning("Job %d attempt %d: %s", job.id, job.attempts, code)
        with SessionFactory.begin() as session:
            finish(session, job, search_results=list(results.values()), error=code)
    else:
        with SessionFactory.begin() as session:
            finish(
                session,
                job,
                search_results=list(results.values()),
                queries=queries,
                candidate=candidate,
            )
    return True


def main() -> None:
    """Poll until shutdown, allowing the current attempt to finish."""
    stop = Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: stop.set())
    while not stop.is_set():
        processed_catalog = process_catalog()
        if not stop.is_set() and not run_once() and not processed_catalog:
            stop.wait(3)


if __name__ == "__main__":
    main()
