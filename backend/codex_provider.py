"""Run structured GPT requests through the store's Codex CLI login."""

import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory


def chatgpt_environment() -> dict[str, str]:
    """Use the store login with an isolated environment for the CLI."""
    home = Path(
        os.getenv("STORE_CODEX_HOME", Path.home() / ".hardware-store/codex")
    ).resolve()
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    env = {"PATH": os.environ["PATH"], "HOME": str(home), "CODEX_HOME": str(home)}
    status = subprocess.run(
        ["codex", "login", "status"],
        env=env,
        cwd=home,
        capture_output=True,
        encoding="utf-8",
        timeout=15,
    )
    if (
        status.returncode
        or "Logged in using ChatGPT" not in status.stdout + status.stderr
    ):
        raise RuntimeError("Sign in to ChatGPT with Codex in STORE_CODEX_HOME")
    return env


def generate_json(
    model: str,
    env: dict[str, str],
    prompt: str,
    data: dict,
    schema_json: dict,
    *,
    timeout: int,
) -> bytes:
    """Send bounded application input to Codex and read its structured reply."""
    with TemporaryDirectory() as work:
        schema = Path(work) / "schema.json"
        schema.write_text(json.dumps(schema_json), encoding="utf-8")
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
            timeout=timeout,
            check=True,
            input=prompt + "\n" + json.dumps(data, ensure_ascii=False),
            encoding="utf-8",
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return output.read_bytes()
