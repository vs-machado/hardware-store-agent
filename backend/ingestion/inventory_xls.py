"""Read and validate an inventory snapshot without applying it."""

import argparse
import json
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from struct import error as StructError

import xlrd
from xlrd.sheet import Cell, Sheet

from backend.gtin import canonical_gtin

REQUIRED_COLUMNS = ("procod", "prodes", "prouni", "propdv", "qtde", "loja")
MAX_FILE_BYTES = 10 * 1024 * 1024


class InventoryImportError(ValueError):
    """The input is not a valid single-store inventory export."""


@dataclass(frozen=True)
class InventoryRow:
    """Represent one validated product row from a single-store export.

    The internal code retains leading zeros, and the description is stored as
    provided by the spreadsheet. The unit may be absent. Price and quantity
    use decimal values, and quantity may be zero or negative.
    """

    internal_code: str
    original_description: str
    unit: str | None
    price: Decimal
    quantity: Decimal
    gtin: str | None = None
    has_gtin_column: bool = False
    reference_candidate: str | None = None

    def resolved_gtin(
        self, previous: str | None, previous_description: str
    ) -> str | None:
        """Prefer explicit identifiers and fill missing ones from eligible ERP barcodes."""
        if self.has_gtin_column or self.original_description != previous_description:
            return self.gtin
        return previous or self.gtin

    @property
    def active(self) -> bool:
        """Whether the product has a strictly positive stock quantity."""
        return self.quantity > 0


def _erp_barcode(code: str, reference: str) -> str | None:
    """Limit inference from this mixed ERP field to well-represented barcode ranges."""
    if len(code) != 13 or not code.startswith(("789", "790")):
        return None
    key = canonical_gtin(code)
    if not key or canonical_gtin(reference) not in (None, key):
        return None
    return code


def _columns(sheet: Sheet) -> dict[str, int]:
    if not sheet.nrows:
        raise InventoryImportError("The worksheet is empty.")
    headers = [str(value).strip().casefold() for value in sheet.row_values(0)]
    columns = {}
    for name in REQUIRED_COLUMNS:
        if name not in headers:
            raise InventoryImportError(f"Missing required column: {name}.")
        if headers.count(name) > 1:
            raise InventoryImportError(f"Duplicate column: {name}.")
        columns[name] = headers.index(name)
    for name in ("gtin", "proref"):
        if headers.count(name) > 1:
            raise InventoryImportError(f"Duplicate column: {name}.")
        if name in headers:
            columns[name] = headers.index(name)
    return columns


def _text(cell: Cell, column: str) -> str:
    if cell.ctype != xlrd.XL_CELL_TEXT or not cell.value.strip():
        raise InventoryImportError(f"{column} must contain non-empty text.")
    return cell.value


def _number(cell: Cell, column: str) -> Decimal:
    if cell.ctype != xlrd.XL_CELL_NUMBER:
        raise InventoryImportError(f"{column} must contain a number.")
    number = Decimal(str(cell.value))
    if not number.is_finite():
        raise InventoryImportError(f"{column} must contain a finite number.")
    return number


def _rows(sheet: Sheet) -> list[InventoryRow]:
    columns = _columns(sheet)
    products = []
    seen: dict[str, int] = {}
    store = None
    for index in range(1, sheet.nrows):
        cells = sheet.row(index)
        if all(
            cell.ctype in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK) for cell in cells
        ):
            continue
        row = {name: cells[column] for name, column in columns.items()}
        line = index + 1
        try:
            code = _text(row["procod"], "procod").strip()
            if code in seen:
                raise InventoryImportError(
                    f"Duplicate procod; first seen on row {seen[code]}."
                )
            row_store = _text(row["loja"], "loja").strip()
            if store is not None and row_store != store:
                raise InventoryImportError("The export contains more than one loja.")
            store = row_store
            description = _text(row["prodes"], "prodes")
            unit_cell = row["prouni"]
            if unit_cell.ctype not in (
                xlrd.XL_CELL_EMPTY,
                xlrd.XL_CELL_BLANK,
                xlrd.XL_CELL_TEXT,
            ):
                raise InventoryImportError("prouni must contain text or be empty.")
            unit = unit_cell.value.strip() or None
            price = _number(row["propdv"], "propdv")
            if price < 0:
                raise InventoryImportError("propdv cannot be negative.")
            quantity = _number(row["qtde"], "qtde")
            gtin = None
            if "gtin" in row and row["gtin"].ctype not in (
                xlrd.XL_CELL_EMPTY,
                xlrd.XL_CELL_BLANK,
            ):
                gtin = _text(row["gtin"], "gtin").strip()
                if not canonical_gtin(gtin):
                    raise InventoryImportError("Invalid GTIN.")
            ref = row.get("proref")
            reference = (
                ref.value.strip() if ref and ref.ctype == xlrd.XL_CELL_TEXT else ""
            )

        except InventoryImportError as exc:
            raise InventoryImportError(f"Row {line}: {exc}") from exc
        seen[code] = line
        products.append(
            InventoryRow(
                code,
                description,
                unit,
                price,
                quantity,
                gtin=gtin if "gtin" in row else _erp_barcode(code, reference),
                has_gtin_column="gtin" in row,
                reference_candidate=reference if canonical_gtin(reference) else None,
            )
        )
    if not products:
        raise InventoryImportError("The worksheet has no inventory rows.")
    return products


def read_inventory_xls(path: Path) -> list[InventoryRow]:
    """Return validated rows from a single-sheet, single-store XLS export.

    Raise InventoryImportError if the workbook or its data is invalid, or
    OSError if the file cannot be opened or read.
    """
    if path.suffix.casefold() != ".xls":
        raise InventoryImportError("The input must be an .xls file.")
    with path.open("rb") as source:
        contents = source.read(MAX_FILE_BYTES + 1)
    return parse_inventory_xls(contents)


def parse_inventory_xls(contents: bytes) -> list[InventoryRow]:
    """Validate workbook bytes using the same rules as the local file reader."""
    if len(contents) > MAX_FILE_BYTES:
        raise InventoryImportError("The .xls file exceeds the 10 MiB size limit.")
    try:
        book = xlrd.open_workbook(file_contents=contents)
        try:
            if book.nsheets != 1:
                raise InventoryImportError(
                    "The .xls file must contain exactly one worksheet."
                )
            return _rows(book.sheet_by_index(0))
        finally:
            book.release_resources()
    except (xlrd.XLRDError, StructError, IndexError) as exc:
        raise InventoryImportError("The .xls workbook could not be read.") from exc


def main() -> None:
    """Validate the export and print aggregate counts as JSON."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        products = read_inventory_xls(args.file)
    except (InventoryImportError, OSError) as exc:
        parser.exit(1, f"Inventory validation failed: {exc}\n")
    summary = {
        "rows": len(products),
        "positive_quantity": sum(product.active for product in products),
        "zero_quantity": sum(product.quantity == 0 for product in products),
        "negative_quantity": sum(product.quantity < 0 for product in products),
        "zero_price": sum(product.price == 0 for product in products),
        "missing_unit": sum(product.unit is None for product in products),
    }
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
