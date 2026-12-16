"""Exercise the chat contract, ranking and stock recheck."""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from backend.main import app
from backend.routes import chat as chat_route
from backend.routes.auth import require_user
from backend.routes.chat import ChatUnavailable
from backend.services import chat


def test_chat_contract(monkeypatch):
    """Protect inventory and match the UI's error and decimal formats."""
    client = TestClient(app)
    assert client.post("/api/chat", json={"question": "Trena?"}).status_code == 401
    monkeypatch.setitem(app.dependency_overrides, require_user, lambda: (1, "user"))

    def respond(request):
        assert request.question == "Trena?"
        return chat.ChatResponse(
            action="show",
            answer="Opção disponível.",
            products=[
                chat.ChatProduct(
                    code="0001", name="Trena", price="29.90", quantity="2", unit=None
                )
            ],
        )

    monkeypatch.setattr(chat_route, "answer", respond)
    assert client.post("/api/chat", json={"question": "   "}).status_code == 422
    response = client.post("/api/chat", json={"question": " Trena? "})
    assert response.json()["products"] == [
        {
            "code": "0001",
            "name": "Trena",
            "price": "29.90",
            "quantity": "2",
            "unit": None,
        }
    ]
    assert response.headers["cache-control"] == "no-store"

    def unavailable(_):
        raise ChatUnavailable()

    monkeypatch.setattr(chat_route, "answer", unavailable)
    assert client.post("/api/chat", json={"question": "Trena?"}).status_code == 503


def test_fusion():
    """Give a candidate present in both channels the combined vote."""
    rows = [
        dict(id=1, name="Nível", payload={}, code="1", gtin=None, distance=0.1),
        dict(id=2, name="Trena 5 m", payload={}, code="2", gtin=None, distance=0.2),
        dict(id=3, name="Trena laser", payload={}, code="3", gtin=None, distance=None),
        dict(id=4, name="Torneira", payload={}, code="4", gtin=None, distance=None),
    ]
    assert [row["id"] for row in chat._rank(rows, "Trena")] == [2, 1, 3]


@pytest.mark.skipif(
    not os.getenv("TEST_POSTGRES_DSN"), reason="Requires disposable PostgreSQL"
)
def test_counter_stock_recheck(monkeypatch):
    """Search mixed vector generations and suppress a product sold during generation."""
    engine = create_engine(os.environ["TEST_POSTGRES_DSN"])
    factory = sessionmaker(engine)
    monkeypatch.setattr(chat, "SessionFactory", factory)
    query = [1.0] + [0.0] * 1023
    monkeypatch.setattr(chat, "_encoder", lambda: ("test", lambda _: query))
    with factory.begin() as session:
        for code, dims in [("rag-1", 1024), ("rag-2", 384), ("rag-3", 1024)]:
            pid = session.scalar(
                text("""
                INSERT INTO products(internal_code,original_description,price,quantity,active)
                VALUES (:code, 'Trena 5 m', 29.9, 1, true) RETURNING id
            """),
                {"code": code},
            )
            vec = [1.0] + [0.0] * (dims - 1)
            session.execute(
                text("""
                INSERT INTO product_knowledge(product_id,input_hash,content_hash,payload,embedding,model)
                SELECT id,enrichment_input(original_description,gtin),'test','{}',
                       CAST(:vec AS vector), :model FROM products WHERE id=:pid
            """),
                {
                    "pid": pid,
                    "vec": str(vec),
                    "model": "test+fake" if dims == 1024 else "legacy",
                },
            )

    def decide(_, candidates):
        assert len(candidates) == 3
        assert (
            next(row for row in candidates if row["code"] == "rag-2")["distance"]
            is None
        )
        with factory.begin() as session:
            session.execute(
                text(
                    "UPDATE products SET quantity=0,active=false WHERE internal_code='rag-1'"
                )
            )
        return chat.Decision(
            action="show",
            missing=None,
            products=[
                chat.Selection(id=row["id"], evidence="erp") for row in candidates
            ],
        )

    monkeypatch.setattr(chat, "_decide", decide)
    try:
        response = chat.answer(chat.ChatRequest(question="Trena de 5 m"))
        assert {p.code for p in response.products} == {"rag-2", "rag-3"}
    finally:
        with factory.begin() as session:
            session.execute(
                text("DELETE FROM products WHERE internal_code LIKE 'rag-%'")
            )
        engine.dispose()


def test_counter_uses_codex_with_reviewed_evidence(monkeypatch):
    """Give Codex the actual candidates and permit a grounded multi-item decision."""
    monkeypatch.delenv("CHAT_PROVIDER", raising=False)
    monkeypatch.setenv("CHAT_URL", "https://example.org/chat")
    monkeypatch.setenv("CHAT_MODEL", "gpt-test")
    monkeypatch.setattr(chat, "chatgpt_environment", lambda: {"PATH": "/bin"})
    rows = [
        {
            "id": i,
            "code": str(i),
            "gtin": None,
            "name": "Trena",
            "reviewed": {"application": "Medição"},
        }
        for i in range(1, 3)
    ]

    def generate(model, env, prompt, data, schema, *, timeout):
        assert model == "gpt-test"
        assert env == {"PATH": "/bin"}
        assert data["question"] == "O que uso para medir?"
        assert [c["application"] for c in data["candidates"]] == ["Medição", "Medição"]
        assert schema["properties"]["products"]["maxItems"] == 5
        return b'{"action":"show","products":[{"id":1,"evidence":"application"},{"id":2,"evidence":"application"}],"missing":null}'

    monkeypatch.setattr(chat, "generate_json", generate)
    decision = chat._decide(chat.ChatRequest(question="O que uso para medir?"), rows)
    assert [product.id for product in decision.products] == [1, 2]
