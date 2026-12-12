"""Preview how an inventory snapshot would change the product catalog."""

import argparse
from collections.abc import Iterable
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, load_only

from backend.db import SessionFactory
from backend.ingestion.inventory_xls import (
    InventoryImportError,
    InventoryRow,
    parse_inventory_xls,
    read_inventory_xls,
)
from backend.models.product import Product
from backend.schemas.inventory import ImportCounts


def build_import_preview(
    rows: Iterable[InventoryRow], catalog: Iterable[Product]
) -> ImportCounts:
    """Compare validated, uniquely keyed rows with the catalog by internal code.

    Zero and negative quantities count independently of whether a product is
    new or changed. Missing products include inactive catalog entries.
    """
    remaining = {product.internal_code: product for product in catalog}
    new = updated = zero_quantity = negative_quantity = 0

    for row in rows:
        current = remaining.pop(row.internal_code, None)
        if current is None:
            new += 1
        elif current.gtin != row.resolved_gtin(
            current.gtin, current.original_description
        ) or (
            current.original_description,
            current.unit,
            current.price,
            current.quantity,
            current.active,
        ) != (row.original_description, row.unit, row.price, row.quantity, row.active):
            updated += 1
        zero_quantity += row.quantity == 0
        negative_quantity += row.quantity < 0

    return ImportCounts(
        new=new,
        updated=updated,
        missing=len(remaining),
        zero_quantity=zero_quantity,
        negative_quantity=negative_quantity,
    )


def _preview_catalog(rows: Iterable[InventoryRow], session: Session) -> ImportCounts:
    statement = select(Product).options(
        load_only(
            Product.internal_code,
            Product.original_description,
            Product.gtin,
            Product.unit,
            Product.price,
            Product.quantity,
            Product.active,
        )
    )
    return build_import_preview(rows, session.scalars(statement))


def preview_workbook(contents: bytes) -> ImportCounts:
    """Validate an uploaded XLS and compare it with the catalog without writes."""
    rows = parse_inventory_xls(contents)
    with SessionFactory() as session:
        return _preview_catalog(rows, session)


def main() -> None:
    """Validate an XLS and print preview counts without changing the database."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        rows = read_inventory_xls(args.file)
    except (InventoryImportError, OSError) as exc:
        parser.exit(1, f"Inventory validation failed: {exc}\n")
    try:
        with SessionFactory() as session:
            counts = _preview_catalog(rows, session)
    except SQLAlchemyError:
        parser.exit(
            1, "Could not read the catalog. Check the connection and migrations.\n"
        )

    print(counts.model_dump_json())


if __name__ == "__main__":
    main()
