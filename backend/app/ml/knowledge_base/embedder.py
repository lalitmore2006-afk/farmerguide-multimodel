"""
AgriMind AI — Knowledge Library Embedder
Sentence embeddings with an E5-family model (default intfloat/multilingual-e5-small, MIT licence)
through the installed transformers/torch: "query: "/"passage: " prefixes, mean pooling over the
attention mask, L2-normalised float32. The weights live in app/ml/knowledge_base/weights/<model>/;
only the index builder downloads them (once), so the server never downloads during a request.

Any object with `name`, `embed_passages(texts)` and `embed_queries(texts)` returning an (n, d)
float32 array of unit vectors can stand in for it (the tests inject a deterministic fake).
"""

import logging
import threading
from pathlib import Path
from typing import List, Optional

import numpy as np

logger = logging.getLogger("agrimind.knowledge_base")

WEIGHTS_ROOT = Path(__file__).resolve().parent / "weights"
# Only what the fast tokenizer and the PyTorch model need: no sentencepiece model, ONNX or OpenVINO files.
DOWNLOAD_PATTERNS = ["config.json", "model.safetensors", "tokenizer.json", "tokenizer_config.json",
                     "special_tokens_map.json"]
MAX_TOKENS = 512
BATCH_SIZE = 16


def weights_dir_for(model_name: str) -> Path:
    return WEIGHTS_ROOT / model_name.rstrip("/").split("/")[-1]


def weights_complete(d: Path) -> bool:
    """The files the loader needs: config, safetensors weights and the fast tokenizer."""
    return (d / "config.json").is_file() and (d / "model.safetensors").is_file() and (d / "tokenizer.json").is_file()


def weights_present(model_name: str) -> bool:
    return weights_complete(weights_dir_for(model_name))


def download_weights(model_name: str) -> Path:
    """Download the model files from the Hugging Face Hub into the weights folder (build script only)."""
    from huggingface_hub import snapshot_download

    target = weights_dir_for(model_name)
    snapshot_download(model_name, local_dir=str(target), allow_patterns=DOWNLOAD_PATTERNS)
    return target


class E5Embedder:
    """Lazy-loading E5 embedder. Loading is guarded by a lock (sync endpoints run in a threadpool)."""

    def __init__(self, model_name: str, weights_dir: Optional[Path] = None):
        self.name = model_name
        self.weights_dir = Path(weights_dir) if weights_dir else weights_dir_for(model_name)
        self._lock = threading.Lock()
        self._tokenizer = None
        self._model = None

    def available(self) -> bool:
        return weights_complete(self.weights_dir)

    def _load(self) -> None:
        if self._model is not None:
            return
        with self._lock:
            if self._model is not None:
                return
            if not self.available():
                raise FileNotFoundError(
                    f"Embedding model weights not found in {self.weights_dir}. "
                    "Run `python ml_training/build_knowledge_index.py` once to download them.")
            from transformers import AutoModel, AutoTokenizer

            tokenizer = AutoTokenizer.from_pretrained(str(self.weights_dir), local_files_only=True)
            # safetensors only: a pickle-based .bin file in the folder is never loaded.
            model = AutoModel.from_pretrained(str(self.weights_dir), local_files_only=True, use_safetensors=True)
            model.eval()
            self._tokenizer = tokenizer
            self._model = model
            logger.info("Loaded embedding model %s from %s", self.name, self.weights_dir)

    def _embed(self, texts: List[str], prefix: str) -> np.ndarray:
        import torch

        self._load()
        rows: List[np.ndarray] = []
        for start in range(0, len(texts), BATCH_SIZE):
            batch = [prefix + t for t in texts[start:start + BATCH_SIZE]]
            enc = self._tokenizer(batch, padding=True, truncation=True, max_length=MAX_TOKENS, return_tensors="pt")
            with torch.inference_mode():
                hidden = self._model(**enc).last_hidden_state
            mask = enc["attention_mask"].unsqueeze(-1).to(hidden.dtype)
            pooled = (hidden * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1e-9)
            pooled = torch.nn.functional.normalize(pooled, p=2, dim=1)
            rows.append(pooled.cpu().numpy().astype(np.float32))
        if not rows:
            return np.zeros((0, 0), dtype=np.float32)
        return np.vstack(rows)

    def embed_passages(self, texts: List[str]) -> np.ndarray:
        return self._embed(list(texts), "passage: ")

    def embed_queries(self, texts: List[str]) -> np.ndarray:
        return self._embed(list(texts), "query: ")
