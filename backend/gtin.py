"""Validate GTIN syntax independently of identifier provenance."""


def canonical_gtin(value: str) -> str | None:
    """Return a 14-digit comparison key or None, without asserting ownership."""
    if len(value) not in (8, 12, 13, 14) or not value.isascii() or not value.isdigit():
        return None
    total = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(reversed(value)))
    return value.zfill(14) if total and total % 10 == 0 else None
