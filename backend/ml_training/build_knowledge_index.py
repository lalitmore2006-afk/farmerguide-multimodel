"""
AgriMind AI — Build the Knowledge Library Index
Reads the documents listed in data/knowledge/sources.json and writes data/knowledge_index/
(chunks.jsonl, embeddings.npy, manifest.json). Incremental: files whose SHA-256 is unchanged
keep their embeddings. On the first run it downloads the embedding model (about 470 MB, free,
MIT licence) into app/ml/knowledge_base/weights/; later runs and the server work offline.

Run from backend/ with the venv active:
    python ml_training/build_knowledge_index.py
    python ml_training/build_knowledge_index.py --docs-dir other/docs --index-dir other/index
The running server picks up the new index on its next library search (no restart needed).
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # import `app` from backend/

from app.config import KNOWLEDGE_DOCS_DIR, KNOWLEDGE_INDEX_DIR, RAG_EMBEDDING_MODEL
from app.ml.knowledge_base.embedder import E5Embedder, download_weights, weights_dir_for
from app.ml.knowledge_base.ingest import CHUNK_OVERLAP, CHUNK_WORDS, build_index


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Build AgriMind's document library index.")
    parser.add_argument("--docs-dir", type=Path, default=KNOWLEDGE_DOCS_DIR)
    parser.add_argument("--index-dir", type=Path, default=KNOWLEDGE_INDEX_DIR)
    parser.add_argument("--chunk-words", type=int, default=CHUNK_WORDS)
    parser.add_argument("--overlap", type=int, default=CHUNK_OVERLAP)
    parser.add_argument("--no-download", action="store_true",
                        help="Fail instead of downloading the embedding model if it is missing.")
    args = parser.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles: Devanagari file names and titles
    except (AttributeError, ValueError):
        pass

    embedder = E5Embedder(RAG_EMBEDDING_MODEL)
    if not embedder.available():
        if args.no_download:
            print(f"Embedding model weights not found in {weights_dir_for(RAG_EMBEDDING_MODEL)}.")
            return 1
        print(f"Downloading {RAG_EMBEDDING_MODEL} (about 470 MB, once) to {weights_dir_for(RAG_EMBEDDING_MODEL)} ...")
        download_weights(RAG_EMBEDDING_MODEL)

    print(f"Documents: {args.docs_dir}\nIndex:     {args.index_dir}\nModel:     {RAG_EMBEDDING_MODEL}")
    report = build_index(args.docs_dir, args.index_dir, embedder, chunk_words=args.chunk_words, overlap=args.overlap)
    print(f"\nDone: {report['chunks']} passages from {report['documents']} document(s). "
          f"Embedded {len(report['indexed'])}, reused {len(report['reused'])}, "
          f"skipped {len(report['skipped'])}, flagged {len(report['flagged'])}.")
    for name, reason in report["flagged"]:
        print(f"  FLAGGED {name}: {reason}")
    for name, reason in report["skipped"]:
        print(f"  SKIPPED {name}: {reason}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
