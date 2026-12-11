"""
AgriMind AI — Knowledge Library (document RAG)
Public API: the `knowledge_base` singleton (search, status, is_available), its label for
models_used, and LIBRARY_LABEL. Nothing is loaded at import: the index loads on first use and the
embedding model on the first search.
"""

import logging

from app.config import KNOWLEDGE_INDEX_DIR, RAG_EMBEDDING_MODEL, RAG_MIN_SCORE, RAG_TOP_K
from app.ml.knowledge_base.retriever import KnowledgeBase

LIBRARY_LABEL = f"AgriMind Knowledge Library ({RAG_EMBEDDING_MODEL.split('/')[-1]} + BM25)"

knowledge_base = KnowledgeBase(KNOWLEDGE_INDEX_DIR, RAG_EMBEDDING_MODEL, min_score=RAG_MIN_SCORE, top_k=RAG_TOP_K)


def startup_status_line() -> str:
    """One line for the server startup log."""
    s = knowledge_base.status()
    if s["state"] == "ready":
        return f"📚 Knowledge library: {s['chunks']} passages from {s['documents']} documents ({s['model']})"
    if s["state"] == "empty":
        return "ℹ️ Knowledge library: empty – run `python ml_training/build_knowledge_index.py` after adding documents"
    return f"⚠️ Knowledge library unavailable: {s['message']}"


def warm_up() -> None:
    """Load the embedding model now (one throwaway search) so the first farmer question does not pay the
    model-load time. Meant for a background thread at startup; never raises."""
    try:
        if knowledge_base.is_available():
            knowledge_base.search("wheat irrigation", apply_threshold=False)
    except Exception:  # a warm-up failure only means the first search loads the model
        logging.getLogger(__name__).exception("Knowledge library warm-up failed")


__all__ = ["knowledge_base", "KnowledgeBase", "LIBRARY_LABEL", "startup_status_line", "warm_up"]
