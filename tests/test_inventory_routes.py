"""Exercise XLS uploads through the preview endpoint."""

from io import BytesIO

import psycopg
import pytest
import xlwt
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError, ProgrammingError

from backend.ingestion.inventory_xls import parse_inventory_xls
from backend.main import app
from backend.routes import inventory
from backend.routes.auth import require_admin
from backend.schemas.inventory import ImportCounts, ImportPreview

URL = "/admin/imports/preview?filename=inventory.xls"
XLS_HEADERS = {"Content-Type": "application/vnd.ms-excel"}


@pytest.fixture(autouse=True)
def admin_dependency(monkeypatch):
    monkeypatch.setitem(app.dependency_overrides, require_admin, lambda: 1)


def test_uploaded_workbook_returns_real_counts(monkeypatch):
    def fake_create(contents, filename, user_id):
        rows = parse_inventory_xls(contents)
        assert (filename, user_id) == ("inventory.xls", 1)
        return ImportPreview(
            import_run_id=5,
            counts=ImportCounts(
                new=len(rows),
                updated=0,
                missing=0,
                zero_quantity=1,
                negative_quantity=0,
            ),
        )

    monkeypatch.setattr(inventory, "create_import", fake_create)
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
        "import_run_id": 5,
        "counts": {
            "new": 1,
            "updated": 0,
            "missing": 0,
            "zero_quantity": 1,
            "negative_quantity": 0,
        },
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
    def fail_preview(*_args):
        raise error

    monkeypatch.setattr(inventory, "create_import", fail_preview)
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.post(URL, content=b"workbook", headers=XLS_HEADERS)

    assert response.status_code == status_code
    if status_code == 503:
        assert response.json() == {"detail": "The service is temporarily unavailable."}
