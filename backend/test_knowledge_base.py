"""
AgriMind AI — Document Library (RAG) Test Suite
Validates:
1. Text handling: NFC normalisation, the BM25 tokenizer keeps Devanagari words whole, chunk overlap and
   page metadata (form-feed .txt pages and real PDF pages through pypdf).
2. Building and searching an index over English and Hindi fixture texts in tmp_path: the relevant passage
   ranks first, an unrelated query returns nothing, a model mismatch is refused, a file without a
   sources.json entry is skipped, garbled (legacy-font) Hindi is flagged, and an unchanged file reuses
   its embeddings on rebuild.
3. The chat agent with a mocked LLM: search_knowledge_base is offered only when the library is ready,
   cited [K1] gets AgriMind's Sources list, a fabricated [K9] is removed, and the banned-chemical
   guardrail still runs after the citation step.
4. The deterministic (no-LLM) path shows verbatim library excerpts with sources.
5. Optional: the real multilingual-e5-small model (skipped unless its weights are already downloaded).

No network: a deterministic fake embedder is injected, LLM HTTP is mocked with patch("httpx.Client.post")
and the provider list is pinned, as in test_chat_agent.py. testing_env points the app's library at an
empty throwaway folder. Run from backend/ with the venv active:
    python -m pytest test_knowledge_base.py -v
"""

import hashlib
import itertools
import os
import json
import re
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest

import testing_env  # noqa: F401  (must precede app imports: throwaway DB, no LLM keys, empty library)
from app.ml.knowledge_base import LIBRARY_LABEL
from app.ml.knowledge_base.embedder import weights_present, E5Embedder
from app.ml.knowledge_base.ingest import MIN_PAGE_WORDS, build_index, check_text, read_pages
from app.ml.knowledge_base.retriever import KnowledgeBase
from app.ml.knowledge_base.text import chunk_pages, chunk_words, normalize_text, tokenize
from app.ml.llm_provider import OpenAIProvider, GeminiProvider
from app.ml.orchestrator import agent_tools
from app.ml.orchestrator import thinking_engine as te

FAKE_MODEL = "fake/hash-embedder"
OPENAI_KEY = "sk-test-FAKE-openai-key-0123456789abcdef"
OPENAI_MODEL = "gpt-6-luna"

WHEAT_RUST = (
    "Yellow rust of wheat shows yellow powdery stripes of pustules on wheat leaves in cool humid weather. "
    "Grow resistant wheat varieties, avoid late sowing and monitor the wheat crop from January. "
    "Do not use monocrotophos; it is banned. Report yellow rust to the agriculture officer."
)
ONION_STORAGE = (
    "Onion bulbs for storage are harvested when half of the onion tops have fallen. Cure the onion bulbs in "
    "shade, cut the tops leaving a short neck and store onion in ventilated structures with bottom ventilation."
)
HINDI_IRRIGATION = (
    "गेहूं की फसल में पहली सिंचाई बुवाई के बाद ताजमूल अवस्था पर करें। गेहूं में सिंचाई का समय मिट्टी "
    "और मौसम पर निर्भर करता है। गेहूं के खेत में पानी जमा न होने दें।"
)
# Kruti Dev style text: what a Hindi PDF in a legacy font extracts as.
GARBLED_HINDI = "xsgwa dh Qly esa igyh flapkbZ cqokbZ ds ckn rktewy voLFkk ij djsaA xsgwa esa flapkbZ dk le;"


# ─── Fakes & Fixtures ────────────────────────────────────────────────────────

class FakeEmbedder:
    """Deterministic bag-of-words embedder: each token is hashed into one of 512 dimensions (no model)."""

    name = FAKE_MODEL
    dim = 512

    def __init__(self):
        self.passage_calls = 0
        self.passages_embedded = 0

    def _vec(self, text):
        v = np.zeros(self.dim, dtype=np.float32)
        for tok in tokenize(text):
            v[int(hashlib.sha256(tok.encode("utf-8")).hexdigest(), 16) % self.dim] += 1.0
        n = np.linalg.norm(v)
        return v / n if n else v

    def embed_passages(self, texts):
        self.passage_calls += 1
        self.passages_embedded += len(texts)
        return np.vstack([self._vec(t) for t in texts]).astype(np.float32)

    def embed_queries(self, texts):
        return np.vstack([self._vec(t) for t in texts]).astype(np.float32)


