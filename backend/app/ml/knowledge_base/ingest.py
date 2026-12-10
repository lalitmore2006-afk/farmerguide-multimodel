"""
AgriMind AI — Knowledge Library Index Builder
Reads the documents listed in sources.json (PDF via pypdf, .txt, .md), checks Hindi/Marathi text
for legacy-font garbage, chunks it per page and embeds the chunks. Writes chunks.jsonl,
embeddings.npy and manifest.json to the index folder; embeddings of files whose SHA-256, model
and chunking parameters are unchanged are reused. Used by ml_training/build_knowledge_index.py.
"""

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

from app.ml.knowledge_base.text import chunk_pages, devanagari_ratio, normalize_text

# ─── Settings ────────────────────────────────────────────────────────────────

FORMAT_VERSION = 1
# Bumped whenever check_text gains a rule: an unchanged file indexed under older checks is re-read and
# re-checked once (its embeddings are still reused if it passes).
CHECKS_VERSION = 2
CHUNK_WORDS = 200
CHUNK_OVERLAP = 40
# Pages with fewer words give no passage: they are running headers, page numbers or figure captions (measured
# 2026-12-10: 59 such passages in 14 government documents, ~300 header-only scanned pages in ICAR Rabi 2021-22),
# which carry no advice but could still be retrieved and cited.
MIN_PAGE_WORDS = 15
SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}
LANGUAGES = {"en", "hi", "mr"}
# Hindi/Marathi files whose letters are less than this share Devanagari are treated as legacy-font garbage.
MIN_DEVANAGARI_RATIO = 0.5
# Some malformed PDFs make pypdf return a neighbouring page's text (measured 2026-12-10: the ICAR Kharif
# Agro-Advisories 2025 PDF repeated 152 of its 306 substantial pages, so half its text was lost and citations were
# wrong). A file is refused when at least this many substantial pages, and this share of them, repeat the
# previous page word for word. A substantial page has at least REPEAT_MIN_WORDS words.
REPEAT_MIN_PAGES = 3
REPEAT_MAX_SHARE = 0.10
REPEAT_MIN_WORDS = 30
# Ingestion limits (a huge or hostile PDF must not exhaust memory or time): larger files are skipped.
MAX_FILE_BYTES = 50 * 1024 * 1024
MAX_PDF_PAGES = 1000
# Files in the documents folder that are never documents.
RESERVED_FILES = {"sources.json", "sources.example.json", "readme.md"}
SOURCES_FILE = "sources.json"
_TEXT_FIELDS = {"title": 300, "publisher": 200, "url": 500, "licence_note": 300}


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# ─── sources.json ────────────────────────────────────────────────────────────

def load_sources(docs_dir: Path, warn: Callable[[str], None]) -> Dict[str, Dict[str, Any]]:
    """{file name: provenance} from sources.json. Invalid entries are skipped with a warning."""
    path = docs_dir / SOURCES_FILE
    if not path.is_file():
        warn(f"{path} not found: no document can be indexed (copy sources.example.json to start).")
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as ex:
        warn(f"{path} is not valid JSON ({ex}); no document indexed.")
        return {}
    if isinstance(data, dict):
        data = data.get("documents", [])
    if not isinstance(data, list):
        warn(f"{path} must be a JSON list of entries; no document indexed.")
        return {}
    out: Dict[str, Dict[str, Any]] = {}
    for idx, entry in enumerate(data, start=1):
        if not isinstance(entry, dict):
            warn(f"sources.json entry {idx} is not an object; skipped.")
            continue
        name = str(entry.get("file") or "").strip()
        # A plain file name inside the documents folder: no paths, so an entry cannot point elsewhere.
        if not name or name != Path(name).name or name in (".", ".."):
            warn(f"sources.json entry {idx}: 'file' must be a file name in {docs_dir.name}/ (got {name!r}); skipped.")
            continue
        clean: Dict[str, Any] = {"file": name}
        missing = False
        for field, cap in _TEXT_FIELDS.items():
            value = " ".join(str(entry.get(field) or "").split())[:cap]
            if field in ("title", "publisher") and not value:
                warn(f"sources.json entry for {name}: '{field}' is required; skipped.")
                missing = True
                break
            clean[field] = value
        if missing:
            continue
        lang = str(entry.get("language") or "").strip().lower()
        if lang not in LANGUAGES:
            warn(f"sources.json entry for {name}: 'language' must be one of en, hi, mr (got {lang!r}); skipped.")
            continue
        clean["language"] = lang
        if name in out:
            warn(f"sources.json lists {name} twice; the first entry is used.")
            continue
        out[name] = clean
    return out


