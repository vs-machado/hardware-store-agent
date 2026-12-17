"""Define the public contracts for inventory reads and imports."""

from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Annotated

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    PositiveInt,
    StrictBool,
)

_Count = Annotated[int, Field(strict=True, ge=0)]


class InventoryProduct(BaseModel):
    """Expose the ERP product and its stock in the current snapshot."""

    code: str
    name: str
    gtin: str | None
    price: Decimal
    quantity: Decimal
    unit: str | None


class InventoryCatalog(BaseModel):
    """Return the catalog and the latest applied import date, if any."""

    items: list[InventoryProduct]
    snapshot_date: date | None


class ImportStatus(str, Enum):
    """Track an import from upload through preview and application."""

    PENDING = "pending"
    READY = "ready"
    APPLYING = "applying"
    APPLIED = "applied"
    FAILED = "failed"


class ImportCounts(BaseModel):
    """Summarize the proposed changes and quantities in the incoming file.

    Zero and negative stock counts can overlap with new or updated SKUs.
    Missing SKUs are catalog entries absent from the incoming file.
    """

    new: _Count
    updated: _Count
    missing: _Count
    zero_quantity: _Count
    negative_quantity: _Count


class ImportPreview(BaseModel):
    """Show the impact of applying an import before confirmation."""

    import_run_id: PositiveInt
    counts: ImportCounts


class ImportConfirmation(BaseModel):
    """Record the administrator's explicit confirmation of a complete export."""

    confirmed: StrictBool


class ImportRunRead(BaseModel):
    """Expose import status without the internal file hash or storage path."""

    model_config = ConfigDict(from_attributes=True)

    id: PositiveInt
    filename: str
    status: ImportStatus
    counts: ImportCounts | None
    error: str | None
    started_at: AwareDatetime
    finished_at: AwareDatetime | None