def write_docs(docs_dir: Path, files: dict, sources: list) -> None:
    docs_dir.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        if isinstance(content, bytes):
            (docs_dir / name).write_bytes(content)
        else:
            (docs_dir / name).write_text(content, encoding="utf-8")
    (docs_dir / "sources.json").write_text(json.dumps(sources, ensure_ascii=False), encoding="utf-8")


def source(file, title, language="en", publisher="Test Publisher"):
    return {"file": file, "title": title, "publisher": publisher, "language": language,
            "url": "https://example.org/doc", "licence_note": "test fixture"}


def make_pdf(pages):
    """A minimal valid PDF with one Helvetica text line per page (Latin text only)."""
    objects = []
    n_pages = len(pages)
    page_ids = [4 + 2 * i for i in range(n_pages)]
    objects.append("<< /Type /Catalog /Pages 2 0 R >>")
    objects.append(f"<< /Type /Pages /Kids [{' '.join(f'{p} 0 R' for p in page_ids)}] /Count {n_pages} >>")
    objects.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    for i, text in enumerate(pages):
        safe = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        stream = f"BT /F1 10 Tf 40 760 Td ({safe}) Tj ET"
        objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> "
                       f"/Contents {page_ids[i] + 1} 0 R >>")
        objects.append(f"<< /Length {len(stream.encode('latin-1'))} >>\nstream\n{stream}\nendstream")
    out = b"%PDF-1.4\n"
    offsets = []
    for num, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{num} 0 obj\n{body}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("latin-1")
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode("latin-1")
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("latin-1")
    return out


@pytest.fixture
def library(tmp_path):
    """An index over two English documents and one Hindi document, built with the fake embedder."""
    docs, index = tmp_path / "docs", tmp_path / "index"
    write_docs(docs, {"wheat_rust.txt": WHEAT_RUST, "onion.txt": ONION_STORAGE, "gehu.txt": HINDI_IRRIGATION},
               [source("wheat_rust.txt", "Wheat Rust Advisory"), source("onion.txt", "Onion Storage Guide"),
                source("gehu.txt", "गेहूं सिंचाई मार्गदर्शिका", language="hi")])
    embedder = FakeEmbedder()
    report = build_index(docs, index, embedder, log=lambda _m: None)
    kb = KnowledgeBase(index, FAKE_MODEL, min_score=0.2, top_k=3, embedder=embedder)
    return kb, report, docs, index, embedder


@contextmanager
def using_library(kb):
    with patch.object(agent_tools, "knowledge_base", kb):
        yield


# ─── 1. Text Handling ────────────────────────────────────────────────────────

def test_normalize_text_applies_nfc_and_drops_control_characters():
    decomposed = "café­  text\x00"
    assert normalize_text(decomposed) == "café text"
    assert tokenize("café") == tokenize("café") == ["café"]


def test_tokenizer_keeps_devanagari_words_whole_and_splits_on_danda():
    tokens = tokenize("गेहूं में पीला रतुआ। क्या करें? Mancozeb-75% WP")
    assert tokens == ["गेहूं", "में", "पीला", "रतुआ", "क्या", "करें", "mancozeb", "75", "wp"]
    # The reason \w+ is not used: Python's re splits Devanagari words at vowel signs.
    assert re.findall(r"\w+", "गेहूं") != ["गेहूं"]


def test_chunks_overlap_and_cover_every_word():
    words = [f"w{i}" for i in range(500)]
    chunks = chunk_words(words, 200, 40)
    assert [c[0] for c in chunks] == ["w0", "w160", "w320"]
    for a, b in zip(chunks, chunks[1:], strict=False):
        assert a[-40:] == b[:40]
    assert chunks[-1][-1] == "w499"
    assert chunk_words(["a", "b"], 200, 40) == [["a", "b"]]
    with pytest.raises(ValueError):
        chunk_words(words, 40, 40)


