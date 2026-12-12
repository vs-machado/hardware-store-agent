"""Extract labeled specifications from a single unverified source."""

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from backend.scraping.crawl import CrawlResult

_LABELS = {
    "marca": "brand",
    "modelo": "model",
    "material": "material",
    "acabamento": "finish",
    "aplicação": "application",
    "aplicações": "application",
    "restrições": "restrictions",
    "cor": "color",
    "tensão": "voltage",
    "voltagem": "voltage",
    "potência": "power",
    "largura": "width",
    "altura": "height",
    "comprimento": "length",
    "diâmetro": "diameter",
    "espessura": "thickness",
    "volume": "volume",
    "seção nominal": "section",
}
_UNITS = {
    "voltage": {"v": 1},
    "power": {"w": 1, "kw": 1000},
    "volume": {"ml": 1, "l": 1000},
    "section": {"mm²": 1, "mm2": 1},
}
for _dimension in ("width", "height", "length", "diameter", "thickness"):
    _UNITS[_dimension] = {"mm": 1, "cm": 10, "m": 1000}
_MEASURE = re.compile(r"([0-9]{1,8}(?:,[0-9]{1,5}|\.[0-9]{1,2})?)\s*([a-z²2]+)")


class Evidence(BaseModel):
    """Keep the original Markdown line alongside a normalized value and unit."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    value: str | float
    unit: str | None = None
    excerpt: str = Field(min_length=1, max_length=300)


class Candidate(BaseModel):
    """Store provisional attributes on the job, never as verified product data."""

    url: str
    title: str
    markdown: str
    identity: Literal["confirmed", "uncertain"]
    attributes: dict[str, Evidence]
    conflicts: list[str]


def _parse(key: str, raw: str, line: str) -> Evidence | None:
    units = _UNITS.get(key)
    if not units:
        return Evidence(value=raw, excerpt=line)
    match = _MEASURE.fullmatch(raw.casefold())
    if not match or match[2] not in units:
        return None
    number = float(match[1].replace(",", "."))
    if number <= 0:
        return None
    return Evidence(
        value=round(number * units[match[2]], 5), unit=next(iter(units)), excerpt=line
    )


def extract(
    page: CrawlResult, *, identity: Literal["confirmed", "uncertain"]
) -> Candidate:
    """Read explicit key/value lines and two-cell tables; abstain on ambiguity."""
    attributes: dict[str, Evidence] = {}
    conflicts: set[str] = set()
    for line in page.markdown.splitlines():
        if not 0 < len(line) <= 300:
            continue
        text = line.strip().strip("|").lstrip(" -*•").replace("**", "")
        cells = text.split("|") if "|" in text else text.split(":", 1)
        if len(cells) != 2:
            continue
        key = _LABELS.get(cells[0].strip().rstrip(":").casefold())
        raw = cells[1].strip()
        if not key or key in conflicts or not raw:
            continue
        fact = _parse(key, raw, line)
        if fact is None or (key in attributes and attributes[key].value != fact.value):
            conflicts.add(key)
            attributes.pop(key, None)
        else:
            attributes.setdefault(key, fact)
    return Candidate(
        url=page.url,
        title=page.title,
        markdown=page.markdown,
        identity=identity,
        attributes=attributes,
        conflicts=sorted(conflicts),
    )
