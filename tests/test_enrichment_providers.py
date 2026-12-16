"""Check provider selection, isolated authentication and structured outputs."""

import json
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import Mock

import httpx
import pytest

from backend import codex_provider
from backend.enrichment import providers

_RESULT = json.dumps(
    dict(
        normalized_name="Metro",
        category="Medição",
        subcategory=None,
        synonyms=["trena"],
        applications=[],
        needs=[],
    )
)


@pytest.fixture(autouse=True)
def settings(monkeypatch, tmp_path):
    """Avoid reading a developer's credentials."""
    for name in ("PROVIDER", "CHAT_URL", "CHAT_MODEL", "CHAT_KEY"):
        monkeypatch.delenv("ENRICHMENT_" + name, raising=False)
    monkeypatch.setenv("STORE_CODEX_HOME", str(tmp_path))


def test_codex_by_default(monkeypatch, tmp_path):
    """Pass untrusted evidence through stdin without forwarding worker secrets."""
    monkeypatch.setenv("ENRICHMENT_CHAT_KEY", "unused")

    def run(args, **kwargs):
        assert set(kwargs["env"]) == {"PATH", "CODEX_HOME", "HOME"}
        assert kwargs["env"]["CODEX_HOME"] == str(tmp_path)
        if args == ["codex", "login", "status"]:
            return CompletedProcess(args, 0, "", "Logged in using ChatGPT")
        assert args[:2] == ["codex", "exec"] and args[-1] == "-"
        assert "--model" not in args and "read-only" in args
        assert "trena" in kwargs["input"]
        assert (
            json.loads(Path(args[args.index("--output-schema") + 1]).read_text())[
                "additionalProperties"
            ]
            is False
        )
        Path(args[args.index("--output-last-message") + 1]).write_text(_RESULT)

    monkeypatch.setattr(codex_provider.subprocess, "run", run)
    with providers.provider() as (model, suggest):
        assert model == "codex:default"
        assert suggest({"description": "trena"}).normalized_name == "Metro"


def test_no_http_fallback(monkeypatch):
    """Refuse API-key login even if HTTP credentials are configured."""
    monkeypatch.setenv("ENRICHMENT_CHAT_KEY", "unused")
    monkeypatch.setenv("ENRICHMENT_CHAT_MODEL", "model")
    monkeypatch.setattr(
        codex_provider.subprocess,
        "run",
        Mock(return_value=CompletedProcess([], 0, "", "Logged in using an API key")),
    )
    with pytest.raises(RuntimeError, match="ChatGPT"), providers.provider():
        pytest.fail("Unauthenticated worker")


@pytest.mark.parametrize("name", ["openrouter", "compatible"])
def test_http_provider(monkeypatch, name):
    """Route the selected model and secret only to the selected provider."""
    monkeypatch.setenv("ENRICHMENT_PROVIDER", name)
    monkeypatch.setenv("ENRICHMENT_CHAT_URL", "https://example.org/chat")
    monkeypatch.setenv("ENRICHMENT_CHAT_MODEL", "org/model")
    monkeypatch.setenv("ENRICHMENT_CHAT_KEY", "test-token")

    def send(client, request, **kwargs):
        expected = (
            "https://openrouter.ai/api/v1/chat/completions"
            if name == "openrouter"
            else "https://example.org/chat"
        )
        assert str(request.url) == expected
        assert request.headers["Authorization"] == "Bearer test-token"
        assert json.loads(request.content)["model"] == "org/model"
        return httpx.Response(
            200, request=request, json={"choices": [{"message": {"content": _RESULT}}]}
        )

    monkeypatch.setattr(httpx.Client, "send", send)
    with providers.provider() as (model, suggest):
        assert model == name + ":org/model"
        assert suggest({}).synonyms == ["trena"]


@pytest.mark.parametrize("name", ["openrouter", "compatible", "unknown"])
def test_missing_configuration(monkeypatch, name):
    """Reject incomplete configuration before claiming a product."""
    monkeypatch.setenv("ENRICHMENT_PROVIDER", name)
    monkeypatch.setenv("ENRICHMENT_CHAT_MODEL", "model")
    with pytest.raises(ValueError), providers.provider():
        pytest.fail("Invalid settings")
