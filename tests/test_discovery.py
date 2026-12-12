"""Exercise source selection with the identity verifier and simulated network."""

import asyncio
from unittest.mock import AsyncMock

import pytest

from backend.enrichment import worker
from backend.enrichment.jobs import Claim
from backend.scraping.crawl import CrawlResult
from backend.scraping.search import SearchResult

_JOB = Claim(1, 1, "Furadeira 220 V", "4006381333931")


def _hit(number):
    return SearchResult(f"https://example.org/{number}", "", "")


def test_prefer_exact_variant_over_earlier_pages(monkeypatch):
    search = AsyncMock(side_effect=[[_hit(1), _hit(2), _hit(3)], [_hit(2), _hit(4)]])
    crawl = AsyncMock(
        side_effect=[
            CrawlResult(_hit(1).url, "Furadeira 127 V", "Tensão: 127 V"),
            CrawlResult(_hit(2).url, "Furadeira", "Cor: Azul"),
            CrawlResult(_hit(4).url, "Furadeira 220 V", "Tensão: 220 V"),
        ]
    )
    monkeypatch.setattr(worker, "search", search)
    monkeypatch.setattr(worker, "crawl", crawl)
    candidate = asyncio.run(worker.discover(_JOB, worker.prepare_queries(_JOB)))
    assert candidate.identity == "confirmed"
    assert candidate.url == _hit(4).url
    assert set(candidate.attributes) == {"voltage"}
    assert candidate.attributes["voltage"].value == 220
    assert [call.args[0] for call in crawl.await_args_list] == [
        _hit(i).url for i in (1, 2, 4)
    ]


def test_only_wrong_voltage_cannot_become_ready(monkeypatch):
    monkeypatch.setattr(worker, "search", AsyncMock(return_value=[_hit(1)]))
    wrong = CrawlResult(_hit(1).url, "Furadeira 127 V", "Tensão: 127 V")
    monkeypatch.setattr(worker, "crawl", AsyncMock(return_value=wrong))
    with pytest.raises(worker.NoReadableSource):
        asyncio.run(worker.discover(_JOB, worker.prepare_queries(_JOB)))


def _discover_page(monkeypatch, body, title="Furadeira 220 V"):
    page = CrawlResult(_hit(1).url, title, body)
    monkeypatch.setattr(worker, "search", AsyncMock(return_value=[_hit(1)]))
    monkeypatch.setattr(worker, "crawl", AsyncMock(return_value=page))
    return asyncio.run(worker.discover(_JOB, worker.prepare_queries(_JOB)))


def test_selected_variant_cannot_inherit_global_or_neighbor_attributes(monkeypatch):
    row = "EAN: 04006381333931 - 220 V"
    candidate = _discover_page(
        monkeypatch,
        f"# Furadeira 220 V\nTensão: 127 V\nMarca: Outra\nEAN: 7894900011517 - 127V\n{row}\nPotência: 500 W",
    )
    assert candidate.identity == "confirmed"
    assert candidate.markdown == row
    assert set(candidate.attributes) == {"voltage"}
    assert candidate.attributes["voltage"].model_dump() == dict(
        value=220, unit="v", excerpt=row
    )


def test_repeated_barcode_table_excludes_surrounding_offers(monkeypatch):
    table = "| EAN | 4006381333931 |\n| Marca | Exemplo |"
    candidate = _discover_page(
        monkeypatch,
        f"## Frete\n{table}\nCor: Azul\n## Entrega\n{table}\n## Veja mais produtos relacionados\n| Marca | Outra |",
    )
    assert candidate.identity == "confirmed"
    assert candidate.markdown == table
    assert set(candidate.attributes) == {"brand"}
    assert candidate.attributes["brand"].value == "Exemplo"


@pytest.mark.parametrize(
    "body",
    [
        "EAN: 4006381333931\nEAN: 7894900011517",
        "EAN: 4006381333931 - 220V\nEAN: 7894900011517 - 127V\nEAN: 4006381333931 - 127V",
        "EAN: 4006381333931 - 220V\nOutro produto\nEAN: 7894900011517 - 127V",
        "EAN: 4006381333931 - 220V\nEAN: 7894900011517 - 500W",
        "EAN: 4006381333931 - 220V ou 127V\nEAN: 7894900011517 - 127V",
        "Resultados de busca\nEAN: 4006381333931 - 220V\nEAN: 7894900011517 - 127V",
    ],
)
def test_ambiguous_variants_supply_no_attributes(monkeypatch, body):
    candidate = _discover_page(monkeypatch, "Marca: Outra\n" + body)
    assert candidate.identity == "uncertain"
    assert not candidate.attributes


def test_wrong_gtin_row_is_rejected_despite_matching_title(monkeypatch):
    with pytest.raises(worker.NoReadableSource):
        _discover_page(
            monkeypatch, "EAN: 4006381333931 - 127V\nEAN: 7894900011517 - 220V"
        )


@pytest.mark.parametrize(
    ("title", "extra"),
    [
        ("Furadeira 127 V", ""),
        ("Serra 220 V", ""),
        ("Furadeira 220 V", "\n\n| EAN | 4006381333931 |\n| Marca | Outra |"),
        ("Furadeira 220 V", "\nTensão: 127 V"),
    ],
)
def test_table_never_overrides_contradictory_evidence(monkeypatch, title, extra):
    candidate = _discover_page(
        monkeypatch, "| EAN | 4006381333931 |\n| Marca | Exemplo |" + extra, title
    )
    assert candidate.identity == "uncertain"
    assert not candidate.attributes


@pytest.mark.parametrize(
    ("value", "other", "key", "expected"),
    [
        ("1,5 kW", "500 W", "power", 1500),
        ("1 L", "500 ml", "volume", 1000),
    ],
)
def test_variant_measurement_normalization(monkeypatch, value, other, key, expected):
    job = Claim(1, 1, f"Produto {value}", _JOB.gtin)
    page = CrawlResult(
        _hit(1).url,
        job.original_description,
        f"GTIN: 4006381333931 — {value}\nGTIN: 7894900011517 — {other}",
    )
    monkeypatch.setattr(worker, "search", AsyncMock(return_value=[_hit(1)]))
    monkeypatch.setattr(worker, "crawl", AsyncMock(return_value=page))
    candidate = asyncio.run(worker.discover(job, worker.prepare_queries(job)))
    assert candidate.identity == "confirmed"
    assert candidate.attributes[key].value == expected
