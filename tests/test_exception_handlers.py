"""Verify that shared handlers do not leak feature-specific error messages."""

import psycopg
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from backend.exception_handlers import register_exception_handlers


def test_connection_error_in_profile_route_returns_generic_detail():
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/profile")
    def read_profile():
        raise OperationalError(
            "SELECT email FROM users",
            None,
            psycopg.OperationalError("connection refused at internal-db"),
        )

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/profile")

    assert response.status_code == 503
    assert response.json() == {"detail": "The service is temporarily unavailable."}


def test_unrelated_value_error_does_not_become_an_inventory_error():
    app = FastAPI()
    register_exception_handlers(app)
    detail = "The .xls workbook could not be read."

    @app.get("/profile")
    def read_profile():
        raise ValueError(detail)

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/profile")

    assert response.status_code == 500
    assert detail not in response.text