# ─── Reading Documents ───────────────────────────────────────────────────────

class DocumentTooLarge(ValueError):
    """A document over the ingestion limits."""


def read_pages(path: Path) -> List[Tuple[Optional[int], str]]:
    """[(page number or None, text)]. PDF pages are 1-based; a .txt/.md file is one page unless it contains
    form-feed page breaks (as pdftotext writes), which are numbered from 1."""
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        if len(reader.pages) > MAX_PDF_PAGES:
            raise DocumentTooLarge(f"{len(reader.pages)} pages (limit {MAX_PDF_PAGES})")
        return [(i, normalize_text(page.extract_text() or "")) for i, page in enumerate(reader.pages, start=1)]
    raw = path.read_text(encoding="utf-8-sig", errors="replace")
    parts = raw.split("\f")
    if len(parts) == 1:
        return [(None, normalize_text(raw))]
    if not parts[-1].strip():
        parts.pop()  # pdftotext ends every page, the last one included, with a form feed
    return [(i, normalize_text(part)) for i, part in enumerate(parts, start=1)]


def check_text(pages: List[Tuple[Optional[int], str]], language: str) -> Optional[str]:
    """A reason to skip the file, or None. Empty text means a scanned PDF (OCR is out of scope)."""
    text = " ".join(t for _, t in pages)
    if len(text.split()) < 5:
        return "no extractable text (a scanned PDF needs OCR first; supply a text-based PDF or .txt)"
    if language in ("hi", "mr"):
        ratio = devanagari_ratio(text)
        if ratio < MIN_DEVANAGARI_RATIO:
            return (f"only {ratio:.0%} of its letters are Devanagari: probably a legacy (non-Unicode) font that "
                    "extracts as garbage. Supply Unicode text (.txt) or an OCR'd PDF instead")
    substantial = [t for _, t in pages if len(t.split()) >= REPEAT_MIN_WORDS]
    repeats = sum(1 for prev, cur in zip(pages, pages[1:], strict=False)
                  if len(cur[1].split()) >= REPEAT_MIN_WORDS and cur[1] == prev[1])
    if repeats >= REPEAT_MIN_PAGES and repeats >= REPEAT_MAX_SHARE * len(substantial):
        return (f"{repeats} of {len(substantial)} pages repeat the previous page's text: the PDF's page structure "
                "is read incorrectly, so text would be lost and page citations would be wrong. Convert it to text "
                "with page breaks (e.g. pdftotext -enc UTF-8 file.pdf file.txt) and list the .txt instead")
    return None


# ─── Building the Index ──────────────────────────────────────────────────────

def _read_existing(index_dir: Path) -> Tuple[Dict[str, Any], List[Dict[str, Any]], Optional[np.ndarray]]:
    try:
        manifest = json.loads((index_dir / "manifest.json").read_text(encoding="utf-8"))
        with open(index_dir / "chunks.jsonl", encoding="utf-8") as fh:
            chunks = [json.loads(line) for line in fh if line.strip()]
        emb = np.load(index_dir / "embeddings.npy")
        if emb.shape[0] != len(chunks):
            return {}, [], None
        return manifest, chunks, emb
    except (OSError, ValueError):
        return {}, [], None


