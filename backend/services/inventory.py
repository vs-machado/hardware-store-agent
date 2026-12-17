"""Read the catalog and stage and apply validated inventory exports."""

import json
import logging
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from os import environ
from pathlib import Path
from tempfile import NamedTemporaryFile

from sqlalchemy import Date, case, cast, func, select, text, true
from sqlalchemy.orm import Session

from backend.db import SessionFactory
from backend.ingestion.inventory_xls import (
    InventoryImportError,
    InventoryRow,
    parse_inventory_xls,
)
from backend.ingestion.preview import build_import_preview
from backend.models.import_run import ImportRun
from backend.models.product import Product
from backend.schemas.inventory import (
    ImportPreview,
    ImportRunRead,
    ImportStatus,
    InventoryCatalog,
    InventoryProduct,
)

_PREVIEW_TTL = timedelta(hours=24)
_logger = logging.getLogger(__name__)
inventory_snapshot_date = select(
    cast(
        func.timezone("America/Sao_Paulo", func.max(ImportRun.finished_at)), Date
    ).label("snapshot_date")
).where(ImportRun.status == ImportStatus.APPLIED)


class ImportNotFound(LookupError):
    """The import does not exist or belongs to another administrator."""


class ImportConflict(ValueError):
    """The staged import cannot be applied as previewed."""


def _owned_run(
    session: Session, run_id: int, user_id: int, *, lock: bool = False
) -> ImportRun:
    query = select(ImportRun).where(
        ImportRun.id == run_id, ImportRun.user_id == user_id
    )
    run = session.scalar(query.with_for_update() if lock else query)
    if run is None:
        raise ImportNotFound
    return run


def _catalog_digest(products: list[Product]) -> str:
    data = [
        (
            p.internal_code,
            p.original_description,
            p.gtin,
            p.unit,
            str(p.price),
            str(p.quantity),
            p.active,
        )
        for p in products
    ]
    return sha256(json.dumps(data, ensure_ascii=False).encode()).hexdigest()


def _catalog(session: Session) -> list[Product]:
    return list(session.scalars(select(Product).order_by(Product.internal_code)))


def read_catalog(session: Session) -> InventoryCatalog:
    """Read all products and the import date from the same database snapshot."""
    snapshot = inventory_snapshot_date.subquery()
    # Items missing from the latest import keep their previous ERP values.
    # An inactive item with a last known positive quantity has no current stock.
    quantity = case(
        (Product.active.is_(False) & (Product.quantity > 0), 0),
        else_=Product.quantity,
    )
    query = (
        select(
            snapshot.c.snapshot_date,
            Product.internal_code.label("code"),
            Product.original_description.label("name"),
            Product.gtin,
            Product.price,
            quantity.label("quantity"),
            Product.unit,
        )
        .select_from(snapshot.outerjoin(Product, true()))
        .order_by(Product.internal_code)
    )
    rows = session.execute(query).mappings().all()
    return InventoryCatalog(
        items=[
            InventoryProduct.model_validate(row) for row in rows if row.code is not None
        ],
        snapshot_date=rows[0].snapshot_date,
    )


def _discard_upload(path: Path) -> None:
    try:
        path.unlink(missing_ok=True)
    except OSError:
        _logger.warning("Could not remove a staged inventory upload.", exc_info=True)


def expire_imports() -> int:
    """Expire abandoned previews and remove their staged uploads."""
    now = datetime.now(timezone.utc)
    with SessionFactory.begin() as session:
        runs = list(
            session.scalars(
                select(ImportRun)
                .where(
                    ImportRun.status == ImportStatus.READY,
                    ImportRun.started_at <= now - _PREVIEW_TTL,
                )
                .with_for_update(skip_locked=True)
            )
        )
        for run in runs:
            if run.temporary_path:
                Path(run.temporary_path).unlink(missing_ok=True)
            run.temporary_path = None
            run.status = ImportStatus.FAILED
            run.error = "The preview expired before confirmation."
            run.finished_at = now
    return len(runs)


