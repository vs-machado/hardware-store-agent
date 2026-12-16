"""Encode E5-large queries and product passages with the same pinned model."""

import hashlib
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

MODEL = "Xenova/multilingual-e5-large@00fc3aeb3dbb95842de2ac1961d33c6319acf57b"
_FILES = {
    "model_quantized.onnx": "0a8d65db9a36f810ba5da15249f13145fcdc7890e6656f1fd38cd8b7c4db1fca",
    "tokenizer.json": "62c24cdc13d4c9952d63718d6c9fa4c287974249e16b7ade6d5a85e7bbb75626",
}


class Encoder:
    """Verify the pinned E5-large artifacts before loading the runtime."""

    def __init__(self, folder: Path):
        for name, digest in _FILES.items():
            checksum = hashlib.sha256()
            with (folder / name).open("rb") as artifact:
                for chunk in iter(lambda: artifact.read(1024 * 1024), b""):
                    checksum.update(chunk)
            if checksum.hexdigest() != digest:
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
        names = {item.name for item in self.session.get_inputs()}
        inputs = {
            name: np.array([values], dtype=np.int64)
            for name, values in (
                ("input_ids", encoded.ids),
                ("attention_mask", encoded.attention_mask),
                ("token_type_ids", encoded.type_ids),
            )
            if name in names
        }
        vector = self.session.run(None, inputs)[0][0].mean(axis=0)
        norm = np.linalg.norm(vector)
        if vector.shape != (1024,) or not np.isfinite(norm) or norm == 0:
            raise ValueError("Invalid embedding")
        return (vector / norm).tolist()
