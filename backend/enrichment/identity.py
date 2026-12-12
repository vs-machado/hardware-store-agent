"""Check product identity before accepting attributes from an untrusted page."""

import re
import unicodedata
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from backend.enrichment.content import VARIANT_ROW, product_lines
from backend.gtin import canonical_gtin
from backend.scraping.crawl import CrawlResult
from backend.scraping.jsonld import StructuredProduct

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
    "adicionar ao seu pedido",
    "politica de devolucao",
    "deixe seu comentario e sua avaliacao",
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
    value = value.replace('\\"', '"')
    value = unicodedata.normalize("NFD", value.casefold())
    value = "".join(c for c in value if not unicodedata.combining(c))
    value = re.sub(r"(?<=\d),(?=\d)", ".", value.replace("×", "x"))
    value = re.sub(r'(?<=\d) *["″”]', " pol ", value)
    return re.sub(r"[^\S\n]+", " ", value)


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
        # Portuguese prepositions before counts and installments are not model prefixes.
        if re.match(r"(?:de|em|ate|o|com) ", match.group()):
            return match.group()
        if re.search(
            r"cupom(?: r\$[0-9]+)? *: $",
            value[max(0, match.start() - 30) : match.start()],
        ):
            return match.group()
        code = re.sub(r"[ -]", "", match.group())
        variants.setdefault("model", set()).add(code)
        return " "

    value = _SPEC.sub(collect_spec, _GTIN.sub(" ", value))
    value = _MODEL.sub(collect_model, value)
    if re.search(r"\bbivolt\b", value):
        variants.setdefault("v", set()).add("bivolt")
    words = set(re.findall(r"[a-z0-9]+", value)) - {"de", "do", "da", "com", "para"}
    return words, variants


Verdict = Literal["confirmed", "mismatch", "uncertain"]
Features = dict[str, set[str]]


@dataclass(frozen=True)
class IdentityDecision:
    """Restrict attribute extraction to the matched evidence when scope is known.

    None permits the ordinary product body. An empty string suppresses Markdown.
    A selected structured product supplies its own evidence instead.
    """

    verdict: Verdict
    evidence: str | None = None
    product: StructuredProduct | None = None


def _conflicts(required: Features, observed: Features) -> bool:
    return any(
        k in observed and observed[k] != values for k, values in required.items()
    )


def _variant_rows(
    lines: list[str], expected: str, required: Features
) -> IdentityDecision:
    """Require adjacent, unambiguous barcode rows sharing one measurement type."""
    uncertain = IdentityDecision("uncertain", "")
    matched = []
    kinds = set()
    seen = set()
    positions = []
    for index, line in enumerate(lines):
        if not _GTIN.search(_normalize(line)):
            continue
        row = VARIANT_ROW.fullmatch(line.strip())
        if not row or not (code := canonical_gtin(row[1])):
            return uncertain
        if code in seen:
            return uncertain
        seen.add(code)
        _, specs = _features(_normalize(row[2]))
        kinds.update(specs)
        positions.append(index)
        if code == expected:
            matched.append((line, specs))
    if len(matched) != 1 or len(kinds) != 1 or len(positions) < 2:
        return uncertain
    if positions[-1] - positions[0] + 1 != len(positions):
        return uncertain
    line, specs = matched[0]
    if _conflicts(required, specs):
        return IdentityDecision("mismatch", "")
    return IdentityDecision("confirmed", line)


def _barcode_table(lines: list[str], expected: str) -> str | None:
    """Return one matching table, an empty string for ambiguity, or None if absent."""
    tables = set()
    block = []
    matches = False
    for line in [*lines, ""]:
        if re.fullmatch(r" *\|[^|]+\|[^|]+\| *", line):
            block.append(line)
            label, value = line.strip().strip("|").split("|")
            if label.strip().casefold() in {"ean", "gtin", "upc"}:
                if canonical_gtin(value.strip()) != expected:
                    return ""
                matches = True
            continue
        if matches:
            tables.add("\n".join(block))
        block = []
        matches = False
    if not tables:
        return None
    return tables.pop() if len(tables) == 1 else ""


