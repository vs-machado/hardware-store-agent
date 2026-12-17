"""Exercise inventory confirmation against a disposable PostgreSQL database."""

from datetime import datetime
from decimal import Decimal
from io import BytesIO
from os import getenv
from unittest.mock import AsyncMock
from zoneinfo import ZoneInfo

import pytest
import xlwt
from argon2 import PasswordHasher
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import sessionmaker

from backend import db
from backend.enrichment import worker
from backend.enrichment.extraction import extract
from backend.enrichment.jobs import claim, finish
from backend.ingestion.inventory_xls import parse_inventory_xls
from backend.ingestion.preview import build_import_preview
from backend.main import app
from backend.models.import_run import ImportRun
from backend.models.product import Product
from backend.models.user import User
from backend.scraping.crawl import CrawlResult
from backend.scraping.search import SearchResult
from backend.services import auth, inventory

_PASSWORD = "synthetic-password"
_PAGE = CrawlResult("https://example.org/nut", "Nut", "# Nut M6\nMaterial: Aço")
_ADMIN = ("test-admin", _PASSWORD)
_PREVIEW_URL = "/admin/imports/preview?filename=synthetic.xls"
_XLS_HEADERS = {"Content-Type": "application/vnd.ms-excel"}


@pytest.fixture
def database(monkeypatch, tmp_path):
    dsn = getenv("TEST_POSTGRES_DSN")
    if not dsn:
        pytest.skip(
            "Set TEST_POSTGRES_DSN to a migrated disposable PostgreSQL database"
        )
    engine = create_engine(dsn)
    try:
        with engine.connect() as connection:
            transaction = connection.begin()
            factory = sessionmaker(
                bind=connection, join_transaction_mode="create_savepoint"
            )
            monkeypatch.setattr(inventory, "SessionFactory", factory)
            monkeypatch.setattr(auth, "SessionFactory", factory)
            monkeypatch.setattr(db, "SessionFactory", factory)
            monkeypatch.setenv("IMPORT_UPLOAD_DIR", str(tmp_path))
            password_hash = PasswordHasher().hash(_PASSWORD)
            with factory.begin() as session:
                session.add_all(
                    [
                        User(
                            username=_ADMIN[0],
                            password_hash=password_hash,
                            role="admin",
                        ),
                        User(
                            username="test-user",
                            password_hash=password_hash,
                            role="user",
                        ),
                        User(
                            username="other-admin",
                            password_hash=password_hash,
                            role="admin",
                        ),
                    ]
                )
                for code in ("001", "002", "003"):
                    session.add(
                        Product(
                            internal_code=code,
                            original_description="Washer",
                            unit="UN",
                            price=2,
                            quantity=4,
                            active=True,
                        )
                    )
            try:
                yield factory, tmp_path
            finally:
                transaction.rollback()
    finally:
        engine.dispose()


def _workbook(gtin=None):
    workbook = xlwt.Workbook()
    sheet = workbook.add_sheet("Inventory")
    rows = (
        ("procod", "prodes", "prouni", "propdv", "qtde", "loja"),
        ("001", "Washer", "UN", 2, 0, "01"),
        ("002", "Washer", "UN", 2, -1, "01"),
        ("004", "Bolt", "UN", 3, 5, "01"),
    )
    for row_index, row in enumerate(rows):
        for col_index, value in enumerate(row):
            sheet.write(row_index, col_index, value)
    if gtin is not None:
        sheet.write(0, 6, "gtin")
        sheet.write(3, 6, gtin)
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


def _preview(client):
    response = client.post(
        _PREVIEW_URL, headers=_XLS_HEADERS, content=_workbook(), auth=_ADMIN
    )
    assert response.status_code == 200, response.text
    return response.json()["import_run_id"]


