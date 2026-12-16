"""Provide the local FastAPI application for inventory development."""

from fastapi import FastAPI

from backend.exception_handlers import register_exception_handlers
from backend.routes.catalogs import router as catalogs_router
from backend.routes.chat import router as chat_router
from backend.routes.enrichment import router as enrichment_router
from backend.routes.inventory import router as inventory_router

app = FastAPI(title="Hardware Store Agent")
register_exception_handlers(app)
app.include_router(inventory_router)
app.include_router(catalogs_router)
app.include_router(enrichment_router)
app.include_router(chat_router)
