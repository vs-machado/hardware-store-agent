"""Run background enrichment with Codex or a selected chat endpoint and local E5."""

import hashlib
import os
import signal
from pathlib import Path
from threading import Event

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from backend.enrichment.providers import provider
from backend.enrichment.semantic import run_once

MODEL = "Xenova/multilingual-e5-small@761b726dd34fb83930e26aab4e9ac3899aa1fa78"
_FILES = {
    "model_quantized.onnx": "f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193",
    "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
}


class Encoder:
    """Load only the quantized E5 files used for the pilot."""

    def __init__(self, folder: Path):
        for name, digest in _FILES.items():
            if hashlib.sha256((folder / name).read_bytes()).hexdigest() != digest:
                raise ValueError(f"Unexpected E5 artifact: {name}")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        self.session = ort.InferenceSession(
            str(folder / "model_quantized.onnx"),
            options,
            providers=["CPUExecutionProvider"],
        )
        self.tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=512)

    def __call__(self, text: str) -> list[float]:
        """Mean-pool one unpadded passage and normalize its embedding."""
        encoded = self.tokenizer.encode(text)
        inputs = {
            name: np.array([values], dtype=np.int64)
            for name, values in (
                ("input_ids", encoded.ids),
                ("attention_mask", encoded.attention_mask),
                ("token_type_ids", encoded.type_ids),
            )
        }
        vector = self.session.run(None, inputs)[0][0].mean(axis=0)
        norm = np.linalg.norm(vector)
        if vector.shape != (384,) or not np.isfinite(norm) or norm == 0:
            raise ValueError("Invalid embedding")
        return (vector / norm).tolist()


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
