"""Validate candidate URLs and pin outbound requests to public addresses."""

import asyncio
import socket
from ipaddress import ip_address

import httpx

EXCLUDED_DOMAINS = (
    "mercadolivre.com.br",
    "mercadolivre.com",
    "mercadolibre.com",
    "meli.la",
)


def _check_ip(value: str) -> None:
    address = ip_address(value)
    if not address.is_global or address.is_multicast or address.is_reserved:
        raise ValueError("Non-public source address")
    if address.version == 6 and (
        address.ipv4_mapped or address.sixtofour or address.teredo
    ):
        raise ValueError("Unsupported transition address")


def source_url(value: str) -> httpx.URL:
    """Reject unsupported sources before DNS; resolve names only at fetch time."""
    url = httpx.URL(value)
    host = url.raw_host.decode().rstrip(".").lower()
    if (
        url.scheme not in {"http", "https"}
        or url.userinfo
        or url.port is not None
        or not host
        or "%" in host
        or "\\" in value
        or host.endswith((".localhost", ".local", ".internal"))
    ):
        raise ValueError("Invalid source URL")
    if any(
        host == domain or host.endswith("." + domain) for domain in EXCLUDED_DOMAINS
    ):
        raise ValueError("Excluded source domain")
    if ":" in host or host.replace(".", "").isdigit():
        _check_ip(host)
    elif "." not in host:
        raise ValueError("Expected a public hostname")
    return url.copy_with(fragment=None)


async def _resolve(host: str) -> str:
    records = await asyncio.get_running_loop().getaddrinfo(
        host, None, type=socket.SOCK_STREAM
    )
    if not records:
        raise ValueError("No source addresses")
    for record in records:
        _check_ip(record[4][0])
    return records[0][4][0]


async def fetch_html(value: str) -> tuple[str, str]:
    """Recheck every redirect and preserve TLS hostname verification on pinned IPs."""
    url = source_url(value)
    for _ in range(4):
        host = url.raw_host.decode()
        address = await _resolve(host)
        # A fresh client avoids sharing a pinned connection across different hosts.
        async with httpx.AsyncClient(trust_env=False, timeout=8) as client:
            async with client.stream(
                "GET",
                url.copy_with(host=address),
                headers={
                    "Host": url.netloc.decode(),
                    "User-Agent": "HardwareStoreAgent/0.1 (product catalog crawler)",
                    "Accept": "text/html,application/xhtml+xml",
                    "Accept-Language": "pt-BR,pt;q=0.9",
                    "Accept-Encoding": "identity",
                },
                extensions={"sni_hostname": host},
            ) as response:
                if response.has_redirect_location:
                    url = source_url(str(url.join(response.headers["location"])))
                    continue
                response.raise_for_status()
                mime = (
                    response.headers.get("content-type", "")
                    .split(";")[0]
                    .strip()
                    .lower()
                )
                if mime not in {"text/html", "application/xhtml+xml"}:
                    raise ValueError("Expected HTML")
                if (
                    response.headers.get("content-encoding", "identity").lower()
                    != "identity"
                ):
                    raise ValueError("Unexpected content encoding")
                body = bytearray()
                async for chunk in response.aiter_bytes():
                    if len(body) + len(chunk) > 2_000_000:
                        raise ValueError("Page too large")
                    body.extend(chunk)
                return str(url), body.decode(
                    response.encoding or "utf-8", errors="replace"
                )
    raise ValueError("Too many redirects")
