"""Translate application exceptions into HTTP responses."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

from backend.ingestion.inventory_xls import InventoryImportError
from backend.services.inventory import ImportConflict, ImportNotFound


def register_exception_handlers(app: FastAPI) -> None:
    """Register the application's typed HTTP exception handlers."""
    app.add_exception_handler(InventoryImportError, _handle_invalid_inventory)
    app.add_exception_handler(ImportNotFound, _handle_import_not_found)
    app.add_exception_handler(ImportConflict, _handle_import_conflict)
    app.add_exception_handler(OperationalError, _handle_database_operation_error)


async def _handle_invalid_inventory(
    _request: Request, exc: InventoryImportError
) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(exc)})


async def _handle_import_not_found(
    _request: Request, _exc: ImportNotFound
) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": "Import not found."})


async def _handle_import_conflict(
    _request: Request, exc: ImportConflict
) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(exc)})


async def _handle_database_operation_error(
    _request: Request, exc: OperationalError
) -> JSONResponse:
    # Libpq reports client-side connection failures without a SQLSTATE.
    sqlstate = getattr(exc.orig, "sqlstate", None)
    if not (
        exc.connection_invalidated
        or sqlstate is None
        or sqlstate.startswith("08")
        or sqlstate in {"57P01", "57P02", "57P03"}
    ):
        raise exc
    return JSONResponse(
        status_code=503, content={"detail": "The service is temporarily unavailable."}
    )
