"""Exercise SearXNG discovery without contacting an external engine."""

import asyncio

import httpx
import pytest

from backend.scraping.search import SearchResult, search


def test_discovery_filters_and_limits_after_deduplication(monkeypatch):
    monkeypatch.setenv("SEARXNG_URL", "http://engine:8080/base/")

    async def respond(self, request):
        assert request.url.path == "/base/search"
        assert request.url.params["language"] == "pt-BR"
        assert request.url.params["format"] == "json"
        assert request.url.params["q"].startswith(
            "parafuso 1/2 & porca -site:mercadolivre.com.br"
        )
        return httpx.Response(
            200,
            json={
                "results": [
                    None,
                    {"url": "https://lista.mercadolivre.com.br/produto"},
                    {"url": "https://mercadolivre.com.br/"},
                    {"url": "https://meli.la/abc"},
                    {"url": "file:///tmp"},
                    {"url": "http://127.0.0.1/"},
                    {
                        "url": "https://example.org/a#spec",
                        "title": "A",
                        "content": "Fi\x00cha",
                    },
                    {"url": "https://example.org/a"},
                    {"url": "https://example.org/b"},
                    {"url": "https://example.org/c"},
                ]
            },
        )

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", respond)
    assert asyncio.run(search("parafuso 1/2 & porca", 2)) == [
        SearchResult("https://example.org/a", "A", "Ficha"),
        SearchResult("https://example.org/b", "", ""),
    ]


@pytest.mark.parametrize(
    "status, error", [(503, httpx.HTTPStatusError), (200, ValueError)]
)
def test_service_failure_is_not_an_empty_search(monkeypatch, status, error):
    async def respond(self, request):
        return httpx.Response(status, json={"error": "unavailable"})

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", respond)
    with pytest.raises(error):
        asyncio.run(search("porca"))
