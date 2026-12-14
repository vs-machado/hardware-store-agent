"""Select one enrichment provider explicitly for the lifetime of the worker."""

import json
import os
import subprocess
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx

from backend.enrichment.semantic import Suggestions, generate, instructions

_OPENROUTER = "https://openrouter.ai/api/v1/chat/completions"


def _codex_env() -> dict[str, str]:
    home = Path(
        os.getenv("STORE_CODEX_HOME", Path.home() / ".hardware-store/codex")
    ).resolve()
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    return {"PATH": os.environ["PATH"], "HOME": str(home), "CODEX_HOME": str(home)}


def _codex(model: str, env: dict[str, str], evidence: dict) -> Suggestions:
    with TemporaryDirectory() as work:
        schema = Path(work) / "schema.json"
        schema.write_text(json.dumps(Suggestions.model_json_schema()), encoding="utf-8")
        output = Path(work) / "answer.json"
        args = [
            "codex",
            "exec",
            "--ignore-user-config",
            "--ephemeral",
            "--skip-git-repo-check",
            "--sandbox",
            "read-only",
            "--disable",
            "shell_tool",
            "--disable",
            "multi_agent",
            "-c",
            'web_search="disabled"',
            "-c",
            'forced_login_method="chatgpt"',
            "--output-schema",
            str(schema),
            "--output-last-message",
            str(output),
        ]
        if model:
            args.extend(["--model", model])
        subprocess.run(
            [*args, "-"],
            cwd=work,
            env=env,
            timeout=110,
            check=True,
            input=instructions() + "\n" + json.dumps(evidence, ensure_ascii=False),
            encoding="utf-8",
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return Suggestions.model_validate_json(output.read_bytes())


@contextmanager
def provider() -> Iterator[tuple[str, Callable[[dict], Suggestions]]]:
    """Fail before claiming jobs if the selected provider is not configured."""
    name = os.getenv("ENRICHMENT_PROVIDER", "codex").strip().lower()
    model = os.getenv("ENRICHMENT_CHAT_MODEL", "").strip()
    if name == "codex":
        env = _codex_env()
        status = subprocess.run(
            ["codex", "login", "status"],
            env=env,
            cwd=env["CODEX_HOME"],
            capture_output=True,
            encoding="utf-8",
            timeout=15,
        )
        if (
            status.returncode
            or "Logged in using ChatGPT" not in status.stdout + status.stderr
        ):
            raise RuntimeError(
                "Sign in to ChatGPT with Codex in STORE_CODEX_HOME before starting enrichment"
            )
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
