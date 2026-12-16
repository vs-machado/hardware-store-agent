"""Verify model boundaries and the lifecycle of asynchronous enrichment."""

import json
import os
from unittest.mock import Mock

import httpx
import psycopg
import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from backend.enrichment import semantic
from backend.services.feedback import record_feedback, review_feedback

_OUTPUT = dict(
    normalized_name="Trena",
    category="Medição",
    subcategory=None,
    synonyms=["metro retrátil"],
    applications=["Medir ambientes."],
    needs=["Saber a largura de um ambiente."],
)
_INPUT = {"description": "TRENA 5M", "reviewed": {"application": "Medir comprimentos."}}


def test_origin_is_assigned_outside_the_model():
    """Only the reviewed application can be published as documented."""
    payload = semantic.consolidate(_INPUT, semantic.Suggestions(**_OUTPUT))
    assert payload["applications"] == [
        {"text": "Medir comprimentos.", "origin": "documented"},
        {"text": "Medir ambientes.", "origin": "inferred"},
    ]
    assert "Saber a largura de um ambiente." in semantic.passage("TRENA 5M", payload)
    assert "Saber a largura de um ambiente." not in semantic.passage(
        "TRENA 5M", payload, include_needs=False
    )
    with pytest.raises(ValidationError):
        semantic.Suggestions(**_OUTPUT, origin="documented")
    for changes in (
        {"synonyms": ["metro 10m"]},
        {"applications": ["Compatível com tudo."]},
    ):
        with pytest.raises(ValueError):
            semantic.consolidate(_INPUT, semantic.Suggestions(**(_OUTPUT | changes)))


def test_endpoint_contract():
    """Accept a structured response without trusting arbitrary response keys."""

    def respond(request):
        body = json.loads(request.content)
        assert json.loads(body["messages"][1]["content"]) == _INPUT
        return httpx.Response(
            200, json={"choices": [{"message": {"content": json.dumps(_OUTPUT)}}]}
        )

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        assert (
            semantic.generate(
                client, "https://example.org/chat", "test", _INPUT
            ).model_dump()
            == _OUTPUT
        )


@pytest.fixture
def database(monkeypatch):
    """Share a rollback-only connection with the worker on a disposable DB."""
    dsn = os.getenv("TEST_POSTGRES_DSN")
    if not dsn:
        pytest.skip(
            "Set TEST_POSTGRES_DSN to a migrated disposable PostgreSQL database"
        )
    connect = psycopg.connect
    url = (
        make_url(dsn).set(drivername="postgresql").render_as_string(hide_password=False)
    )
    with connect(url) as db, db.transaction(force_rollback=True):

        class Session:
            def __init__(self, **kwargs):
                self.cursor = db.cursor(**kwargs)

            def __enter__(self):
                return self.cursor

            def __exit__(self, *args):
                self.cursor.close()

        monkeypatch.setattr(semantic.psycopg, "connect", Session)
        yield db


def test_job_lifecycle(database):
    """Do not claim during discovery or reprocess positive stock changes."""
    db = database
    db.execute(
        """insert into products(internal_code,original_description,price,quantity,active) values('semi','TRENA 5M',10,2,true)"""
    )
    generate = Mock(return_value=semantic.Suggestions(**_OUTPUT))
    encode = Mock(return_value=[0.1] * 1024)
    assert not semantic.run_once("demo", generate, encode)
    db.execute(
        "update enrichment_jobs set status='failed' where product_id=(select id from products where internal_code='semi')"
    )
    assert semantic.run_once("demo", generate, encode)
    assert db.execute(
        "select payload->'applications'->0->>'origin' from product_knowledge"
    ).fetchone() == ("inferred",)
    db.execute("update products set price=11,quantity=3 where internal_code='semi'")
    assert not semantic.run_once("demo", generate, encode)
    db.execute(
        """update products set enrichment_status='enriched',enrichment='{"application":"Medir comprimentos."}' where internal_code='semi'"""
    )
    assert semantic.run_once("demo", generate, encode)
    assert db.execute(
        "select payload->'applications'->0->>'origin' from product_knowledge"
    ).fetchone() == ("documented",)
    assert "price" not in generate.call_args.args[0]
    db.execute(
        "insert into knowledge_jobs(product_id) select id from products where internal_code='semi'"
    )
    assert semantic.run_once("demo", generate, encode)
    assert generate.call_count == 2
    db.execute("update products set enrichment='{}' where internal_code='semi'")

    def stale(_):
        db.execute("update products set active=false where internal_code='semi'")
        return semantic.Suggestions(**_OUTPUT)

    assert semantic.run_once("demo", stale, encode)
    assert not db.execute("select 1 from product_knowledge").fetchone()


def test_reviewed_vocabulary_only():
    """Keep disputes and retractions out of semantic facts and preserve history."""
    dsn = os.getenv("TEST_POSTGRES_DSN")
    if not dsn:
        pytest.skip(
            "Set TEST_POSTGRES_DSN to a migrated disposable PostgreSQL database"
        )
    engine = create_engine(dsn)
    with Session(engine) as session:
        seller, admin = session.scalars(
            text("""insert into users(username,password_hash,role)
            values ('seller','x','user'),('reviewer','x','admin') returning id""")
        )
        pid, identity = session.execute(
            text("""insert into products(internal_code,original_description,price,quantity,active)
            values ('feed','Fita',5,1,true) returning id,enrichment_input(original_description,gtin)""")
        ).one()
        args = dict(
            seller_id=seller,
            turn_id="turn1",
            product_id=pid,
            input_hash=identity,
            kind="synonym",
            observation="veda fresta",
        )
        fid = record_feedback(session, **args)
        assert fid and record_feedback(session, **args) is None
        assert (
            session.scalar(text("select status from current_product_feedback"))
            == "pending"
        )
        review = dict(
            feedback_id=fid,
            decision="corroborated",
            justification="Conferido no catálogo",
        )
        with pytest.raises(ValueError):
            review_feedback(session, reviewer_id=seller, **review)
        review_feedback(session, reviewer_id=admin, **review)
        assert (
            session.scalar(text("select status from current_product_feedback"))
            == "corroborated"
        )
        review_feedback(
            session,
            reviewer_id=admin,
            feedback_id=fid,
            decision="superseded",
            justification="Termo ambíguo",
        )
        assert (
            session.scalar(text("select status from current_product_feedback"))
            == "superseded"
        )
        assert session.scalar(text("select count(*) from feedback_reviews")) == 2
        session.execute(
            text("update products set original_description='Outro' where id=:id"),
            {"id": pid},
        )
        assert not session.scalar(text("select count(*) from current_product_feedback"))
