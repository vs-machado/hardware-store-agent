"""Verify how the import preview classifies catalog changes."""

from decimal import Decimal

from backend.ingestion.inventory_xls import InventoryRow
from backend.ingestion.preview import build_import_preview
from backend.models.product import Product


def _row(code: str, *, quantity: str = "2") -> InventoryRow:
    return InventoryRow(code, "Washer", "UN", Decimal("4.50"), Decimal(quantity))


def _product(code: str, *, active: bool = True) -> Product:
    return Product(
        internal_code=code,
        original_description="Washer",
        unit="UN",
        price=Decimal("4.50"),
        quantity=Decimal("2"),
        active=active,
    )


def test_preview_counts_stock_and_catalog_changes_independently():
    rows = [_row("01"), _row("02", quantity="0"), _row("03", quantity="-1")]
    catalog = [_product("01"), _product("02"), _product("04")]

    assert build_import_preview(rows, catalog).model_dump() == {
        "new": 1,
        "updated": 1,
        "missing": 1,
        "zero_quantity": 1,
        "negative_quantity": 1,
    }
    assert catalog[1].active is True


def test_preview_counts_a_returning_product_even_when_its_stock_is_unchanged():
    row = _row("001")
    counts = build_import_preview(
        [row], [_product("001", active=False), _product("1", active=False)]
    )

    assert (counts.new, counts.updated, counts.missing) == (0, 1, 1)
