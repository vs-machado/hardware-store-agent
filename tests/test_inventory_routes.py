"""Exercise XLS uploads through the preview endpoint."""

from io import BytesIO

import psycopg
import pytest
import xlwt
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError, ProgrammingError

from backend.ingestion import preview
from backend.main import app
from backend.routes import inventory

URL = "/admin/imports/preview"
XLS_HEADERS = {"Content-Type": "application/vnd.ms-excel"}


def test_uploaded_workbook_returns_real_counts(monkeypatch):
    class EmptyCatalogSession:
        def __enter__(self):
            return self

        def __exit__(self, *_exc):
            return None

        def scalars(self, _statement):
            return []

    monkeypatch.setattr(preview, "SessionFactory", EmptyCatalogSession)
    workbook = xlwt.Workbook()
    sheet = workbook.add_sheet("Inventory")
    headers = ("procod", "prodes", "prouni", "propdv", "qtde", "loja")
    for index, heading in enumerate(headers):
        sheet.write(0, index, heading)
    for index, value in enumerate(("001", "Washer", "UN", 1.25, 0, "01")):
        sheet.write(1, index, value)
    contents = BytesIO()
    workbook.save(contents)

    with TestClient(app) as client:
        response = client.post(URL, content=contents.getvalue(), headers=XLS_HEADERS)

    assert response.status_code == 200
    assert response.json() == {
        "new": 1,
        "updated": 0,
        "missing": 0,
        "zero_quantity": 1,
        "negative_quantity": 0,
    }


def test_route_rejects_invalid_or_oversize_uploads(monkeypatch):
    with TestClient(app) as client:
        assert client.post(URL, json={}).status_code == 415
        response = client.post(URL, content=b"Not an XLS", headers=XLS_HEADERS)
        assert response.status_code == 422
        assert response.json() == {"detail": "The .xls workbook could not be read."}
        monkeypatch.setattr(inventory, "MAX_FILE_BYTES", 3)
        assert client.post(URL, content=b"over", headers=XLS_HEADERS).status_code == 413


@pytest.mark.parametrize(
    ("error", "status_code"),
    [
        (
            OperationalError(
                None, None, psycopg.OperationalError("connection refused")
            ),
            503,
        ),
        (
            ProgrammingError(
                None, None, psycopg.errors.UndefinedTable("missing table")
            ),
            500,
        ),
    ],
)
def test_route_distinguishes_unavailable_catalog_from_query_errors(
    monkeypatch, error, status_code
):
    def fail_preview(_contents):
        raise error

    monkeypatch.setattr(inventory, "preview_workbook", fail_preview)
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.post(URL, content=b"workbook", headers=XLS_HEADERS)

    assert response.status_code == status_code
    if status_code == 503:
        assert response.json() == {"detail": "The service is temporarily unavailable."}
