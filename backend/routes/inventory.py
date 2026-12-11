"""Expose the development-only inventory preview endpoint."""

from fastapi import APIRouter, HTTPException, Request
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool

from backend.ingestion.inventory_xls import MAX_FILE_BYTES, InventoryImportError
from backend.ingestion.preview import preview_workbook
from backend.schemas.inventory import ImportCounts

router = APIRouter(prefix="/admin/imports", tags=["inventory"])
_XLS_MEDIA_TYPE = "application/vnd.ms-excel"


@router.post(
    "/preview",
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                _XLS_MEDIA_TYPE: {"schema": {"type": "string", "format": "binary"}}
            },
        }
    },
)
async def preview_inventory(request: Request) -> ImportCounts:
    """Return catalog change counts for a raw XLS body of at most 10 MiB."""
    media_type = request.headers.get("content-type", "").split(";", 1)[0].lower()
    if media_type != _XLS_MEDIA_TYPE:
        raise HTTPException(415, f"Expected {_XLS_MEDIA_TYPE}.")

    contents = bytearray()
    async for chunk in request.stream():
        if len(contents) + len(chunk) > MAX_FILE_BYTES:
            raise HTTPException(413, "The workbook exceeds 10 MiB.")
        contents.extend(chunk)

    try:
        return await run_in_threadpool(preview_workbook, bytes(contents))
    except InventoryImportError as exc:
        raise HTTPException(422, str(exc)) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(503, "The catalog is temporarily unavailable.") from exc
