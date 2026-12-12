"""Audit local identifier candidates without sending them to search providers."""

import argparse
import json
from collections import Counter
from pathlib import Path

from backend.gtin import canonical_gtin
from backend.ingestion.inventory_xls import InventoryRow, read_inventory_xls


def classify(row: InventoryRow) -> str:
    """Compare candidate keys without treating agreement as proof of assignment."""
    code = canonical_gtin(row.internal_code)
    ref = canonical_gtin(row.reference_candidate or "")
    if code and ref:
        return "agreement" if code == ref else "conflict"
    if code:
        return "procod_only"
    return "proref_only" if ref else "neither"


def main() -> None:
    """Print aggregate counts and optionally create a private SKU-level report."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    rows = read_inventory_xls(args.file)
    summary = {
        "rows": len(rows),
        "explicit_gtin": sum(bool(row.gtin) and row.has_gtin_column for row in rows),
        "inferred_gtin": sum(
            bool(row.gtin) and not row.has_gtin_column for row in rows
        ),
        "active_with_gtin": sum(row.active and bool(row.gtin) for row in rows),
        "all": Counter(map(classify, rows)),
        "active": Counter(classify(row) for row in rows if row.active),
    }
    if args.report:
        details = [
            dict(
                internal_code=row.internal_code,
                description=row.original_description,
                active=row.active,
                gtin=row.gtin,
                reference_candidate=row.reference_candidate,
                status=classify(row),
            )
            for row in rows
        ]
        with args.report.open("x", encoding="utf-8") as report:
            json.dump(
                dict(summary=summary, products=details),
                report,
                ensure_ascii=False,
                indent=2,
            )
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
