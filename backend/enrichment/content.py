"""Scope product evidence consistently for identity checks and extraction."""

import re
from collections.abc import Iterator

_LINK = re.compile(r"\]\((?:\\.|[^()\\\s])+\)")
_RELATED = re.compile(
    r"#{2,6}\s+(?:(?:veja mais )?produtos relacionados|quem viu, viu também!?|veja também)",
    re.IGNORECASE,
)


def product_lines(markdown: str) -> Iterator[tuple[str, str]]:
    """Yield original and visible lines, stopping at a separate recommendations section."""
    headings = 0
    has_table = False
    for line in markdown.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            headings += 1
        if stripped.startswith("|"):
            has_table = True
        if _RELATED.fullmatch(stripped) and (
            headings == 1 or (not headings and has_table)
        ):
            break
        yield line, _LINK.sub("]", line)


# Only accept a complete association, never a number embedded in prose or a URL.
VARIANT_ROW = re.compile(
    r"(?:ean|gtin|upc)(?:-?1[234])?\s*:\s*(\d{8,14})\s*[-–—|]\s*"
    r"(\d{1,6}(?:[.,]\d{1,2})?\s*(?:v|kw|w|ml|l))",
    re.IGNORECASE,
)