def _atomic_write(path: Path, writer: Callable[[Any], None], mode: str = "w") -> None:
    tmp = path.with_name(path.name + ".tmp")
    if "b" in mode:
        with open(tmp, mode) as fh:
            writer(fh)
    else:
        with open(tmp, mode, encoding="utf-8", newline="\n") as fh:
            writer(fh)
    os.replace(tmp, path)


def build_index(
    docs_dir: Path,
    index_dir: Path,
    embedder: Any,
    chunk_words: int = CHUNK_WORDS,
    overlap: int = CHUNK_OVERLAP,
    log: Callable[[str], None] = print,
    min_page_words: int = MIN_PAGE_WORDS,
) -> Dict[str, Any]:
    """Build or incrementally update the index. Returns a report:
    {documents, chunks, indexed: [files], reused: [files], skipped: [(file, reason)], flagged: [(file, reason)]}."""
    docs_dir = Path(docs_dir)
    index_dir = Path(index_dir)
    warnings: List[str] = []

    def warn(msg: str) -> None:
        warnings.append(msg)
        log(f"WARNING: {msg}")

    report: Dict[str, Any] = {"indexed": [], "reused": [], "skipped": [], "flagged": [], "warnings": warnings}
    sources = load_sources(docs_dir, warn) if docs_dir.is_dir() else {}
    if not docs_dir.is_dir():
        warn(f"Documents folder {docs_dir} does not exist.")

    # Document files present but not listed: skipped, so every citation has recorded provenance.
    if docs_dir.is_dir():
        for path in sorted(docs_dir.iterdir()):
            if (path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
                    and path.name.lower() not in RESERVED_FILES and path.name not in sources):
                warn(f"{path.name} has no entry in sources.json; skipped (add title, publisher and language).")
                report["skipped"].append((path.name, "no sources.json entry"))

    # Any change here changes which passages a file gives, so an index built with other params is re-embedded.
    params = {"chunk_words": chunk_words, "chunk_overlap": overlap, "min_page_words": min_page_words}
    old_manifest, old_chunks, old_emb = _read_existing(index_dir)
    reusable = (old_emb is not None and old_manifest.get("model") == embedder.name
                and old_manifest.get("params") == params)
    old_docs = old_manifest.get("documents", {}) if reusable else {}
    recheck = old_manifest.get("checks_version") != CHECKS_VERSION
    old_rows: Dict[str, List[int]] = {}
    if reusable:
        for i, c in enumerate(old_chunks):
            old_rows.setdefault(c.get("source"), []).append(i)

    chunks: List[Dict[str, Any]] = []
    blocks: List[np.ndarray] = []
    documents: Dict[str, Dict[str, Any]] = {}
    for name, meta in sorted(sources.items()):
        path = docs_dir / name
        if not path.is_file():
            warn(f"{name} is listed in sources.json but the file is missing; skipped.")
            report["skipped"].append((name, "file missing"))
            continue
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            warn(f"{name}: unsupported file type (use PDF, .txt or .md); skipped.")
            report["skipped"].append((name, "unsupported type"))
            continue
        size = path.stat().st_size
        if size > MAX_FILE_BYTES:
            warn(f"{name}: {size / 1048576:.1f} MB is over the {MAX_FILE_BYTES / 1048576:.0f} MB limit; skipped.")
            report["skipped"].append((name, "too large"))
            continue
        digest = file_sha256(path)
        meta_fields = {k: meta[k] for k in ("title", "publisher", "language", "url", "licence_note")}

        prev = old_docs.get(name)
        if prev and prev.get("sha256") == digest and name in old_rows:
            page_count = prev.get("pages")
            if recheck:
                # Same handling as a first read below; reusing the rows unchecked would record them as checked.
                try:
                    pages = read_pages(path)
                except DocumentTooLarge as ex:
                    warn(f"{name}: {ex}; skipped.")
                    report["skipped"].append((name, "too large"))
                    continue
                except Exception as ex:  # noqa: BLE001 — a corrupt PDF must not stop the other files
                    warn(f"{name}: could not be read ({type(ex).__name__}: {ex}); skipped.")
                    report["skipped"].append((name, "unreadable"))
                    continue
                problem = check_text(pages, meta["language"])
                if problem:
                    warn(f"{name}: {problem}; skipped.")
                    report["flagged"].append((name, problem))
                    continue
                page_count = len(pages)
            rows = old_rows[name]
            for i in rows:
                c = dict(old_chunks[i])
                c.update({k: meta_fields[k] for k in ("title", "publisher", "language", "url")})
                chunks.append(c)
            blocks.append(old_emb[rows])
            documents[name] = {**meta_fields, "sha256": digest, "pages": page_count, "chunks": len(rows)}
            report["reused"].append(name)
            continue

        try:
            pages = read_pages(path)
        except DocumentTooLarge as ex:
            warn(f"{name}: {ex}; skipped.")
            report["skipped"].append((name, "too large"))
            continue
        except Exception as ex:  # noqa: BLE001 — a corrupt PDF must not stop the other files
            warn(f"{name}: could not be read ({type(ex).__name__}: {ex}); skipped.")
            report["skipped"].append((name, "unreadable"))
            continue
        problem = check_text(pages, meta["language"])
        if problem:
            warn(f"{name}: {problem}; skipped.")
            report["flagged"].append((name, problem))
            continue
        doc_chunks = chunk_pages(pages, chunk_words, overlap, min_page_words)
        if not doc_chunks:
            warn(f"{name}: no text chunks; skipped.")
            report["skipped"].append((name, "empty"))
            continue
        vectors = np.asarray(embedder.embed_passages([c["text"] for c in doc_chunks]), dtype=np.float32)
        if vectors.shape[0] != len(doc_chunks) or not np.isfinite(vectors).all():
            raise RuntimeError(f"The embedder returned invalid vectors for {name}.")
        for c in doc_chunks:
            chunks.append({"source": name, "title": meta["title"], "publisher": meta["publisher"],
                           "page": c["page"], "language": meta["language"], "url": meta["url"], "text": c["text"]})
        blocks.append(vectors)
        documents[name] = {**meta_fields, "sha256": digest, "pages": len(pages), "chunks": len(doc_chunks)}
        report["indexed"].append(name)
        log(f"Indexed {name}: {len(pages)} page(s), {len(doc_chunks)} chunk(s).")

    dims = {b.shape[1] for b in blocks if b.size}
    if len(dims) > 1:
        raise RuntimeError(f"Embedding sizes differ between documents ({sorted(dims)}); rebuild from scratch.")
    embeddings = np.vstack(blocks).astype(np.float32) if blocks else np.zeros((0, 0), dtype=np.float32)
    for i, c in enumerate(chunks):
        c["id"] = i

    index_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "format_version": FORMAT_VERSION,
        "checks_version": CHECKS_VERSION,
        "model": embedder.name,
        "embedding_dim": int(embeddings.shape[1]) if embeddings.ndim == 2 else 0,
        "params": params,
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "chunk_count": len(chunks),
        "documents": documents,
    }
    # Embeddings and chunks first, manifest last: the retriever reloads when the manifest changes.
    _atomic_write(index_dir / "embeddings.npy", lambda fh: np.save(fh, embeddings), mode="wb")
    _atomic_write(index_dir / "chunks.jsonl",
                  lambda fh: fh.writelines(json.dumps(c, ensure_ascii=False) + "\n" for c in chunks))
    _atomic_write(index_dir / "manifest.json", lambda fh: json.dump(manifest, fh, ensure_ascii=False, indent=2))
    report["documents"] = len(documents)
    report["chunks"] = len(chunks)
    return report
