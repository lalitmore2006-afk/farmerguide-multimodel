"""
AgriMind AI — Knowledge Library Text Utilities
Unicode normalisation, the BM25 tokenizer, word chunking and the Devanagari check shared by the
index builder and the retriever. Pure Python, no model or DB access.
"""

import re
import unicodedata
from typing import Dict, Iterable, List, Optional, Tuple

# ─── Normalisation ───────────────────────────────────────────────────────────

# Control characters except tab/newline/carriage return/form feed (form feed separates .txt pages).
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0e-\x1f\x7f­﻿]")


def normalize_text(text: str) -> str:
    """NFC-normalise (Devanagari has several byte forms for the same word), drop control characters and
    soft hyphens, and collapse runs of spaces. Line breaks are kept; chunking joins words anyway."""
    text = unicodedata.normalize("NFC", text or "")
    text = _CONTROL.sub("", text)
    text = re.sub(r"[ \t ]+", " ", text)
    return text.strip()


# ─── BM25 Tokenizer ──────────────────────────────────────────────────────────

def _is_separator(ch: str) -> bool:
    # Whitespace (Z*), punctuation (P*, including the Devanagari danda । and double danda ॥), symbols (S*)
    # and control characters (Cc) separate tokens. Vowel signs and the virama are marks (Mn/Mc) and stay
    # inside the word: Python's `\w+` would split "गेहूं" at them, so it is deliberately not used.
    if ch.isspace():
        return True
    cat = unicodedata.category(ch)
    return cat[0] in ("Z", "P", "S") or cat == "Cc"


def tokenize(text: str) -> List[str]:
    """Casefolded tokens split on whitespace, punctuation and symbols only."""
    folded = unicodedata.normalize("NFC", text or "").casefold()
    tokens: List[str] = []
    current: List[str] = []
    for ch in folded:
        if _is_separator(ch):
            if current:
                tokens.append("".join(current))
                current = []
        else:
            current.append(ch)
    if current:
        tokens.append("".join(current))
    return tokens


# ─── Devanagari Check ────────────────────────────────────────────────────────

def devanagari_ratio(text: str) -> float:
    """Share of letters (alphabetic characters and Devanagari signs) that are Devanagari. Hindi/Marathi PDFs
    typeset in legacy non-Unicode fonts (Kruti Dev and similar) extract as Latin garbage, so their ratio is
    near zero."""
    letters = 0
    deva = 0
    for ch in text or "":
        is_deva = "ऀ" <= ch <= "ॿ" or "꣠" <= ch <= "ꣿ"
        if is_deva and unicodedata.category(ch)[0] in ("L", "M"):
            letters += 1
            deva += 1
        elif ch.isalpha():
            letters += 1
    return deva / letters if letters else 0.0


# ─── Chunking ────────────────────────────────────────────────────────────────

def chunk_words(words: List[str], size: int, overlap: int) -> List[List[str]]:
    """Windows of `size` words, each starting `size - overlap` words after the previous one; the last
    window ends at the last word."""
    if size <= 0 or not 0 <= overlap < size:
        raise ValueError("chunk size must be positive and overlap in [0, size)")
    if not words:
        return []
    step = size - overlap
    chunks: List[List[str]] = []
    start = 0
    while True:
        chunks.append(words[start:start + size])
        if start + size >= len(words):
            break
        start += step
    return chunks


def chunk_pages(
    pages: Iterable[Tuple[Optional[int], str]], size: int, overlap: int, min_words: int = 0
) -> List[Dict[str, object]]:
    """[(page, text)] -> [{page, text}] chunks. A chunk never spans two pages, so its page citation is exact.
    Pages with fewer than `min_words` words give no chunk."""
    out: List[Dict[str, object]] = []
    for page, text in pages:
        words = normalize_text(text).split()
        if len(words) < min_words:
            continue
        for window in chunk_words(words, size, overlap):
            out.append({"page": page, "text": " ".join(window)})
    return out
