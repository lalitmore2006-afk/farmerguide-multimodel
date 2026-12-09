"""
AgriMind AI — Knowledge Library Retriever
Hybrid search over the index written by build_knowledge_index.py: cosine similarity on E5 embeddings
(cross-lingual) and pure-Python BM25 (exact terms such as pesticide names), fused with Reciprocal
Rank Fusion. Passages whose cosine similarity is below RAG_MIN_SCORE are never returned. The index
is loaded lazily under a lock and reloaded when manifest.json changes. No DB access.
"""

import json
import logging
import math
import threading
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from app.ml.knowledge_base.text import tokenize

logger = logging.getLogger("agrimind.knowledge_base")

RRF_K = 60
BM25_K1 = 1.5
BM25_B = 0.75
SEMANTIC_CANDIDATES = 50


class _Index:
    """Immutable loaded index: searches keep a reference, so a reload never changes it under them."""

    def __init__(self, manifest: Dict[str, Any], chunks: List[Dict[str, Any]], embeddings: np.ndarray):
        self.manifest = manifest
        self.chunks = chunks
        self.embeddings = embeddings
        self.doc_tokens = [Counter(tokenize(f"{c.get('title', '')} {c.get('text', '')}")) for c in chunks]
        self.doc_len = [sum(t.values()) for t in self.doc_tokens]
        self.avg_len = (sum(self.doc_len) / len(self.doc_len)) if self.doc_len else 0.0
        df: Counter = Counter()
        for t in self.doc_tokens:
            df.update(t.keys())
        n = len(chunks)
        self.idf = {term: math.log(1 + (n - f + 0.5) / (f + 0.5)) for term, f in df.items()}

    def bm25(self, query_tokens: List[str]) -> List[float]:
        scores = [0.0] * len(self.chunks)
        terms = [t for t in set(query_tokens) if t in self.idf]
        for i, tf in enumerate(self.doc_tokens):
            s = 0.0
            norm = BM25_K1 * (1 - BM25_B + BM25_B * self.doc_len[i] / (self.avg_len or 1.0))
            for term in terms:
                f = tf.get(term)
                if f:
                    s += self.idf[term] * f * (BM25_K1 + 1) / (f + norm)
            scores[i] = s
        return scores


