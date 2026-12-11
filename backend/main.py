"""Provide the local FastAPI application for inventory development."""

from fastapi import FastAPI

from backend.routes.inventory import router as inventory_router

app = FastAPI(title="Hardware Store Agent")
app.include_router(inventory_router)
