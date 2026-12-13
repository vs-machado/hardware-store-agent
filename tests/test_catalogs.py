"""Exercise administrator-only PDF uploads and page publication."""

import os
from hashlib import sha256

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from backend.main import app
from backend.routes import catalogs as routes
from backend.routes.auth import require_admin
from backend.services import catalogs

_URL = "/admin/catalogs"
_PARAMS = {
    "brand": " Atlas ",
    "edition": "2025",
    "source_url": "https://example.org/catalog.pdf",
}
_HEADERS = {"Content-Type": "application/pdf"}


def _document():
    # One text page followed by an empty page, with explicit PDF cross references.
    stream = b"BT /F1 12 Tf 10 100 Td (Atlas 1534P) Tj ET"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Count 2 /Kids [3 0 R 4 0 R] /MediaBox [0 0 200 200] >>",
        b"<< /Type /Page /Parent 2 0 R /Contents 5 0 R /Resources << /Font << /F1 6 0 R >> >> >>",
        b"<< /Type /Page /Parent 2 0 R >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    data = b"%PDF-1.4\n"
    xref = b"xref\n0 7\n0000000000 65535 f \n"
    for n, obj in enumerate(objects, 1):
        xref += b"%010d 00000 n \n" % len(data)
        data += b"%d 0 obj\n" % n + obj + b"\nendobj\n"
    return (
        data
        + xref
        + b"trailer\n<< /Size 7 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % len(data)
    )


def test_requires_admin():
    with TestClient(app) as client:
        assert client.get(_URL).status_code == 401
        assert (
            client.post(
                _URL, params=_PARAMS, headers=_HEADERS, content=_document()
            ).status_code
            == 401
        )
        assert client.get(_URL + "/1/pages/1").status_code == 401


@pytest.fixture
def admin_client(monkeypatch, tmp_path):
    """Use an isolated staging directory and override only authentication."""
    monkeypatch.setenv("CATALOG_UPLOAD_DIR", str(tmp_path))
    monkeypatch.setitem(app.dependency_overrides, require_admin, lambda: 1)
    with TestClient(app) as client:
        yield client


def test_rejects_invalid_uploads(admin_client, monkeypatch, tmp_path):
    def post(body, params=_PARAMS, headers=_HEADERS):
        return admin_client.post(
            _URL, params=params, headers=headers, content=body
        ).status_code

    assert post(b"", headers={}) == 415
    assert post(b"") == 422
    assert post(b"invalid PDF") == 422
    assert post(_document(), {**_PARAMS, "brand": "  "}) == 422
    assert (
        post(_document(), {**_PARAMS, "source_url": "https://user:secret@example.org/"})
        == 422
    )
    monkeypatch.setattr(routes, "_MAX_BYTES", 20)
    assert post(_document()) == 413
    assert not list(tmp_path.iterdir())


def test_cleanup_on_database_failure(admin_client, monkeypatch, tmp_path):
    def fail(*args):
        raise RuntimeError("registration failed")

    monkeypatch.setattr(catalogs, "register", fail)
    with pytest.raises(RuntimeError, match="registration failed"):
        admin_client.post(_URL, params=_PARAMS, headers=_HEADERS, content=_document())
    assert not list(tmp_path.iterdir())


def test_catalog_lifecycle(admin_client, monkeypatch, tmp_path):
    dsn = os.getenv("TEST_POSTGRES_DSN")
    if not dsn:
        pytest.skip(
            "Set TEST_POSTGRES_DSN to a migrated disposable PostgreSQL database"
        )
    engine = create_engine(dsn)
    with engine.connect() as conn:
        tx = conn.begin()
        factory = sessionmaker(bind=conn, join_transaction_mode="create_savepoint")
        monkeypatch.setattr(catalogs, "SessionFactory", factory)
        uid = conn.scalar(
            text(
                "INSERT INTO users(username,password_hash,role) VALUES ('catalog-test','unused','admin') RETURNING id"
            )
        )
        monkeypatch.setitem(app.dependency_overrides, require_admin, lambda: uid)

        def upload(data, **kwargs):
            response = admin_client.post(
                _URL, params={**_PARAMS, **kwargs}, headers=_HEADERS, content=data
            )
            assert response.status_code == 202
            return response.json()

        data = _document()
        first = upload(data)
        assert first["status"] == "pending"
        assert first["sha256"] == sha256(data).hexdigest()
        assert upload(data, brand="atlas", edition="duplicate") == first
        assert len(list(tmp_path.iterdir())) == 1
        path = f"{_URL}/{first['id']}"
        assert admin_client.get(path + "/pages/1").status_code == 404
        assert catalogs.process_catalog()
        ready = admin_client.get(path).json()
        assert ready["status"] == "ready"
        assert (ready["page_count"], ready["pages_without_text"]) == (2, 1)
        assert upload(data) == ready
        assert admin_client.get(path + "/pages/1").json() == {
            "page_number": 1,
            "content": "Atlas 1534P",
        }
        assert admin_client.get(path + "/pages/2").json()["content"] == ""
        assert admin_client.get(path + "/pages/3").status_code == 404
        broken = upload(b"%PDF-corrupt")
        assert catalogs.process_catalog()
        assert admin_client.get(_URL).json()[0] == {**broken, "status": "failed"}
        assert not catalogs.process_catalog()
        tx.rollback()
    engine.dispose()
