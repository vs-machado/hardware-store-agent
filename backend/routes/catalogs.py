"""Expose authenticated PDF ingestion and read-only access to catalog text."""

from datetime import datetime
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, HttpUrl, PositiveInt
from starlette.concurrency import run_in_threadpool

from backend.routes.auth import require_admin
from backend.services import catalogs

router = APIRouter(
    prefix="/admin/catalogs", tags=["catalogs"], dependencies=[Depends(require_admin)]
)
_MAX_BYTES = 200 * 1024 * 1024
_Label = Annotated[str, Query(min_length=1, max_length=100, pattern=r"\S")]


class CatalogRead(BaseModel):
    """Describe one upload whose counts become available after extraction."""

    id: int
    brand: str
    edition: str
    source_url: str
    sha256: str
    status: Literal["pending", "ready", "failed"]
    page_count: int | None
    pages_without_text: int | None
    created_at: datetime


class CatalogPage(BaseModel):
    """Return untrusted native text with its one-based PDF page number."""

    page_number: int
    content: str


@router.post(
    "",
    status_code=202,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "application/pdf": {"schema": {"type": "string", "format": "binary"}}
            },
        }
    },
)
async def upload_catalog(
    request: Request,
    brand: _Label,
    edition: _Label,
    source_url: HttpUrl,
    user_id: Annotated[int, Depends(require_admin)],
) -> CatalogRead:
    """Stream a local PDF without requesting the supplied provenance URL."""
    if (
        request.headers.get("content-type", "").split(";")[0].strip().lower()
        != "application/pdf"
    ):
        raise HTTPException(415, "Envie um arquivo PDF.")
    if source_url.username or source_url.password or len(str(source_url)) > 2048:
        raise HTTPException(422, "Informe um endereço público sem credenciais.")
    digest = sha256()
    prefix = bytearray()
    directory = catalogs.upload_dir()
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = NamedTemporaryFile(dir=directory, suffix=".pdf", delete=False)
    try:
        with tmp:
            async for chunk in request.stream():
                if tmp.tell() + len(chunk) > _MAX_BYTES:
                    raise HTTPException(413, "O PDF excede o limite de 200 MiB.")
                prefix.extend(chunk[: 5 - len(prefix)])
                if len(prefix) == 5 and prefix != b"%PDF-":
                    raise HTTPException(422, "O arquivo não é um PDF válido.")
                digest.update(chunk)
                await run_in_threadpool(tmp.write, chunk)
            if len(prefix) < 5:
                raise HTTPException(422, "O arquivo não é um PDF válido.")
        row = await run_in_threadpool(
            catalogs.register,
            brand.strip().upper(),
            edition.strip(),
            str(source_url),
            digest.hexdigest(),
            Path(tmp.name).name,
            user_id,
        )
    except BaseException:
        Path(tmp.name).unlink(missing_ok=True)
        raise
    return CatalogRead(**row)


@router.get("")
def list_catalogs() -> list[CatalogRead]:
    """List the 50 most recently registered documents across administrators."""
    return [CatalogRead(**row) for row in catalogs.recent_catalogs()]


@router.get("/{catalog_id}")
def get_catalog(catalog_id: PositiveInt) -> CatalogRead:
    """Read the current extraction status for a single upload."""
    row = catalogs.read_catalog(catalog_id)
    if row is None:
        raise HTTPException(404, "Catálogo não encontrado.")
    return CatalogRead(**row)


@router.get("/{catalog_id}/pages/{number}")
def get_catalog_page(catalog_id: PositiveInt, number: PositiveInt) -> CatalogPage:
    """Read a single extracted page after publication."""
    content = catalogs.read_page(catalog_id, number)
    if content is None:
        raise HTTPException(404, "Página não encontrada.")
    return CatalogPage(page_number=number, content=content)