class KnowledgeBase:
    def __init__(self, index_dir: Path, model_name: str, min_score: float, top_k: int, embedder: Any = None):
        self.index_dir = Path(index_dir)
        self.model_name = model_name
        self.min_score = min_score
        self.top_k = top_k
        self._embedder = embedder
        self._lock = threading.Lock()
        self._index: Optional[_Index] = None
        self._loaded_mtime: Optional[float] = None
        self._state = "not_loaded"
        self._message = ""

    # ─── Embedder ────────────────────────────────────────────────────────────

    @property
    def embedder(self) -> Any:
        if self._embedder is None:
            from app.ml.knowledge_base.embedder import E5Embedder

            self._embedder = E5Embedder(self.model_name)
        return self._embedder

    def _embedder_ready(self) -> bool:
        check = getattr(self.embedder, "available", None)
        return bool(check()) if callable(check) else True

    # ─── Loading ─────────────────────────────────────────────────────────────

    def _manifest_mtime(self) -> Optional[float]:
        try:
            return (self.index_dir / "manifest.json").stat().st_mtime
        except OSError:
            return None

    def _ensure_loaded(self) -> Optional[_Index]:
        mtime = self._manifest_mtime()
        if self._state != "not_loaded" and mtime == self._loaded_mtime:
            return self._index
        with self._lock:
            mtime = self._manifest_mtime()
            if self._state != "not_loaded" and mtime == self._loaded_mtime:
                return self._index
            self._index, self._state, self._message = self._load()
            self._loaded_mtime = mtime
            return self._index

    def _load(self):
        manifest_path = self.index_dir / "manifest.json"
        if not manifest_path.is_file():
            return None, "empty", "no index built yet"
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if manifest.get("model") != self.model_name:
                logger.warning("Knowledge index refused: built with %r, RAG_EMBEDDING_MODEL is %r",
                               manifest.get("model"), self.model_name)
                return None, "model_mismatch", (
                    f"index built with {manifest.get('model')!r} but RAG_EMBEDDING_MODEL is {self.model_name!r}; "
                    "rebuild the index")
            with open(self.index_dir / "chunks.jsonl", encoding="utf-8") as fh:
                chunks = [json.loads(line) for line in fh if line.strip()]
            embeddings = np.load(self.index_dir / "embeddings.npy").astype(np.float32, copy=False)
        except (OSError, ValueError) as ex:
            logger.warning("Knowledge index could not be read: %s", ex)
            return None, "error", "the index files could not be read; rebuild the index"
        if not chunks:
            return None, "empty", "the index has no passages"
        if embeddings.ndim != 2 or embeddings.shape[0] != len(chunks) or not np.isfinite(embeddings).all():
            return None, "error", "chunks and embeddings do not match; rebuild the index"
        return _Index(manifest, chunks, embeddings), "ready", ""

    # ─── Public API ──────────────────────────────────────────────────────────

    def status(self) -> Dict[str, Any]:
        """{state, chunks, documents, model, message}. state: ready | empty | model_mismatch | error | weights_missing."""
        index = self._ensure_loaded()
        state, message = self._state, self._message
        if state == "ready" and not self._embedder_ready():
            state, message = "weights_missing", "embedding model weights missing; run build_knowledge_index.py"
        return {
            "state": state,
            "chunks": len(index.chunks) if index else 0,
            "documents": len((index.manifest.get("documents") or {})) if index else 0,
            "model": self.model_name,
            "message": message,
        }

    def is_available(self) -> bool:
        """True only when the index is loaded, non-empty and searchable."""
        return self.status()["state"] == "ready"

    def search(self, query: str, k: Optional[int] = None, crop: Optional[str] = None,
               apply_threshold: bool = True) -> List[Dict[str, Any]]:
        """Top passages for the query (best first): chunk fields plus `score` (cosine) and `rrf`.
        Empty when the library is unavailable or no passage reaches RAG_MIN_SCORE."""
        index = self._ensure_loaded()
        query = " ".join(str(query or "").split())
        if index is None or not query or not self._embedder_ready():
            return []
        if crop and crop.casefold() not in query.casefold():
            query = f"{crop}: {query}"
        k = max(1, int(k or self.top_k))

        q = np.asarray(self.embedder.embed_queries([query]), dtype=np.float32).reshape(-1)
        if q.shape[0] != index.embeddings.shape[1]:
            logger.warning("Query embedding size %s does not match the index (%s)", q.shape, index.embeddings.shape)
            return []
        cosine = index.embeddings @ q
        floor = self.min_score if apply_threshold else -1.0
        if float(cosine.max()) < floor:
            return []

        semantic = [int(i) for i in np.argsort(-cosine)[:SEMANTIC_CANDIDATES]]
        bm25 = index.bm25(tokenize(query))
        lexical = sorted((i for i, s in enumerate(bm25) if s > 0), key=lambda i: -bm25[i])[:SEMANTIC_CANDIDATES]
        fused: Dict[int, float] = {}
        for ranking in (semantic, lexical):
            for rank, i in enumerate(ranking, start=1):
                fused[i] = fused.get(i, 0.0) + 1.0 / (RRF_K + rank)
        # A BM25 match alone is not enough: every returned passage must also be semantically close.
        ordered = sorted((i for i in fused if cosine[i] >= floor), key=lambda i: (-fused[i], -cosine[i]))
        out = []
        for i in ordered[:k]:
            hit = dict(index.chunks[i])
            hit["score"] = round(float(cosine[i]), 4)
            hit["rrf"] = round(fused[i], 6)
            out.append(hit)
        return out
