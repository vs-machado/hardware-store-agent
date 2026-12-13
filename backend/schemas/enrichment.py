"""Describe a read-only snapshot of active product discovery."""

from typing import Literal

from pydantic import BaseModel, NonNegativeInt

Status = Literal["pending", "failed", "candidate", "confirmed"]


class EnrichmentItem(BaseModel):
    """Report identity confidence without approving provisional attributes."""

    code: str
    name: str
    status: Status
    source: str | None = None
    excerpt: str | None = None
    error: str | None = None


class EnrichmentCounts(BaseModel):
    """Include all dashboard states even for an empty inventory."""

    pending: NonNegativeInt = 0
    failed: NonNegativeInt = 0
    candidate: NonNegativeInt = 0
    confirmed: NonNegativeInt = 0


class EnrichmentDashboard(BaseModel):
    """Return products and counts from the same database snapshot."""

    items: list[EnrichmentItem]
    counts: EnrichmentCounts