def test_snapshot_requires_admin_and_confirmation_then_applies_once(database):
    factory, uploads = database
    with TestClient(app) as client:
        catalog_url = "/admin/inventory"
        assert client.get(catalog_url).status_code == 401
        assert client.get(catalog_url, auth=("test-user", _PASSWORD)).status_code == 403
        assert client.post(_PREVIEW_URL).status_code == 401
        assert (
            client.post(_PREVIEW_URL, auth=("test-user", _PASSWORD)).status_code == 403
        )
        run_id = _preview(client)
        before = client.get(catalog_url, auth=_ADMIN).json()
        assert before["snapshot_date"] is None
        assert [item["code"] for item in before["items"]] == ["001", "002", "003"]
        status_url = f"/admin/imports/{run_id}"
        apply_url = f"{status_url}/apply"
        assert (
            client.get(status_url, auth=("other-admin", _PASSWORD)).status_code == 404
        )
        assert client.get(status_url, auth=_ADMIN).json()["status"] == "ready"
        assert (
            client.post(apply_url, json={"confirmed": False}, auth=_ADMIN).status_code
            == 409
        )
        first = client.post(apply_url, json={"confirmed": True}, auth=_ADMIN)
        assert first.status_code == 200, first.text
        assert first.json()["status"] == "applied"
        assert (
            client.post(apply_url, json={"confirmed": True}, auth=_ADMIN).json()
            == first.json()
        )
        catalog = client.get(catalog_url, auth=_ADMIN)
        assert catalog.status_code == 200
        assert catalog.headers["Cache-Control"] == "no-store"
        payload = catalog.json()
        finished_at = datetime.fromisoformat(
            first.json()["finished_at"].replace("Z", "+00:00")
        )
        assert (
            payload["snapshot_date"]
            == finished_at.astimezone(ZoneInfo("America/Sao_Paulo")).date().isoformat()
        )
        assert [item["code"] for item in payload["items"]] == [
            "001",
            "002",
            "003",
            "004",
        ]
        assert {
            item["code"]: Decimal(item["quantity"]) for item in payload["items"]
        } == {"001": 0, "002": -1, "003": 0, "004": 5}
        assert Decimal(payload["items"][-1]["price"]) == 3
    with factory() as session:
        assert {
            p.internal_code: p.active for p in session.scalars(select(Product))
        } == {
            "001": False,
            "002": False,
            "003": False,
            "004": True,
        }
    assert not list(uploads.iterdir())
    with factory() as session:
        assert session.execute(text("SELECT status FROM enrichment_jobs")).all() == [
            ("queued",)
        ]


def test_catalog_changes_reject_stale_preview(database):
    factory, _uploads = database
    with TestClient(app) as client:
        run_id = _preview(client)
        with factory.begin() as session:
            session.scalar(
                select(Product).where(Product.internal_code == "003")
            ).price = 9
        response = client.post(
            f"/admin/imports/{run_id}/apply", json={"confirmed": True}, auth=_ADMIN
        )
    assert response.status_code == 409
    with factory() as session:
        assert (
            session.scalar(select(Product).where(Product.internal_code == "004"))
            is None
        )


def test_failed_apply_rolls_back_flushed_catalog_changes(database, monkeypatch):
    factory, uploads = database
    update_products = inventory._update_products

    def fail_after_update(session, rows, products):
        update_products(session, rows, products)
        session.flush()
        raise RuntimeError("simulated write failure")

    monkeypatch.setattr(inventory, "_update_products", fail_after_update)
    with TestClient(app, raise_server_exceptions=False) as client:
        run_id = _preview(client)
        response = client.post(
            f"/admin/imports/{run_id}/apply", json={"confirmed": True}, auth=_ADMIN
        )
    assert response.status_code == 500
    with factory() as session:
        assert len(list(session.scalars(select(Product)))) == 3
        assert all(product.active for product in session.scalars(select(Product)))
        assert session.get(ImportRun, run_id).status == "ready"
        assert session.scalar(text("SELECT count(*) FROM enrichment_jobs")) == 3
    assert len(list(uploads.iterdir())) == 1


def test_worker_rejects_stale_results_and_preserves_price_only_work(
    database, monkeypatch
):
    factory, _ = database
    monkeypatch.setattr(worker, "SessionFactory", factory)
    hit = SearchResult(_PAGE.url, _PAGE.title, "Aço")
    monkeypatch.setattr(worker, "search", AsyncMock(side_effect=[[], [hit]] * 3))
    monkeypatch.setattr(worker, "crawl", AsyncMock(return_value=_PAGE))
    with factory.begin() as session:
        old = claim(session)
        session.execute(text("UPDATE products SET original_description = 'Nut'"))
        assert not finish(
            session,
            old,
            queries=["Washer"],
            candidate=extract(_PAGE, identity="uncertain"),
        )
        session.execute(text("UPDATE products SET gtin = '4006381333931'"))
    assert all(worker.run_once() for _ in range(3))
    with factory.begin() as session:
        session.execute(text("UPDATE products SET price = 5, quantity = 2"))
        rows = session.execute(
            text("SELECT status, queries, candidate->>'markdown' FROM enrichment_jobs")
        )
        assert session.scalar(text("SELECT search_results FROM enrichment_jobs")) == [
            {"url": _PAGE.url, "title": _PAGE.title, "snippet": "Aço"}
        ]
        assert rows.all() == [("ready", ["4006381333931", "Nut"], _PAGE.markdown)] * 3
        assert (
            session.scalar(
                text("""
            SELECT count(*) FROM enrichment_jobs j JOIN products p ON p.id = j.product_id
            WHERE j.candidate #>> '{attributes,material,value}' = 'Aço'
              AND p.enrichment_status = 'pending' AND p.enrichment = '{}'::jsonb
        """)
            )
            == 3
        )
        session.execute(text("UPDATE products SET active = false"))
        assert claim(session) is None
        session.execute(text("UPDATE products SET active = true"))
        assert claim(session) is not None


