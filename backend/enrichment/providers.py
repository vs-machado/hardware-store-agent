"""Select one enrichment provider explicitly for the lifetime of the worker."""

import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from functools import partial

import httpx

from backend.codex_provider import chatgpt_environment, generate_json
from backend.enrichment.semantic import Suggestions, generate, instructions

_OPENROUTER = "https://openrouter.ai/api/v1/chat/completions"


def _codex(model: str, env: dict[str, str], evidence: dict) -> Suggestions:
    reply = generate_json(
        model,
        env,
        instructions(),
        evidence,
        Suggestions.model_json_schema(),
        timeout=110,
    )
    return Suggestions.model_validate_json(reply)


@contextmanager
def provider() -> Iterator[tuple[str, Callable[[dict], Suggestions]]]:
    """Fail before claiming jobs if the selected provider is not configured."""
    name = os.getenv("ENRICHMENT_PROVIDER", "codex").strip().lower()
    model = os.getenv("ENRICHMENT_CHAT_MODEL", "").strip()
    if name == "codex":
        env = chatgpt_environment()
        yield f"codex:{model or 'default'}", partial(_codex, model, env)
        return
    if name not in {"openrouter", "compatible"}:
        raise ValueError("Expected ENRICHMENT_PROVIDER=codex, openrouter or compatible")
    url = (
        _OPENROUTER
        if name == "openrouter"
        else os.getenv("ENRICHMENT_CHAT_URL", "").strip()
    )
    token = os.getenv("ENRICHMENT_CHAT_KEY", "").strip()
    if not model or not url or (name == "openrouter" and not token):
        raise ValueError(
            "Configure a chat model and the selected provider's URL or API key"
        )
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    with httpx.Client(headers=headers, timeout=60, trust_env=False) as client:
        yield f"{name}:{model}", partial(generate, client, url, model)