def create_import(contents: bytes, filename: str, user_id: int) -> ImportPreview:
    """Validate the upload and persist its owner, preview, and temporary file."""
    filename = Path(filename.replace("\\", "/")).name
    if not filename.lower().endswith(".xls") or not filename.isprintable():
        raise InventoryImportError("The input must have a valid .xls filename.")
    rows = parse_inventory_xls(contents)
    directory = Path(environ.get("IMPORT_UPLOAD_DIR", "/tmp/hardware-store-imports"))
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    with NamedTemporaryFile(suffix=".xls", dir=directory, delete=False) as upload:
        path = Path(upload.name)
        try:
            upload.write(contents)
            upload.flush()
            with SessionFactory.begin() as session:
                products = _catalog(session)
                counts = build_import_preview(rows, products)
                run = ImportRun(
                    filename=filename,
                    file_hash=sha256(contents).hexdigest(),
                    catalog_hash=_catalog_digest(products),
                    status=ImportStatus.READY,
                    counts=counts.model_dump(),
                    temporary_path=str(path),
                    user_id=user_id,
                )
                session.add(run)
                session.flush()
                result = ImportPreview(import_run_id=run.id, counts=counts)
        except Exception:
            _discard_upload(path)
            raise
    return result


def read_import(run_id: int, user_id: int) -> ImportRunRead:
    """Return the status of an import owned by the administrator."""
    with SessionFactory() as session:
        return ImportRunRead.model_validate(_owned_run(session, run_id, user_id))


def _update_products(
    session: Session, rows: list[InventoryRow], products: list[Product]
) -> None:
    remaining = {product.internal_code: product for product in products}
    for row in rows:
        product = remaining.pop(row.internal_code, None)
        if product is None:
            product = Product(internal_code=row.internal_code, gtin=row.gtin)
            session.add(product)
        else:
            gtin = row.resolved_gtin(product.gtin, product.original_description)
            if (
                product.original_description != row.original_description
                or product.gtin != gtin
            ):
                product.gtin = gtin
                product.enrichment = {}
                product.enrichment_status = "pending"
                product.semantic_text = None
                product.content_hash = None
                product.enriched_at = None
        product.original_description = row.original_description
        product.unit = row.unit
        product.price = row.price
        product.quantity = row.quantity
        product.active = row.active

    for product in remaining.values():
        product.active = False


def apply_import(run_id: int, user_id: int, *, confirmed: bool) -> ImportRunRead:
    """Apply a confirmed snapshot once, rolling back all changes on failure."""
    if not confirmed:
        raise ImportConflict("Confirm that the export covers the complete inventory.")
    with SessionFactory.begin() as session:
        run = _owned_run(session, run_id, user_id, lock=True)
        if run.status == ImportStatus.APPLIED:
            return ImportRunRead.model_validate(run)
        if (
            run.status != ImportStatus.READY
            or not run.temporary_path
            or datetime.now(timezone.utc) - run.started_at >= _PREVIEW_TTL
        ):
            raise ImportConflict(
                "This preview is no longer available. Upload the file again."
            )
        path = Path(run.temporary_path)
        try:
            contents = path.read_bytes()
        except OSError as exc:
            raise ImportConflict(
                "The staged file is unavailable. Upload the file again."
            ) from exc
        if sha256(contents).hexdigest() != run.file_hash:
            raise ImportConflict("The staged file changed. Upload the file again.")
        rows = parse_inventory_xls(contents)
        session.execute(text("LOCK TABLE public.products IN SHARE ROW EXCLUSIVE MODE"))
        products = _catalog(session)
        if _catalog_digest(products) != run.catalog_hash:
            raise ImportConflict(
                "The catalog changed. Upload the file for a new preview."
            )
        _update_products(session, rows, products)
        run.status = ImportStatus.APPLIED
        run.finished_at = datetime.now(timezone.utc)
        run.temporary_path = None
        result = ImportRunRead.model_validate(run)

    _discard_upload(path)
    return result


if __name__ == "__main__":
    print(f"Expired previews: {expire_imports()}")
