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
