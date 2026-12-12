"""Extract static HTML offline, keeping all network access in the checked fetcher."""

import asyncio
from dataclasses import dataclass

from backend.scraping.jsonld import StructuredProduct, read_products
from backend.scraping.sources import fetch_html


@dataclass(frozen=True)
class CrawlResult:
    """Unverified text and the final URL after redirects."""

    url: str
    title: str
    markdown: str
    products: tuple[StructuredProduct, ...] = ()


async def _extract(url: str, html: str) -> CrawlResult:
    # These dependencies are installed only in the worker image.
    from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator  # noqa: PLC0415
    from playwright.async_api import async_playwright  # noqa: PLC0415

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        try:
            page = await browser.new_page(
                java_script_enabled=False, offline=True, service_workers="block"
            )
            await page.route("**/*", lambda route: route.abort())
            await page.set_content(
                "<meta http-equiv='Content-Security-Policy' content=\"default-src 'none'\">"
                + html,
                timeout=8000,
            )
            title = await page.title()
            if title.strip().casefold() in {
                "client challenge",
                "just a moment...",
                "access denied",
                "attention required! | cloudflare",
            }:
                raise ValueError("Source returned an access challenge")
            scripts = await page.evaluate("""() => Array.from(
                document.querySelectorAll('script[type="application/ld+json" i]')
            ).slice(0,32).map(node => node.textContent)""")
            products = read_products(scripts)
            content = await page.evaluate("""() => {
                document.querySelectorAll('script,style,nav,footer,iframe,form,svg,noscript,[hidden]').forEach(node => node.remove());
                return (document.querySelector('main,article') || document.body).innerHTML;
            }""")
        finally:
            await browser.close()
    generated = await asyncio.to_thread(
        DefaultMarkdownGenerator().generate_markdown,
        content,
        base_url=url,
        citations=False,
    )
    markdown = generated.raw_markdown.strip()
    if not markdown and not products:
        raise ValueError("No page content")
    return CrawlResult(url, title.strip()[:300], markdown[:50000], products)


async def crawl(url: str) -> CrawlResult:
    """Fetch a public HTML source and convert its primary content to Markdown."""
    final_url, html = await asyncio.wait_for(fetch_html(url), timeout=20)
    return await asyncio.wait_for(_extract(final_url, html), timeout=30)