def _structured_match(
    page: CrawlResult,
    expected: str,
    words: set[str],
    required: Features,
    codes: set[str],
    body: str,
) -> IdentityDecision:
    """Match one explicit GTIN and reject contradictory product or page identities."""
    uncertain = IdentityDecision("uncertain", "")
    matches = [p for p in page.products if canonical_gtin(p.gtin) == expected]
    if not matches:
        return uncertain if expected in codes else IdentityDecision("mismatch", "")
    if len(matches) != 1 or (codes and expected not in codes):
        return uncertain
    product = matches[0]
    names, specs = _features(_normalize(product.name + " " + product.brand))
    if product.model:
        _, model_specs = _features(_normalize(product.model))
        for key, values in model_specs.items():
            specs.setdefault(key, set()).update(values)
    if not words or not words <= names or any(len(v) != 1 for v in required.values()):
        return uncertain
    if _conflicts(required, specs):
        return uncertain
    # Visible variant labels can contradict stale structured metadata.
    for line in body.splitlines():
        label = line.replace("**", "").strip(" *|")
        if re.match(
            r"^(?:tensao|voltagem|potencia|volume|modelo) *[:|]", label
        ) or line.startswith("# "):
            _, visible = _features(label)
            if _conflicts(required, visible) or _conflicts(specs, visible):
                return uncertain
        if row := VARIANT_ROW.fullmatch(line.strip()):
            if canonical_gtin(row[1]) == expected:
                _, linked = _features(row[2])
                if _conflicts(required, linked) or _conflicts(specs, linked):
                    return uncertain
    _, title_specs = _features(_normalize(page.title))
    if _conflicts(required, title_specs):
        return uncertain
    return IdentityDecision("confirmed", "", product)


def assess_identity(
    description: str, gtin: str | None, page: CrawlResult
) -> IdentityDecision:
    """Select barcode evidence before applying conservative whole-page rules."""
    expected = canonical_gtin((gtin or "").strip())
    title = _normalize(page.title)
    pairs = list(product_lines(page.markdown))
    body = _normalize("\n".join(text for _, text in pairs))
    text = f"{title}\n{body}"
    codes = {code for raw in _GTIN.findall(text) if (code := canonical_gtin(raw))}
    words, required = _features(_normalize(description))
    if page.products and expected:
        return _structured_match(page, expected, words, required, codes, body)
    if expected and expected in codes:
        lines = [line for line, _ in pairs]
        table = _barcode_table(lines, expected) if len(codes) == 1 else None
        if len(codes) > 1 or table is not None:
            names, title_specs = _features(title)
            if (
                not words
                or not words <= names
                or _MULTIPLE.search(text)
                or len(re.findall(r"^ *# +", body, re.MULTILINE)) > 1
                or any(len(v) != 1 for v in required.values())
                or _conflicts(required, title_specs)
            ):
                return IdentityDecision("uncertain", "")
            if len(codes) > 1:
                return _variant_rows(lines, expected, required)
            _, observed = _features(text)
            if (
                table
                and required
                and required.keys() <= title_specs.keys()
                and not _conflicts(required, observed)
            ):
                return IdentityDecision("confirmed", table)
            return IdentityDecision("uncertain", "")
    elif len(codes) > 1:
        return IdentityDecision("uncertain", "")

    verdict = _whole_page(title, body, words, required, expected, codes)
    return IdentityDecision(verdict)


def verify_identity(description: str, gtin: str | None, page: CrawlResult) -> Verdict:
    """Return the verdict alone for callers that do not extract attributes."""
    return assess_identity(description, gtin, page).verdict


def _whole_page(
    title: str,
    body: str,
    words: set[str],
    required: Features,
    expected: str | None,
    codes: set[str],
) -> Verdict:
    text = f"{title}\n{body}"
    # Only ignore standalone section labels; a suffix may name another variant.
    headings = [
        heading
        for heading in re.findall(r"^ *#{1,3} +(.+)$", body, re.MULTILINE)
        if heading.strip(" :*#") and heading.strip(" :*#") not in _SECTION_TITLES
    ]
    if _MULTIPLE.search(text) or len(headings) > 1:
        return "uncertain"

    # Two rows with their own product names can share the exact same specs.
    # Attribute rows such as 'Tensão: 220 V' are not separate listings.
    listings = 0
    for line in body.splitlines():
        if _LISTING.match(line) and ":" not in line:
            names, specs = _features(line)
            if specs and (names or "model" in specs):
                listings += 1
                if listings > 1:
                    return "uncertain"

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
