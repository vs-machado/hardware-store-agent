"""Run background enrichment with Codex or a selected chat endpoint and local E5."""

import os
import signal
from pathlib import Path
from threading import Event

from backend.enrichment.encoder import MODEL, Encoder
from backend.enrichment.providers import provider
from backend.enrichment.semantic import run_once


def main() -> None:
    """Stop between jobs and keep the model loaded across polls."""
    stop = Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: stop.set())
    with provider() as (model, suggest):
        encoder = Encoder(Path(os.environ["E5_DIR"]))
        while not stop.is_set():
            if not run_once(f"{MODEL}+{model}", suggest, encoder):
                stop.wait(3)


if __name__ == "__main__":
    main()
