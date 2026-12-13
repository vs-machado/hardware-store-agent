"""Expose the enrichment dashboard to administrators."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.db import get_session
from backend.routes.auth import require_admin
from backend.schemas.enrichment import EnrichmentDashboard
from backend.services.enrichment import read_dashboard

router = APIRouter(
    prefix="/admin", tags=["enrichment"], dependencies=[Depends(require_admin)]
)


@router.get("/enrichment")
def list_enrichment(
    session: Annotated[Session, Depends(get_session)],
) -> EnrichmentDashboard:
    """List active products with discovery status and bounded source excerpts."""
    return read_dashboard(session)
