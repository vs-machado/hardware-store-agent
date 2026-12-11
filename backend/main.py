"""Provide the local FastAPI application for inventory development."""

from fastapi import FastAPI

from backend.exception_handlers import register_exception_handlers
from backend.routes.inventory import router as inventory_router

app = FastAPI(title="Hardware Store Agent")
register_exception_handlers(app)
app.include_router(inventory_router)
