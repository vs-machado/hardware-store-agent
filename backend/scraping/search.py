"""Query a trusted SearXNG instance for Brazilian Portuguese sources."""

import asyncio
import os
from dataclasses import dataclass

import httpx

from backend.scraping.sources import EXCLUDED_DOMAINS, source_url


@dataclass(frozen=True)
class SearchResult:
    """An unverified discovery candidate."""

    url: str
    title: str
    snippet: str


def _text(value: object, size: int) -> str:
    return value.replace("\x00", "").strip()[:size] if isinstance(value, str) else ""


async def search(query: str, limit: int = 5) -> list[SearchResult]:
    """Return unique candidates in rank order; propagate service failures for retry."""
    query = query.strip()
    if not query or limit <= 0:
        return []
    base = os.getenv("SEARXNG_URL", "http://searxng:8080").rstrip("/")
    params = {
        "q": " ".join([query, *(f"-site:{domain}" for domain in EXCLUDED_DOMAINS)]),
        "format": "json",
        "language": "pt-BR",
        "categories": "general",
    }
    async with httpx.AsyncClient(trust_env=False, timeout=8) as client:
        response = await asyncio.wait_for(
            client.get(f"{base}/search", params=params), timeout=12
        )
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        raise ValueError("Invalid SearXNG response")
    results = []
    seen = set()
    for item in data["results"]:
        if not isinstance(item, dict) or not isinstance(item.get("url"), str):
            continue
        try:
            url = str(source_url(item["url"]))
        except (ValueError, httpx.InvalidURL):
            continue
        if url not in seen:
            seen.add(url)
            results.append(
                SearchResult(
                    url, _text(item.get("title"), 300), _text(item.get("content"), 1000)
                )
            )
            if len(results) >= limit:
                break
    return results