def test_reclaim_and_retry_limit(database):
    factory, _ = database
    with factory.begin() as session:
        session.execute(
            text("UPDATE products SET active = false WHERE internal_code != '001'")
        )
        first = claim(session)
        assert claim(session) is None
        session.execute(text("UPDATE enrichment_jobs SET lease_until = now()"))
        second = claim(session)
        assert not finish(
            session,
            first,
            queries=["late"],
            candidate=extract(_PAGE, identity="uncertain"),
        )
        assert finish(session, second, error="TimeoutError")
        assert claim(session) is None
        session.execute(text("UPDATE enrichment_jobs SET next_attempt_at = now()"))
        assert finish(session, claim(session), error="TimeoutError")
        assert session.scalar(text("SELECT status FROM enrichment_jobs")) == "failed"


def test_gtin_import_requeues_and_invalidates_stale_knowledge(database):
    factory, _ = database
    with factory.begin() as session:
        rows = parse_inventory_xls(_workbook("04006381333931"))
        inventory._update_products(session, rows, inventory._catalog(session))
        session.flush()
        old = claim(session)
        assert old.gtin == "04006381333931"
        assert worker.prepare_queries(old) == ["04006381333931", "Bolt"]
        product = session.scalar(select(Product).where(Product.internal_code == "004"))
        product.enrichment = {"brand": "old"}
        product.enrichment_status = "enriched"
        catalog = inventory._catalog(session)
        assert (
            build_import_preview(parse_inventory_xls(_workbook()), catalog).updated == 0
        )
        changed = parse_inventory_xls(_workbook("7894900011517"))
        assert build_import_preview(changed, catalog).updated == 1
        inventory._update_products(session, changed, catalog)
        session.flush()
        assert product.enrichment == {} and product.enrichment_status == "pending"
        new = claim(session)
        assert new.id != old.id and new.gtin == "7894900011517"


def test_failed_discovery_retains_ranked_hits_until_next_attempt(database, monkeypatch):
    factory, _ = database
    monkeypatch.setattr(worker, "SessionFactory", factory)
    hits = [
        SearchResult(f"https://example.org/{i}", str(i), "Trecho") for i in range(6)
    ]
    search = AsyncMock(side_effect=[hits[:2], hits[1:], [], []])
    crawl = AsyncMock(side_effect=TimeoutError)
    monkeypatch.setattr(worker, "search", search)
    monkeypatch.setattr(worker, "crawl", crawl)
    with factory.begin() as session:
        session.execute(
            text("UPDATE products SET active = false WHERE internal_code != '001'")
        )
        session.execute(text("UPDATE products SET gtin = '4006381333931' WHERE active"))
    assert worker.run_once()
    assert crawl.await_count == 3
    results = text("SELECT search_results FROM enrichment_jobs")
    with factory.begin() as session:
        assert session.scalar(results) == [
            {"url": hit.url, "title": hit.title, "snippet": hit.snippet}
            for hit in hits[:5]
        ]
        session.execute(text("UPDATE enrichment_jobs SET next_attempt_at = now()"))
    assert worker.run_once()
    with factory() as session:
        assert session.scalar(results) == []


def test_admin_enrichment_snapshot(database, monkeypatch):
    factory, _ = database
    monkeypatch.setattr(db, "SessionFactory", factory)
    with factory.begin() as session:
        for identity in ("confirmed", "uncertain"):
            assert finish(
                session,
                claim(session),
                queries=["Nut"],
                candidate=extract(_PAGE, identity=identity),
            )
        session.execute(
            text(
                "UPDATE enrichment_jobs SET status='failed', error='TimeoutError' WHERE status='queued'"
            )
        )
        session.execute(
            text("""
            INSERT INTO products (internal_code, original_description, price, quantity, active)
            VALUES ('004', 'Bolt', 1, 1, true), ('005', 'Hidden', 1, 0, false)
        """)
        )
        session.execute(
            text("UPDATE enrichment_jobs SET error='Transient' WHERE status='queued'")
        )

    url = "/admin/enrichment"
    with TestClient(app) as client:
        assert client.get(url).status_code == 401
        assert client.get(url, auth=("test-user", _PASSWORD)).status_code == 403
        response = client.get(url, auth=_ADMIN)
        assert response.status_code == 200
        data = response.json()
        assert data["counts"] == dict(confirmed=1, candidate=1, failed=1, pending=1)
        items = data["items"]
        assert [item["code"] for item in items] == ["001", "002", "003", "004"]
        assert [item["status"] for item in items] == [
            "confirmed",
            "candidate",
            "failed",
            "pending",
        ]
        assert items[0]["source"] == _PAGE.url
        assert items[1]["excerpt"] == _PAGE.markdown
        assert items[2]["error"] == "TimeoutError"
        assert items[3]["error"] is None
        with factory.begin() as session:
            session.execute(text("UPDATE products SET active=false"))
        assert client.get(url, auth=_ADMIN).json() == {
            "items": [],
            "counts": dict(confirmed=0, candidate=0, failed=0, pending=0),
        }
