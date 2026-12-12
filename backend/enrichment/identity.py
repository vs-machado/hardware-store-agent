"""Check product identity before accepting attributes from an untrusted page."""

import re
import unicodedata
from decimal import Decimal
from typing import Literal

from backend.scraping.crawl import CrawlResult

_NUMBER = r"\d{1,12}(?:\.\d{1,8})?"
_SPEC = re.compile(
    rf"\b({_NUMBER}(?: *[/x] *{_NUMBER})*) *"
    r"(volts?|v|mm|cm|ml|kg|pol(?:egadas?)?|m|l|g|kw|w)\b"
)
_UNITS = {
    "volt": ("v", 1),
    "volts": ("v", 1),
    "cm": ("mm", 10),
    "m": ("mm", 1000),
    "l": ("ml", 1000),
    "kg": ("g", 1000),
    "kw": ("w", 1000),
    "polegadas": ("pol", 1),
    "polegada": ("pol", 1),
}
_MODEL = re.compile(r"\b(?:[a-z]{1,12}-?|[a-z]{1,3} +)\d+[a-z0-9]*(?:-\w+)*\b")
_GTIN = re.compile(r"\b(?:gtin|ean|upc)(?:-?1[234])?\b[^\w\n]*(\d{8,14})\b")
_MULTIPLE = re.compile(
    r"\b(?:produtos relacionados|outros produtos|resultados de busca|"
    r"veja tambem|voce tambem pode gostar|compre tambem|escolha a (?:voltagem|medida))\b"
)
_LISTING = re.compile(r"^ *(?:[-*+] |\d+[.)] |\||\[)", re.MULTILINE)
_SECTION_TITLES = {
    "aplicacoes",
    "caracteristicas",
    "caracteristicas tecnicas",
    "dados tecnicos",
    "descricao",
    "descricao do produto",
    "dimensoes",
    "especificacoes",
    "especificacoes tecnicas",
    "ficha tecnica",
    "informacoes tecnicas",
}


def _normalize(value: str) -> str:
    value = unicodedata.normalize("NFD", value.casefold())
    value = "".join(c for c in value if not unicodedata.combining(c))
    value = re.sub(r"(?<=\d),(?=\d)", ".", value.replace("×", "x"))
    value = re.sub(r'(?<=\d) *["″”]', " pol ", value)
    return re.sub(r"[^\S\n]+", " ", value)


def _gtin(value: str) -> str | None:
    if len(value) not in (8, 12, 13, 14) or not value.isascii() or not value.isdigit():
        return None
    total = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(reversed(value)))
    return value.zfill(14) if total and total % 10 == 0 else None


def _features(value: str) -> tuple[set[str], dict[str, set[str]]]:
    variants: dict[str, set[str]] = {}

    def collect_spec(match: re.Match[str]) -> str:
        amount, unit = match.groups()
        unit, factor = _UNITS.get(unit, (unit, 1))
        numbers = re.split(r"[/x]", amount)
        values = [str((Decimal(n) * factor).normalize()) for n in numbers]
        if unit == "pol" and "/" in amount:
            values = ["/".join(values)]
        variants.setdefault(unit, set()).update(values)
        return " "

    def collect_model(match: re.Match[str]) -> str:
        code = re.sub(r"[ -]", "", match.group())
        variants.setdefault("model", set()).add(code)
        return " "

    value = _SPEC.sub(collect_spec, _GTIN.sub(" ", value))
    value = _MODEL.sub(collect_model, value)
    if re.search(r"\bbivolt\b", value):
        variants.setdefault("v", set()).add("bivolt")
    words = set(re.findall(r"[a-z0-9]+", value)) - {"de", "do", "da", "com", "para"}
    return words, variants


def verify_identity(
    description: str, gtin: str | None, page: CrawlResult
) -> Literal["confirmed", "mismatch", "uncertain"]:
    """Require a single coherent identity; never assemble a match across listings."""
    expected = _gtin((gtin or "").strip())
    title = _normalize(page.title)
    body = _normalize(page.markdown)
    text = f"{title}\n{body}"
    codes = {code for raw in _GTIN.findall(text) if (code := _gtin(raw))}
    # Only ignore standalone section labels; a suffix may name another variant.
    headings = [
        heading
        for heading in re.findall(r"^ *#{1,3} +(.+)$", body, re.MULTILINE)
        if heading.strip(" :*#") not in _SECTION_TITLES
    ]
    if len(codes) > 1 or _MULTIPLE.search(text) or len(headings) > 1:
        return "uncertain"

    # Two rows with their own product names can share the exact same specs.
    # Attribute rows such as 'Tensão: 220 V' are not separate listings.
    listings = 0
    for line in body.splitlines():
        if _LISTING.match(line) and ":" not in line.split("](", 1)[0]:
            names, specs = _features(line.split("](", 1)[0])
            if specs and (names or "model" in specs):
                listings += 1
                if listings > 1:
                    return "uncertain"

    words, required = _features(_normalize(description))
    _, observed = _features(text)
    if any(len(values) > 1 for values in (*observed.values(), *required.values())):
        return "uncertain"
    if expected and codes and expected not in codes:
        return "mismatch"
    for kind, values in required.items():
        if kind in observed and values.isdisjoint(observed[kind]):
            return "mismatch"
    if expected in codes:
        return "confirmed"

    if not required or (not words and "model" not in required):
        return "uncertain"
    first_line = next((line for line in body.splitlines() if line.strip()), "")
    for candidate in [title, *(headings or [first_line])]:
        names, variants = _features(candidate)
        if words <= names and required == variants and required == observed:
            return "confirmed"
    return "uncertain"
