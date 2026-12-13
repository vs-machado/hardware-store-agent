"""Verify the public-source boundary and discovery-to-Markdown handoff."""

import asyncio
import os
import socket
from unittest.mock import AsyncMock

import httpx
import pytest

from backend.scraping.crawl import CrawlResult, crawl
from backend.scraping.search import search
from backend.scraping.sources import fetch_html


@pytest.mark.parametrize(
    "url",
    [
        "file:///etc/passwd",
        "http://localhost/",
        "https://[::1]/",
        "http://169.254.169.254/",
        "https://user:pass@example.org/",
        "https://example.org:9000/",
    ],
)
def test_reject_invalid_source(url):
    with pytest.raises(ValueError):
        asyncio.run(crawl(url))


def test_excluded_redirect_stops_before_dns(monkeypatch):
    resolve = AsyncMock(return_value="93.184.216.34")
    monkeypatch.setattr("backend.scraping.sources._resolve", resolve)

    async def redirect(self, request):
        return httpx.Response(
            302, headers={"Location": "https://WWW.MercadoLivre.com.br./p"}
        )

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", redirect)
    with pytest.raises(ValueError, match="Excluded source"):
        asyncio.run(fetch_html("https://example.org/"))
    resolve.assert_awaited_once_with("example.org")


def test_redirect_checks_every_dns_answer(monkeypatch):
    def resolve(host, *args, **kwargs):
        ips = ["93.184.216.34"]
        if host == "redirect.example.org":
            ips.append("10.0.0.1")
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 0)) for ip in ips]

    async def redirect(self, request):
        assert request.url.host == "93.184.216.34"
        assert (
            request.headers["host"]
            == request.extensions["sni_hostname"]
            == "example.org"
        )
        return httpx.Response(
            302, headers={"location": "https://redirect.example.org/"}
        )

    monkeypatch.setattr(socket, "getaddrinfo", resolve)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", redirect)
    with pytest.raises(ValueError, match="Non-public"):
        asyncio.run(fetch_html("https://example.org/"))


@pytest.mark.parametrize(
    "mime,body",
    [("application/pdf", b"PDF"), ("text/html", b"x" * 2000001)],
    ids=["binary", "oversized"],
)
def test_invalid_content(monkeypatch, mime, body):
    async def respond(self, request):
        return httpx.Response(200, headers={"Content-Type": mime}, content=body)

    monkeypatch.setattr(
        "backend.scraping.sources._resolve", AsyncMock(return_value="93.184.216.34")
    )
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", respond)
    with pytest.raises(ValueError):
        asyncio.run(fetch_html("https://example.org/"))


def test_search_to_markdown(monkeypatch):
    async def respond(self, request):
        if request.url.path == "/search":
            return httpx.Response(
                200, json={"results": [{"url": "https://example.org/item"}]}
            )
        assert request.headers["user-agent"].startswith("HardwareStoreAgent/")
        assert request.headers["accept"] == "text/html,application/xhtml+xml"
        assert request.headers["accept-language"] == "pt-BR,pt;q=0.9"
        assert request.headers["accept-encoding"] == "identity"
        if request.url.path == "/item":
            return httpx.Response(301, headers={"Location": "/final"})
        assert request.url.path == "/final"
        return httpx.Response(200, headers={"Content-Type": "text/html"}, text=html)

    html = "<title>Porca</title><main><nav>Menu</nav><h1>Porca M6</h1><script>alert(1)</script></main>"
    expected = CrawlResult("https://example.org/final", "Porca", "# Porca M6")
    monkeypatch.setenv("SEARXNG_URL", "http://engine:8080")
    monkeypatch.setattr(
        "backend.scraping.sources._resolve", AsyncMock(return_value="93.184.216.34")
    )
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", respond)
    simulated = AsyncMock(return_value=expected)
    if not os.getenv("TEST_CHROMIUM"):
        monkeypatch.setattr("backend.scraping.crawl._extract", simulated)
    (hit,) = asyncio.run(search("Porca M6"))
    assert asyncio.run(crawl(hit.url)) == expected
    if not os.getenv("TEST_CHROMIUM"):
        simulated.assert_awaited_once_with(expected.url, html)