def test_chunks_keep_page_numbers_from_txt_page_breaks_and_pdf(tmp_path):
    txt = tmp_path / "paged.txt"
    txt.write_text("first page words here\fsecond page words here", encoding="utf-8")
    pages = read_pages(txt)
    assert [p for p, _ in pages] == [1, 2]
    chunks = chunk_pages(pages, 200, 40)
    assert [(c["page"], c["text"]) for c in chunks] == [(1, "first page words here"), (2, "second page words here")]
    # pdftotext output ends with a form feed after the last page: no phantom extra page.
    txt.write_text("first page words here\fsecond page words here\f", encoding="utf-8")
    assert [p for p, _ in read_pages(txt)] == [1, 2]
    txt.write_text("only page words here\f", encoding="utf-8")  # a one-page pdftotext file keeps "p. 1"
    assert read_pages(txt) == [(1, "only page words here")]

    # A page under the minimum length (running header, page number, caption) gives no passage.
    header_only = [(1, "ICAR RABI AgRo-AdvIsoRy foR fARmeRs 17"), (2, " ".join(["word"] * MIN_PAGE_WORDS))]
    assert [c["page"] for c in chunk_pages(header_only, 200, 40, MIN_PAGE_WORDS)] == [2]

    pdf = tmp_path / "two_pages.pdf"
    pdf.write_bytes(make_pdf(["Yellow rust appears as stripes on wheat leaves.", "Store onions in ventilated sheds."]))
    pdf_pages = read_pages(pdf)
    assert [p for p, _ in pdf_pages] == [1, 2]
    assert "Yellow rust" in pdf_pages[0][1] and "ventilated" in pdf_pages[1][1]


# ─── 2. Build & Search ───────────────────────────────────────────────────────

