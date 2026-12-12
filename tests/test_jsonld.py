"""Check JSON-LD discovery and evidence isolation on synthetic product pages."""

import asyncio
import json
import os
from unittest.mock import AsyncMock

import pytest

from backend.enrichment import worker
from backend.enrichment.identity import verify_identity
from backend.enrichment.jobs import Claim
from backend.scraping.crawl import CrawlResult, _extract
from backend.scraping.jsonld import StructuredProduct, read_products
from backend.scraping.search import SearchResult

_PRODUCT = {
    "@type": "Product",
    "gtin13": "4006381333931",
    "name": "Bomba AX12 220 V",
    "brand": {"@type": "Brand", "name": "Exemplo"},
    "model": "AX12",
    "offers": {"price": 10},
}
_OTHER = {
    "@type": "Product",
    "gtin13": "7894900011517",
    "name": "Bomba AX12 127 V",
    "material": "Ferro",
}
_URL = "https://example.org/p"
_JOB = Claim(1, 1, "Bomba AX12 220V", "04006381333931")


def _page(*nodes, body=""):
    return CrawlResult(_URL, "Bomba AX12", body, read_products([json.dumps(nodes)]))


def test_graph_and_variants_are_local_and_deduplicated():
    graph = {
        "@context": "https://example.org/context",
        "@graph": [
            {
                "@type": "ProductGroup",
                "color": "Azul",
                "hasVariant": [_PRODUCT, _OTHER],
            },
            {"@type": "ItemList", "itemListElement": [_OTHER]},
            _PRODUCT,
        ],
    }
    products = read_products(["bad json", json.dumps(graph)])
    assert len(products) == 2
    assert (
        StructuredProduct("Bomba AX12 220 V", "4006381333931", "Exemplo", "AX12")
        in products
    )
    assert not read_products(
        [json.dumps({"@type": "ItemList", "itemListElement": [_PRODUCT]})]
    )


@pytest.mark.parametrize(
    "change",
    [
        {"gtin": "7894900011517"},
        {"gtin13": "4006381333930"},
        {"gtin13": "04006381333931"},
        {"gtin13": None, "sku": "4006381333931"},
        {"name": "Bomba\nTensão: 220V"},
        {"@type": "Offer"},
    ],
)
def test_bad_identifiers_and_non_product_nodes_do_not_supply_evidence(change):
    assert not read_products([json.dumps(_PRODUCT | change)])


def test_conflicting_nodes_or_visible_ean_cannot_confirm():
    for page in [
        _page(_PRODUCT, _PRODUCT | {"color": "Vermelho"}),
        _page(_PRODUCT, body="EAN: 7894900011517"),
        _page(_PRODUCT | {"name": "Bomba AX12 127 V"}),
        _page(_PRODUCT | {"name": "Bomba AX15 220 V", "model": "AX15"}),
        _page(_PRODUCT | {"name": "Motor AX12 220 V"}),
        _page(_PRODUCT, body="Tensão: 127 V"),
        _page(_PRODUCT, body="| **Tensão** | 127 V |"),
        _page(_PRODUCT, body="EAN: 4006381333931 - 127V"),
    ]:
        assert (
            verify_identity(_JOB.original_description, _JOB.gtin, page) == "uncertain"
        )
    assert (
        verify_identity(_JOB.original_description, _JOB.gtin, _page(_OTHER))
        == "mismatch"
    )


def test_worker_keeps_only_matched_node_fields(monkeypatch):
    page = _page(_PRODUCT, _OTHER, body="Cor: Vermelho")
    monkeypatch.setattr(
        worker, "search", AsyncMock(return_value=[SearchResult(_URL, "", "")])
    )
    monkeypatch.setattr(worker, "crawl", AsyncMock(return_value=page))
    candidate = asyncio.run(worker.discover(_JOB, worker.prepare_queries(_JOB)))
    assert candidate.identity == "confirmed"
    assert set(candidate.attributes) == {"brand", "model"}
    assert candidate.attributes["brand"].value == "Exemplo"
    assert all(
        field.excerpt in candidate.markdown for field in candidate.attributes.values()
    )
    assert "127" not in candidate.markdown and "price" not in candidate.markdown


@pytest.mark.skipif(not os.getenv("TEST_CHROMIUM"), reason="Requires worker Chromium")
def test_chromium_preserves_product_before_removing_scripts():
    html = f'<title>Bomba AX12</title><script type="application/ld+json">{json.dumps(_PRODUCT)}</script><script>throw Error()</script>'
    page = asyncio.run(_extract(_URL, html))
    assert page.products == read_products([json.dumps(_PRODUCT)])
    assert "throw" not in page.markdown
