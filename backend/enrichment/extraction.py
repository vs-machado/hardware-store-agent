"""Extract labeled specifications from a single unverified source."""

import json
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from backend.enrichment.content import VARIANT_ROW, product_lines
from backend.scraping.crawl import CrawlResult
from backend.scraping.jsonld import StructuredProduct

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
    """Keep a Markdown line or normalized JSON excerpt with each provisional fact."""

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
    # A scoped variant preserves the original GTIN line as the only evidence.
    row = VARIANT_ROW.fullmatch(page.markdown.strip())
    if row and identity == "confirmed" and len(page.markdown) <= 300:
        measure = row[2].casefold()
        key = {"v": "voltage", "w": "power", "l": "volume"}[measure[-1]]
        fact = _parse(key, measure, page.markdown)
        if fact:
            attributes[key] = fact
    for line, visible in product_lines(page.markdown):
        if not 0 < len(line) <= 300:
            continue
        text = (
            re.sub(r"\[([^\[\]]+)\]", r"\1", visible)
            .strip()
            .strip("|")
            .lstrip(" -*•")
            .replace("**", "")
        )
        cells = text.split("|") if "|" in text else text.split(":", 1)
        if len(cells) != 2:
            continue
        key = _LABELS.get(cells[0].strip().rstrip(":").casefold())
        raw = cells[1].strip().removesuffix(";").rstrip()
        if key == "brand":
            raw = re.split(r"\s+referência:", raw, flags=re.IGNORECASE)[0]
        if key in _UNITS:
            raw = raw.removesuffix(".").rstrip()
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


def extract_structured(page: CrawlResult, product: StructuredProduct) -> Candidate:
    """Keep only the selected product's normalized JSON fields as provisional evidence."""
    facts = {}
    lines = []
    for key in ("name", "gtin", "brand", "model", "color", "material"):
        value = getattr(product, key)
        if not value:
            continue
        line = json.dumps({key: value}, ensure_ascii=False)
        lines.append(line)
        if key not in ("name", "gtin") and len(line) <= 300:
            facts[key] = Evidence(value=value, excerpt=line)
    return Candidate(
        url=page.url,
        title=product.name,
        markdown="\n".join(lines),
        identity="confirmed",
        attributes=facts,
        conflicts=[],
    )
