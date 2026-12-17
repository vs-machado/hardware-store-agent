"""Expose administrator endpoints for reading and importing inventory."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import PositiveInt
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from backend.db import get_session
from backend.ingestion.inventory_xls import MAX_FILE_BYTES
from backend.routes.auth import require_admin
from backend.schemas.inventory import (
    ImportConfirmation,
    ImportPreview,
    ImportRunRead,
    InventoryCatalog,
)
from backend.services.inventory import (
    apply_import,
    create_import,
    read_catalog,
    read_import,
)

router = APIRouter(prefix="/admin", tags=["inventory"])
_XLS_MEDIA_TYPE = "application/vnd.ms-excel"
_AdminId = Annotated[int, Depends(require_admin)]


@router.get("/inventory", dependencies=[Depends(require_admin)])
def list_inventory(
    session: Annotated[Session, Depends(get_session)], response: Response
) -> InventoryCatalog:
    """List the current inventory, including unavailable products."""
    response.headers["Cache-Control"] = "no-store"
    return read_catalog(session)


@router.post(
    "/imports/preview",
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                _XLS_MEDIA_TYPE: {"schema": {"type": "string", "format": "binary"}}
            },
        }
    },
)
async def preview_inventory(
    request: Request, user_id: _AdminId, filename: Annotated[str, Query(max_length=255)]
) -> ImportPreview:
    """Stage an XLS body of at most 10 MiB and return its preview ID and counts."""
    media_type = request.headers.get("content-type", "").split(";", 1)[0].lower()
    if media_type != _XLS_MEDIA_TYPE:
        raise HTTPException(415, f"Expected {_XLS_MEDIA_TYPE}.")

    contents = bytearray()
    async for chunk in request.stream():
        if len(contents) + len(chunk) > MAX_FILE_BYTES:
            raise HTTPException(413, "The workbook exceeds 10 MiB.")
        contents.extend(chunk)

    return await run_in_threadpool(create_import, bytes(contents), filename, user_id)


@router.get("/imports/{run_id}")
def get_import_status(run_id: PositiveInt, user_id: _AdminId) -> ImportRunRead:
    """Return the status of the administrator's import."""
    return read_import(run_id, user_id)


@router.post("/imports/{run_id}/apply")
def confirm_inventory(
    run_id: PositiveInt, confirmation: ImportConfirmation, user_id: _AdminId
) -> ImportRunRead:
    """Apply the administrator's reviewed snapshot after explicit confirmation."""
    return apply_import(run_id, user_id, confirmed=confirmation.confirmed)
