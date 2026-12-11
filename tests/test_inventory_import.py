from decimal import Decimal

import pytest
import xlwt

from backend.ingestion import inventory_xls as inventory
from backend.ingestion.inventory_xls import InventoryImportError, read_inventory_xls

HEADERS = ("procod", "prodes", "prouni", "propdv", "qtde", "loja", "proref")
VALID_ROW = ("00123", "Arruela", "UN", 12.35, 3, "01", "7894900011517")


@pytest.fixture
def write_inventory(tmp_path):
    def write(rows, *, headers=HEADERS, extra_sheet=False):
        path = tmp_path / "inventory.xls"
        workbook = xlwt.Workbook()
        sheet = workbook.add_sheet("Inventory")
        for i, row in enumerate([headers, *rows]):
            for j, value in enumerate(row):
                if value is not None:
                    sheet.write(i, j, value)
        if extra_sheet:
            workbook.add_sheet("Second store")
        workbook.save(str(path))
        return path

    return write


def test_preserves_codes_descriptions_and_decimal_values(write_inventory):
    rows = [(" 00123 ", ' Arruela  1/2" ', " UN ", 12.35, 1.25, "01", "7894900011517")]
    (product,) = read_inventory_xls(write_inventory(rows))
    assert product.internal_code == "00123"
    assert product.original_description == ' Arruela  1/2" '
    assert product.unit == "UN"
    assert product.price == Decimal("12.35")
    assert product.quantity == Decimal("1.25")
    assert product.active


@pytest.mark.parametrize("quantity", [0, -1.5])
def test_keeps_unavailable_rows_and_blank_units(write_inventory, quantity):
    rows = [("00123", "Arruela", None, 0, quantity, "01")]
    (product,) = read_inventory_xls(write_inventory(rows))
    assert product.quantity == Decimal(str(quantity))
    assert product.price == Decimal("0")
    assert product.unit is None
    assert not product.active


def test_rejects_duplicate_codes_after_trimming(write_inventory):
    rows = [VALID_ROW, (), (" 00123 ", *VALID_ROW[1:])]
    with pytest.raises(
        InventoryImportError, match="Row 4: Duplicate procod; first seen on row 2"
    ):
        read_inventory_xls(write_inventory(rows))


@pytest.mark.parametrize(
    ("column", "value", "message"),
    [
        (0, 123, "procod must contain non-empty text"),
        (1, " ", "prodes must contain non-empty text"),
        (3, "12,35", "propdv must contain a number"),
        (3, -0.5, "propdv cannot be negative"),
        (4, None, "qtde must contain a number"),
    ],
)
def test_rejects_invalid_cells(write_inventory, column, value, message):
    row = list(VALID_ROW)
    row[column] = value
    with pytest.raises(InventoryImportError, match=f"Row 2: {message}"):
        read_inventory_xls(write_inventory([row]))


@pytest.mark.parametrize(
    ("headers", "message"),
    [
        (HEADERS[:4], "Missing required column: qtde"),
        ((*HEADERS, " QTDE "), "Duplicate column: qtde"),
    ],
)
def test_rejects_ambiguous_or_missing_headers(write_inventory, headers, message):
    with pytest.raises(InventoryImportError, match=message):
        read_inventory_xls(write_inventory([VALID_ROW], headers=headers))


def test_rejects_mixed_stores(write_inventory):
    rows = [VALID_ROW, ("00124", *VALID_ROW[1:5], "02")]
    with pytest.raises(
        InventoryImportError, match="Row 3: The export contains more than one loja"
    ):
        read_inventory_xls(write_inventory(rows))


def test_rejects_multiple_sheets(write_inventory):
    with pytest.raises(InventoryImportError, match="exactly one worksheet"):
        read_inventory_xls(write_inventory([VALID_ROW], extra_sheet=True))


def test_rejects_header_only_snapshot(write_inventory):
    with pytest.raises(InventoryImportError, match="no inventory rows"):
        read_inventory_xls(write_inventory([]))


def test_rejects_corrupt_workbook(tmp_path):
    path = tmp_path / "broken.xls"
    path.write_bytes(b"Not an Excel workbook")
    with pytest.raises(InventoryImportError, match="workbook could not be read"):
        read_inventory_xls(path)


def test_rejects_oversized_workbook(write_inventory, monkeypatch):
    path = write_inventory([VALID_ROW])
    monkeypatch.setattr(inventory, "MAX_FILE_BYTES", 128)
    with pytest.raises(InventoryImportError, match="size limit"):
        read_inventory_xls(path)