def test_build_writes_index_with_provenance(library):
    kb, report, _docs, index, _emb = library
    assert sorted(report["indexed"]) == ["gehu.txt", "onion.txt", "wheat_rust.txt"]
    manifest = json.loads((index / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["model"] == FAKE_MODEL and manifest["params"] == {"chunk_words": 200, "chunk_overlap": 40,
                                                                      "min_page_words": MIN_PAGE_WORDS}
    assert set(manifest["documents"]) == {"gehu.txt", "onion.txt", "wheat_rust.txt"}
    assert all(len(d["sha256"]) == 64 for d in manifest["documents"].values())
    emb = np.load(index / "embeddings.npy")
    assert emb.dtype == np.float32 and emb.shape == (3, FakeEmbedder.dim)
    assert np.allclose(np.linalg.norm(emb, axis=1), 1.0, atol=1e-5)
    status = kb.status()
    assert status["state"] == "ready" and status["chunks"] == 3 and status["documents"] == 3


def test_relevant_passage_ranks_first_in_english_and_hindi(library):
    kb = library[0]
    hits = kb.search("yellow rust on wheat leaves")
    assert hits and hits[0]["source"] == "wheat_rust.txt"
    assert {"title", "publisher", "page", "language", "text", "score"} <= set(hits[0])
    assert hits[0]["title"] == "Wheat Rust Advisory"
    hindi = kb.search("गेहूं में सिंचाई कब करें")
    assert hindi and hindi[0]["source"] == "gehu.txt" and hindi[0]["language"] == "hi"


def test_unrelated_query_returns_nothing(library):
    kb = library[0]
    assert kb.search("cricket match score yesterday") == []
    assert kb.search("") == []


def test_model_mismatch_is_refused(library):
    _kb, _report, _docs, index, embedder = library
    other = KnowledgeBase(index, "intfloat/some-other-model", min_score=0.2, top_k=3, embedder=embedder)
    assert other.status()["state"] == "model_mismatch"
    assert not other.is_available()
    assert other.search("yellow rust on wheat") == []


def test_missing_index_is_empty_not_an_error(tmp_path):
    kb = KnowledgeBase(tmp_path / "nothing", FAKE_MODEL, min_score=0.2, top_k=3, embedder=FakeEmbedder())
    assert kb.status()["state"] == "empty"
    assert kb.search("yellow rust") == []


def test_file_without_sources_entry_is_skipped(tmp_path):
    docs = tmp_path / "docs"
    write_docs(docs, {"listed.txt": WHEAT_RUST, "unlisted.txt": ONION_STORAGE}, [source("listed.txt", "Listed")])
    (docs / "README.md").write_text("# not a document", encoding="utf-8")
    report = build_index(docs, tmp_path / "index", FakeEmbedder(), log=lambda _m: None)
    assert report["indexed"] == ["listed.txt"]
    assert ("unlisted.txt", "no sources.json entry") in report["skipped"]
    assert not any(name == "README.md" for name, _ in report["skipped"])


def test_invalid_sources_entries_are_skipped(tmp_path):
    docs = tmp_path / "docs"
    write_docs(docs, {"a.txt": WHEAT_RUST}, [
        {"file": "../outside.txt", "title": "T", "publisher": "P", "language": "en"},
        {"file": "a.txt", "title": "", "publisher": "P", "language": "en"},
    ])
    report = build_index(docs, tmp_path / "index", FakeEmbedder(), log=lambda _m: None)
    assert report["indexed"] == [] and report["chunks"] == 0
    assert ("a.txt", "no sources.json entry") in report["skipped"]


def test_garbled_hindi_is_flagged_and_skipped(tmp_path):
    docs = tmp_path / "docs"
    write_docs(docs, {"legacy.txt": GARBLED_HINDI, "legacy.pdf": make_pdf([GARBLED_HINDI]), "ok.txt": HINDI_IRRIGATION},
               [source("legacy.txt", "Legacy", language="hi"), source("legacy.pdf", "Legacy PDF", language="mr"),
                source("ok.txt", "OK", language="hi")])
    report = build_index(docs, tmp_path / "index", FakeEmbedder(), log=lambda _m: None)
    assert report["indexed"] == ["ok.txt"]
    flagged = dict(report["flagged"])
    assert set(flagged) == {"legacy.txt", "legacy.pdf"}
    assert "Devanagari" in flagged["legacy.txt"]
    assert check_text([(None, HINDI_IRRIGATION)], "hi") is None
    assert check_text([(1, "")], "en").startswith("no extractable text")


def test_pdf_whose_pages_repeat_is_flagged_and_skipped(tmp_path):
    """A malformed PDF that makes pypdf return the neighbouring page's text (real case: ICAR Kharif 2025)."""
    page = lambda n: f"Page {n} advice: " + " ".join(f"word{n}x{i}" for i in range(40))  # noqa: E731
    repeated = [page(1), page(2), page(2), page(4), page(4), page(6), page(6), page(8)]
    docs = tmp_path / "docs"
    write_docs(docs, {"spread.pdf": make_pdf(repeated), "fine.pdf": make_pdf([page(1), page(2), page(3)])},
               [source("spread.pdf", "Spread"), source("fine.pdf", "Fine")])
    report = build_index(docs, tmp_path / "index", FakeEmbedder(), log=lambda _m: None)
    assert report["indexed"] == ["fine.pdf"]
    reason = dict(report["flagged"])["spread.pdf"]
    assert "3 of 8 pages repeat the previous page" in reason and "pdftotext" in reason
    # A couple of genuinely repeated pages in a long document, and short repeated pages, are accepted.
    long_doc = [(i, page(i)) for i in range(1, 41)]
    long_doc[10] = (11, page(10))
    long_doc[20] = (21, page(20))
    assert check_text(long_doc, "en") is None
    assert check_text([(i, "Notes") for i in range(1, 10)] + [(10, page(10))], "en") is None


def test_index_built_under_older_checks_is_rechecked_without_reembedding(tmp_path, monkeypatch):
    from app.ml.knowledge_base import ingest
    page = lambda n: f"Page {n} advice: " + " ".join(f"word{n}x{i}" for i in range(40))  # noqa: E731
    docs, index = tmp_path / "docs", tmp_path / "index"
    write_docs(docs, {"spread.pdf": make_pdf([page(1), page(2), page(2), page(2), page(2)]),
                      "fine.pdf": make_pdf([page(1), page(2)])},
               [source("spread.pdf", "Spread"), source("fine.pdf", "Fine")])
    embedder = FakeEmbedder()
    with monkeypatch.context() as m:  # an index built before the repeated-page rule existed
        m.setattr(ingest, "CHECKS_VERSION", 1)
        m.setattr(ingest, "check_text", lambda pages, language: None)
        first = build_index(docs, index, embedder, log=lambda _m: None)
    assert sorted(first["indexed"]) == ["fine.pdf", "spread.pdf"]
    embedded = embedder.passages_embedded
    second = build_index(docs, index, embedder, log=lambda _m: None)
    assert second["reused"] == ["fine.pdf"] and second["indexed"] == []
    assert "repeat the previous page" in dict(second["flagged"])["spread.pdf"]
    assert embedder.passages_embedded == embedded  # nothing re-embedded
    manifest = json.loads((index / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["checks_version"] == ingest.CHECKS_VERSION and set(manifest["documents"]) == {"fine.pdf"}
    assert build_index(docs, index, embedder, log=lambda _m: None)["reused"] == ["fine.pdf"]
    assert manifest["documents"]["fine.pdf"]["pages"] == 2


def test_recheck_read_error_is_skipped_like_a_first_read(tmp_path, monkeypatch):
    from app.ml.knowledge_base import ingest
    docs, index = tmp_path / "docs", tmp_path / "index"
    write_docs(docs, {"onion.txt": ONION_STORAGE}, [source("onion.txt", "Onion Storage Guide")])
    with monkeypatch.context() as m:
        m.setattr(ingest, "CHECKS_VERSION", 1)
        build_index(docs, index, FakeEmbedder(), log=lambda _m: None)

    def locked(_path):
        raise PermissionError("file is locked")

    monkeypatch.setattr(ingest, "read_pages", locked)
    report = build_index(docs, index, FakeEmbedder(), log=lambda _m: None)
    assert report["skipped"] == [("onion.txt", "unreadable")] and report["flagged"] == [] and report["reused"] == []


def test_incremental_rebuild_reuses_unchanged_files(library):
    _kb, _report, docs, index, _emb = library
    embedder = FakeEmbedder()
    report = build_index(docs, index, embedder, log=lambda _m: None)
    assert sorted(report["reused"]) == ["gehu.txt", "onion.txt", "wheat_rust.txt"]
    assert embedder.passage_calls == 0

    (docs / "onion.txt").write_text(ONION_STORAGE + " Remove damaged onion bulbs before storage.", encoding="utf-8")
    sources = json.loads((docs / "sources.json").read_text(encoding="utf-8"))
    sources[0]["title"] = "Wheat Rust Advisory (2nd edition)"  # metadata change only: no re-embedding
    (docs / "sources.json").write_text(json.dumps(sources, ensure_ascii=False), encoding="utf-8")
    report = build_index(docs, index, embedder, log=lambda _m: None)
    assert report["indexed"] == ["onion.txt"]
    assert sorted(report["reused"]) == ["gehu.txt", "wheat_rust.txt"]
    assert embedder.passages_embedded == 1
    kb = KnowledgeBase(index, FAKE_MODEL, min_score=0.2, top_k=3, embedder=embedder)
    hit = kb.search("yellow rust wheat")[0]
    assert hit["title"] == "Wheat Rust Advisory (2nd edition)"


def test_retriever_reloads_after_rebuild(library):
    kb, _report, docs, index, embedder = library
    assert kb.status()["documents"] == 3
    sources = json.loads((docs / "sources.json").read_text(encoding="utf-8"))
    (docs / "sources.json").write_text(json.dumps(sources[:1]), encoding="utf-8")
    build_index(docs, index, embedder, log=lambda _m: None)
    # mtime resolution can be coarse: force a different stamp before checking the reload
    manifest = index / "manifest.json"
    st = manifest.stat()
    os.utime(manifest, (st.st_atime, st.st_mtime + 5))
    assert kb.status()["documents"] == 1


# ─── 3. Agent Path (mocked LLM) ──────────────────────────────────────────────

def openai_provider():
    return OpenAIProvider(api_key=OPENAI_KEY, model=OPENAI_MODEL, timeout=5.0, max_retries=0)


def openai_reply(message):
    from unittest.mock import MagicMock
    resp = MagicMock()
    resp.status_code = 200
    body = {"choices": [{"index": 0, "message": message, "finish_reason": "stop"}]}
    resp.json.return_value = body
    resp.text = json.dumps(body)
    return resp


def openai_call(call_id, name, args):
    return {"id": call_id, "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}


@contextmanager
def agent_run(handler):
    requests = []

    def post(url, **kwargs):
        requests.append({"url": str(url), "json": json.loads(json.dumps(kwargs.get("json")))})
        return handler(len(requests))

    with patch.object(te.llm_service, "providers_in_order", return_value=[openai_provider()]), \
            patch("httpx.Client.post", side_effect=post):
        yield requests


def tool_names(request):
    return [t["function"]["name"] for t in request["json"].get("tools") or []]


def test_tool_declared_only_when_library_ready(library, tmp_path):
    kb = library[0]
    empty = KnowledgeBase(tmp_path / "none", FAKE_MODEL, min_score=0.2, top_k=3, embedder=FakeEmbedder())
    with using_library(empty):
        names = [d["name"] for d in agent_tools.get_tool_declarations()]
        assert "search_knowledge_base" not in names
        result, _thought = agent_tools.execute_tool("search_knowledge_base", {"query": "yellow rust"})
        assert result["status"] == "not_available"
    with using_library(kb):
        assert "search_knowledge_base" in [d["name"] for d in agent_tools.get_tool_declarations()]


def test_agent_hides_tool_and_rule_when_library_empty(tmp_path):
    empty = KnowledgeBase(tmp_path / "none", FAKE_MODEL, min_score=0.2, top_k=3, embedder=FakeEmbedder())
    with using_library(empty), agent_run(lambda n: openai_reply(
            {"role": "assistant", "content": "Irrigate wheat at crown root initiation.\n\nFOLLOW_UPS: When next?"})) as reqs:
        out = te.orchestrator.process_query("When should I irrigate wheat after sowing?")
    assert "search_knowledge_base" not in tool_names(reqs[0])
    system = reqs[0]["json"]["messages"][0]["content"]
    assert "Document library" not in system
    assert "Sources" not in out["response_text"]


def test_agent_cites_library_passage_and_drops_fabricated_key(library):
    kb = library[0]

    def handler(n):
        if n == 1:
            return openai_reply({"role": "assistant", "content": None, "tool_calls": [
                openai_call("c1", "search_knowledge_base", {"query": "yellow rust wheat", "crop": "wheat"})]})
        return openai_reply({"role": "assistant", "content": (
            "Grow resistant wheat varieties and avoid late sowing [K1]. Spray immediately [K9].\n\n"
            "**Sources**\n- [K1] Some title the model made up\n\n"
            "FOLLOW_UPS: Which varieties resist rust? | When does rust appear?")})

    with using_library(kb), agent_run(handler) as reqs:
        out = te.orchestrator.process_query("Yellow stripes on my wheat leaves, what should I do?")

    assert set(out) == {"response_text", "intent", "intent_label", "models_used", "confidence",
                        "thought_process", "entities_extracted", "latency_ms", "suggested_actions"}
    assert "search_knowledge_base" in tool_names(reqs[0])
    assert "12. Document library" in reqs[0]["json"]["messages"][0]["content"]
    text = out["response_text"]
    assert "avoid late sowing [K1]." in text
    assert "[K9]" not in text and "Spray immediately." in text
    assert "Some title the model made up" not in text
    assert "**Sources** (AgriMind document library)\n- [K1] *Wheat Rust Advisory* — Test Publisher" in text
    assert LIBRARY_LABEL in out["models_used"]
    citation = [t for t in out["thought_process"] if t["stage"] == "Citation check"]
    assert citation and "K9" in citation[0]["detail"]
    tool_thought = [t for t in out["thought_process"] if t["stage"] == f"Tool: {LIBRARY_LABEL}"]
    assert tool_thought and "Wheat Rust Advisory" in tool_thought[0]["detail"]
    # The passage went to the model with its key.
    tool_msg = [m for m in reqs[1]["json"]["messages"] if m.get("role") == "tool"][0]
    assert '"key":"K1"' in tool_msg["content"].replace(": ", ":") and "Yellow rust of wheat" in tool_msg["content"]


def test_banned_guardrail_runs_after_citations(library):
    kb = library[0]

    def handler(n):
        if n == 1:
            return openai_reply({"role": "assistant", "content": None, "tool_calls": [
                openai_call("c1", "search_knowledge_base", {"query": "yellow rust wheat"})]})
        return openai_reply({"role": "assistant", "content": (
            "The guide says not to use monocrotophos [K1].\n\nFOLLOW_UPS: What else?")})

    with using_library(kb), agent_run(handler):
        out = te.orchestrator.process_query("Yellow rust on wheat, what should I avoid?")
    text = out["response_text"]
    assert text.index("**Sources**") < text.index("Safety notice — banned or restricted chemical")


def test_apply_citations_handles_groups_and_no_search():
    calls = [("search_knowledge_base", {"status": "ok", "passages": [
        {"key": "K1", "title": "A", "publisher": "P", "page": 3}, {"key": "K2", "title": "B", "publisher": "Q", "page": None}]})]
    text, kept, removed = te.apply_citations("Fact one [K2, K7]. Fact two [K1].", calls)
    assert kept == ["K2", "K1"] and removed == ["K7"]
    assert text.startswith("Fact one [K2]. Fact two [K1].")
    assert text.endswith("- [K2] *B* — Q\n- [K1] *A* — P, p. 3")
    text, kept, removed = te.apply_citations("No search but cites [K1].", [])
    assert text == "No search but cites." and kept == [] and removed == ["K1"]


# ─── 4. Deterministic Path ───────────────────────────────────────────────────

@contextmanager
def no_llm():
    with patch.object(te.llm_service, "providers_in_order", return_value=[]), \
            patch.object(GeminiProvider, "generate") as g, patch.object(OpenAIProvider, "generate") as o:
        yield
        g.assert_not_called()
        o.assert_not_called()


def test_deterministic_path_shows_library_excerpts(library):
    kb = library[0]
    with using_library(kb), no_llm():
        out = te.orchestrator.process_query("How should I store onion bulbs after harvest?")
    text = out["response_text"]
    assert out["intent"] == "general_agronomy"
    assert "Excerpts – AI summary unavailable" in text
    assert "Cure the onion bulbs in shade" in text  # verbatim
    assert "— *Onion Storage Guide* — Test Publisher" in text
    assert out["models_used"] == [LIBRARY_LABEL]
    assert any(t["stage"] == "Document library excerpts" for t in out["thought_process"])
    assert "Namaste" not in text


def test_deterministic_path_without_library_keeps_welcome_menu(tmp_path):
    empty = KnowledgeBase(tmp_path / "none", FAKE_MODEL, min_score=0.2, top_k=3, embedder=FakeEmbedder())
    with using_library(empty), no_llm():
        out = te.orchestrator.process_query("How should I store onion bulbs after harvest?")
    assert "Namaste" in out["response_text"] and "Excerpts" not in out["response_text"]


def test_app_library_is_isolated_and_empty_in_tests():
    status = agent_tools.knowledge_base.status()
    assert status["state"] == "empty"
    assert "knowledge_index" in str(agent_tools.knowledge_base.index_dir)
    assert ".test_runtime" in str(agent_tools.knowledge_base.index_dir)


# ─── 5. Real Model (optional) ────────────────────────────────────────────────

MODEL = "intfloat/multilingual-e5-small"


@pytest.mark.skipif(not weights_present(MODEL), reason="multilingual-e5-small weights not downloaded")
def test_real_model_hindi_query_finds_english_passage(tmp_path):
    docs = tmp_path / "docs"
    write_docs(docs, {"wheat_rust.txt": WHEAT_RUST, "onion.txt": ONION_STORAGE},
               [source("wheat_rust.txt", "Wheat Rust Advisory"), source("onion.txt", "Onion Storage Guide")])
    embedder = E5Embedder(MODEL)
    build_index(docs, tmp_path / "index", embedder, log=lambda _m: None)
    emb = np.load(tmp_path / "index" / "embeddings.npy")
    assert emb.shape[1] == 384 and np.allclose(np.linalg.norm(emb, axis=1), 1.0, atol=1e-4)
    kb = KnowledgeBase(tmp_path / "index", MODEL, min_score=0.0, top_k=2, embedder=embedder)
    hits = kb.search("गेहूं में पीला रतुआ लग गया है, क्या करें?")
    assert hits[0]["source"] == "wheat_rust.txt"


# ─── 6. Review Regressions (fc8966b) ─────────────────────────────────────────

def test_per_answer_tool_limits_reset_for_the_next_provider(library):
    """Provider 1 uses both library searches then fails; provider 2 must still be able to search."""
    kb = library[0]
    second = OpenAIProvider(api_key=OPENAI_KEY, model="gpt-second", timeout=5.0, max_retries=0)
    search = {"query": "yellow rust wheat"}
    counter = itertools.count(1)

    def handler(n):
        if n == 1:
            return openai_reply({"role": "assistant", "content": None, "tool_calls": [
                openai_call("a1", "search_knowledge_base", search), openai_call("a2", "search_knowledge_base", search)]})
        if n == 2:
            from unittest.mock import MagicMock
            resp = MagicMock()
            resp.status_code = 400
            resp.json.return_value = {"error": {"message": "bad request"}}
            resp.text = "bad request"
            return resp
        if n == 3:
            return openai_reply({"role": "assistant", "content": None, "tool_calls": [
                openai_call("b1", "search_knowledge_base", search)]})
        return openai_reply({"role": "assistant", "content": "Grow resistant varieties [K1].\n\nFOLLOW_UPS: More?"})

    with using_library(kb), patch.object(te.llm_service, "providers_in_order",
                                         return_value=[openai_provider(), second]), \
            patch("httpx.Client.post", side_effect=lambda url, **kw: handler(next(counter))):
        out = te.orchestrator.process_query("Yellow rust on wheat, what should I do?")
    tool_details = [t["detail"] for t in out["thought_process"] if t["stage"] == f"Tool: {LIBRARY_LABEL}"]
    assert len(tool_details) == 3
    assert "not_available" not in tool_details[2]  # the second provider's first search ran
    assert "[K1]" in out["response_text"] and "**Sources**" in out["response_text"]


def test_excerpt_path_has_no_capabilities_thought(library, tmp_path):
    kb = library[0]
    with using_library(kb), no_llm():
        out = te.orchestrator.process_query("How should I store onion bulbs after harvest?")
    stages = [t["stage"] for t in out["thought_process"]]
    assert "Capabilities Overview" not in stages and "Document library excerpts" in stages
    empty = KnowledgeBase(tmp_path / "none", FAKE_MODEL, min_score=0.2, top_k=3, embedder=FakeEmbedder())
    with using_library(empty), no_llm():
        out = te.orchestrator.process_query("How should I store onion bulbs after harvest?")
    stages = [t["stage"] for t in out["thought_process"]]
    assert "Capabilities Overview" in stages and "Document library excerpts" not in stages


def test_markdown_in_documents_and_sources_is_escaped(tmp_path):
    docs = tmp_path / "docs"
    hostile = ("# Heading [click me](https://evil.example) ![img](https://evil.example/x.png) **bold** `code` "
               "onion bulbs storage ventilated onion kept dry in shade")
    write_docs(docs, {"onion.txt": hostile},
               [source("onion.txt", "> Quote [link](https://evil.example)", publisher="*Pub* _x_")])
    embedder = FakeEmbedder()
    build_index(docs, tmp_path / "index", embedder, log=lambda _m: None)
    kb = KnowledgeBase(tmp_path / "index", FAKE_MODEL, min_score=0.2, top_k=3, embedder=embedder)
    with using_library(kb), no_llm():
        out = te.orchestrator.process_query("How should I store onion bulbs after harvest?")
    text = out["response_text"]
    assert "> \\# Heading \\[click me\\]\\(https://evil.example\\) !\\[img\\]" in text
    assert "\\*\\*bold\\*\\* \\`code\\`" in text
    assert "](https://evil.example)" not in text
    assert "*\\> Quote \\[link\\]\\(https://evil.example\\)* — \\*Pub\\* \\_x\\_" in text
    calls = [("search_knowledge_base", {"status": "ok", "passages": [
        {"key": "K1", "title": "# T [a](b)", "publisher": "P_1", "page": 2}]})]
    cited, _kept, _removed = te.apply_citations("Fact [K1].", calls)
    assert cited.endswith("- [K1] *\\# T \\[a\\]\\(b\\)* — P\\_1, p. 2")


def test_oversized_files_are_skipped(tmp_path, monkeypatch):
    from app.ml.knowledge_base import ingest
    docs = tmp_path / "docs"
    write_docs(docs, {"big.txt": WHEAT_RUST, "long.pdf": make_pdf(["page one text here", "page two text here"]),
                      "ok.txt": ONION_STORAGE},
               [source("big.txt", "Big"), source("long.pdf", "Long"), source("ok.txt", "OK")])
    limit = max((docs / "ok.txt").stat().st_size, (docs / "long.pdf").stat().st_size) + 1
    monkeypatch.setattr(ingest, "MAX_FILE_BYTES", limit)
    monkeypatch.setattr(ingest, "MAX_PDF_PAGES", 1)  # long.pdf is under the size limit but has 2 pages
    (docs / "big.txt").write_bytes(b"x " * limit)
    report = build_index(docs, tmp_path / "index", FakeEmbedder(), log=lambda _m: None)
    assert report["indexed"] == ["ok.txt"]
    assert ("big.txt", "too large") in report["skipped"] and ("long.pdf", "too large") in report["skipped"]
