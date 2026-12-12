"""Verify that untrusted pages supply only explicit candidate facts."""

import pytest

from backend.enrichment.extraction import extract
from backend.scraping.crawl import CrawlResult


def _page(markdown):
    return CrawlResult("https://example.org/item", "Ficha", markdown)


def test_converts_measurements_and_preserves_verbatim_evidence():
    line = "| Diâmetro | 0,6 cm |"
    page = _page(f"{line}\n**Diâmetro:** 6 mm\n- **Potência:** 1,5 kW\nCor: Azul")
    candidate = extract(page, identity="confirmed")
    assert not candidate.conflicts
    assert candidate.attributes["diameter"].model_dump() == {
        "value": 6,
        "unit": "mm",
        "excerpt": line,
    }
    assert candidate.attributes["power"].value == 1500
    assert candidate.attributes["color"].value == "Azul"


@pytest.mark.parametrize("value", ["127/220 V", "220", "127 V", "220 V ou 110 V"])
def test_mixed_variants_never_resolve_by_order(value):
    page = _page(f"Tensão: 220 V\nVoltagem: {value}\nTensão: 220 V")
    candidate = extract(page, identity="uncertain")
    assert candidate.conflicts == ["voltage"]
    assert not candidate.attributes


def test_no_specs_inferred_from_advertising_or_prices():
    page = _page("Veja também modelos 220 V\nPreço: R$ 29,90\nEstoque: 2")
    assert extract(page, identity="uncertain").attributes == {}


def test_linked_labels_and_punctuated_units_keep_original_evidence():
    brand = "Marca: [**TRAMONTINA**](https://example.org/brand) Referência: **27463**"
    page = _page(
        f"# Furadeira\n{brand}\nTensão: 220 V.\nPotência: 500 W;\n## Produtos relacionados\nTensão: 127 V\nCor: Azul"
    )
    candidate = extract(page, identity="uncertain")
    assert {k: v.value for k, v in candidate.attributes.items()} == {
        "brand": "TRAMONTINA",
        "voltage": 220,
        "power": 500,
    }
    assert candidate.attributes["brand"].excerpt == brand
    assert not candidate.conflicts


def test_linked_brand_and_inline_related_text():
    page = _page(
        "[Marca: Lorenzetti](https://example.org)\nTensão: 220 V\nProdutos relacionados: outra ducha\nTensão: 127 V."
    )
    candidate = extract(page, identity="uncertain")
    assert candidate.attributes["brand"].value == "Lorenzetti"
    assert candidate.conflicts == ["voltage"]
