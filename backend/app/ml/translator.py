"""
AgriMind AI — Verified Translation (English -> Hindi / Marathi)
Translates app text (engine output, chat answers, UI data) with the configured free LLM providers.
Every translation is checked before use; a string that fails a check stays in English:

1. Numbers: the translation must contain exactly the same numbers as the source (Devanagari digits are
   read as ASCII digits), so a dose, area, price or day count can never change in translation.
2. Quantities: the same (number, unit kind, unit scale) set (grounding.extract_quantities, which reads
   Hindi/Marathi unit words), so "2 g" cannot become "2 kg" and "ml" cannot become "L"; the same number
   of per-acre and per-hectare mentions; and no English number words (twice, three...) in the source,
   because a changed count word could not be detected.
3. Chemical names: every pesticide / active ingredient named in the source must still be named in the
   translation in English letters (as printed on the label), the translation may not name a chemical the
   source does not, and it may not contain a chemical-looking word written in Devanagari.
4. Safety sentences (banned, restricted, do not / never, toxic, incompatible...): a negation flipped in
   translation cannot be detected, so these are never shown in translation alone. safety="english"
   (page text) keeps the English; safety="bilingual" (chat) shows the translation followed by the English.
5. Shape: the output must be one string per input string.

Results are cached per process (LRU). No DB access. Never raises: a failure returns None for the
strings that could not be translated.
"""

import json
import logging
import re
import threading
import time
from collections import Counter, OrderedDict
from typing import Any, Dict, List, Optional, Sequence, Tuple

from app.ml.llm_provider import llm_service
from app.ml.orchestrator.grounding import chemical_terms_in, devanagari_chemical_words, extract_quantities

logger = logging.getLogger(__name__)

# ─── Settings ────────────────────────────────────────────────────────────────
LANGUAGE_NAMES: Dict[str, str] = {"hi": "Hindi", "mr": "Marathi"}
SUPPORTED_LANGUAGES = ("en", "hi", "mr")
MAX_BATCH_CHARS = 6000      # characters of source text per LLM request
MAX_TEXT_CHARS = 4000       # longer strings are not translated
CACHE_SIZE = 5000
DEFAULT_TIMEOUT_SECONDS = 20.0

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
_LETTERS = re.compile(r"[A-Za-zऀ-ॿ]")
_JSON_FENCE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$", re.IGNORECASE)
# Count words a translation could change unnoticed (ordinals and "one"/"single" are left out: they are
# common in schedules and their change would not alter a quantity).
_NUMBER_WORDS = re.compile(r"\b(?:once|twice|thrice|two|three|four|five|six|seven|eight|nine|ten|eleven|"
                           r"twelve|fifteen|twenty|thirty|forty|fifty|hundred|thousand|half|double|triple)\b",
                           re.IGNORECASE)
_PER_ACRE = re.compile(r"acre|एकड़|एकड|एकर", re.IGNORECASE)
_PER_HECTARE = re.compile(r"hectare|\bha\b|हेक्टेयर|हेक्टर|हेक्टे", re.IGNORECASE)
_SAFETY = re.compile(
    r"\b(?:banned|prohibited|restricted|refused|withdrawn|do not|don't|never|must not|should not|"
    r"poison\w*|toxic|unsafe|incompatible|not compatible|not registered|not recommended|not safe|"
    r"not allowed|avoid\w*|except|only|harmful|dangerous|danger|warning|caution|keep away)\b",
    re.IGNORECASE)
# Provider preference for translation: Gemini first (larger free token allowance), so page translation
# does not use up Groq's 8K tokens-per-minute free tier that chat answers depend on.
TRANSLATION_PROVIDER_PREFERENCE = ("gemini", "groq", "openai")

_SYSTEM_PROMPT = (
    "You translate text from an Indian farming advisory app from English into {lang} for farmers. Rules:\n"
    "1. Translate the meaning naturally and simply, in {lang} ({script} script).\n"
    "2. Keep EVERY number exactly as written, in Western digits (0-9): never change, round, convert or drop a "
    "number, and keep units next to their numbers (kg, g, ml, L, %, acre, ha, ₹).\n"
    "3. Keep pesticide, fungicide, herbicide, fertilizer and product names and formulation codes (WP, EC, SC, "
    "SL, WG) in English Latin script exactly as written; do not transliterate them.\n"
    "4. Keep Markdown formatting (#, **, -, |, tables, links) and line breaks; translate only the words.\n"
    "5. Do not add, remove or explain anything.\n"
    "Input: a JSON array of strings. Output: ONLY a JSON array of the same length with the translations, "
    "in the same order."
)

# ─── Cache ───────────────────────────────────────────────────────────────────
_cache: "OrderedDict[Tuple[str, str], str]" = OrderedDict()
_cache_lock = threading.Lock()


def _cache_get(lang: str, text: str) -> Optional[str]:
    with _cache_lock:
        value = _cache.get((lang, text))
        if value is not None:
            _cache.move_to_end((lang, text))
        return value


def _cache_put(lang: str, text: str, value: str) -> None:
    with _cache_lock:
        _cache[(lang, text)] = value
        _cache.move_to_end((lang, text))
        while len(_cache) > CACHE_SIZE:
            _cache.popitem(last=False)


def clear_cache() -> None:
    with _cache_lock:
        _cache.clear()


# ─── Checks ──────────────────────────────────────────────────────────────────

def normalize_language(lang: Optional[str]) -> str:
    value = str(lang or "en").strip().lower()
    return value if value in SUPPORTED_LANGUAGES else "en"


def _numbers(text: str) -> Counter:
    return Counter(n.replace(",", "") for n in _NUMBER.findall(text.translate(_DEVANAGARI_DIGITS)))


def _quantities(text: str) -> Counter:
    return Counter((round(q["value"], 6), q["kind"], q["unit_scale"]) for q in extract_quantities(text))


def is_safety_text(text: str) -> bool:
    """True for a sentence whose meaning a flipped negation would reverse (see rule 4 above)."""
    return bool(_SAFETY.search(text or ""))


def verify_translation(source: str, translated: str) -> Optional[str]:
    """None when the translation is safe to show; otherwise the reason it is rejected."""
    if not isinstance(translated, str) or not translated.strip():
        return "empty translation"
    if _NUMBER_WORDS.search(source):
        return "source has number words"
    if _numbers(source) != _numbers(translated):
        return "numbers changed"
    if _quantities(source) != _quantities(translated):
        return "units changed"
    if (len(_PER_ACRE.findall(source)) != len(_PER_ACRE.findall(translated))
            or len(_PER_HECTARE.findall(source)) != len(_PER_HECTARE.findall(translated))):
        return "area unit changed"
    if devanagari_chemical_words(translated):
        return "chemical name written in Devanagari"
    src_chem, out_chem = chemical_terms_in(source), chemical_terms_in(translated)
    if src_chem - out_chem:
        return "chemical name dropped or transliterated"
    if out_chem - src_chem:
        return "chemical name added"
    return None


def _needs_translation(text: str) -> bool:
    """Only strings with letters are sent; numbers, symbols and empty strings are returned unchanged."""
    return bool(text and _LETTERS.search(text))


def _parse_array(content: str, expected: int) -> Optional[List[str]]:
    raw = _JSON_FENCE.sub("", (content or "").strip())
    start, end = raw.find("["), raw.rfind("]")
    if start < 0 or end <= start:
        return None
    try:
        data = json.loads(raw[start:end + 1])
    except (ValueError, TypeError):
        return None
    if not isinstance(data, list) or len(data) != expected or not all(isinstance(x, str) for x in data):
        return None
    return data


def _batches(texts: Sequence[str]) -> List[List[str]]:
    out: List[List[str]] = []
    current: List[str] = []
    size = 0
    for text in texts:
        if current and size + len(text) > MAX_BATCH_CHARS:
            out.append(current)
            current, size = [], 0
        current.append(text)
        size += len(text)
    if current:
        out.append(current)
    return out


# ─── Public API ──────────────────────────────────────────────────────────────

def is_available() -> bool:
    """True when at least one LLM provider can be called now."""
    return bool(llm_service.providers_in_order())


def _providers() -> List[Any]:
    """Available providers, Gemini first (TRANSLATION_PROVIDER_PREFERENCE)."""
    rank = {name: i for i, name in enumerate(TRANSLATION_PROVIDER_PREFERENCE)}
    return sorted(llm_service.providers_in_order(), key=lambda p: rank.get(p.name, len(rank)))


def _generate(batch: List[str], system_prompt: str, deadline: float) -> Optional[List[str]]:
    """One translation request, tried on each provider in turn until one returns a readable array."""
    for provider in _providers():
        if time.time() >= deadline:
            break
        resp = provider.generate([{"role": "user", "content": json.dumps(batch, ensure_ascii=False)}],
                                 system_prompt, 0.0, None, "auto", deadline=deadline)
        parsed = _parse_array(resp.content, len(batch)) if resp.success else None
        if parsed is not None:
            return parsed
        logger.warning("Translation of %d string(s) failed on %s (%s)", len(batch), provider.name,
                       "unreadable reply" if resp.success else (resp.error_code or "provider error"))
    return None


def _with_english(translated: str, source: str) -> str:
    """Translation followed by the English original as a quote (safety sentences in chat)."""
    quoted = "\n".join(f"> {line}" if line.strip() else ">" for line in source.splitlines())
    return f"{translated}\n\n{quoted}"


def translate_texts(
    texts: Sequence[str], language: str, deadline: Optional[float] = None, safety: str = "english"
) -> Tuple[List[Optional[str]], Dict[str, int]]:
    """Translations in input order (None = could not be translated or failed a check; show the English)
    and counts {cached, translated, rejected, failed, safety}. English input with language 'en' is
    returned as is. Safety sentences (is_safety_text): safety="english" returns None for them (the
    English is shown); safety="bilingual" returns the verified translation followed by the English."""
    lang = normalize_language(language)
    stats = {"cached": 0, "translated": 0, "rejected": 0, "failed": 0, "safety": 0}
    bilingual = safety == "bilingual"
    texts = [t if isinstance(t, str) else "" for t in texts]
    if lang == "en":
        return list(texts), stats
    if deadline is None:
        deadline = time.time() + DEFAULT_TIMEOUT_SECONDS

    results: List[Optional[str]] = [None] * len(texts)
    pending: Dict[str, List[int]] = {}
    for i, text in enumerate(texts):
        if not _needs_translation(text):
            results[i] = text
            continue
        if len(text) > MAX_TEXT_CHARS:
            stats["failed"] += 1
            continue
        if is_safety_text(text):
            stats["safety"] += 1
            if not bilingual:
                continue  # stays English
        cached = _cache_get(lang, text)
        if cached is not None:
            results[i] = _with_english(cached, text) if bilingual and is_safety_text(text) else cached
            stats["cached"] += 1
            continue
        pending.setdefault(text, []).append(i)

    if not pending:
        return results, stats
    if not _providers():
        stats["failed"] += sum(len(v) for v in pending.values())
        return results, stats

    system_prompt = _SYSTEM_PROMPT.format(lang=LANGUAGE_NAMES[lang], script="Devanagari")
    for batch in _batches(list(pending)):
        if time.time() >= deadline:
            stats["failed"] += sum(len(pending[t]) for t in batch)
            continue
        parsed = _generate(batch, system_prompt, deadline)
        if parsed is None:
            stats["failed"] += sum(len(pending[t]) for t in batch)
            continue
        for source, translated in zip(batch, parsed, strict=True):
            problem = verify_translation(source, translated)
            if problem:
                logger.info("Translation to %s rejected: %s", lang, problem)
                stats["rejected"] += len(pending[source])
                continue
            translated = translated.strip()
            _cache_put(lang, source, translated)
            shown = _with_english(translated, source) if bilingual and is_safety_text(source) else translated
            for i in pending[source]:
                results[i] = shown
            stats["translated"] += len(pending[source])
    return results, stats


def translate_text(text: str, language: str, deadline: Optional[float] = None) -> Optional[str]:
    """One string; None when it could not be translated safely."""
    return translate_texts([text], language, deadline)[0][0]


__all__ = ["translate_texts", "translate_text", "verify_translation", "normalize_language", "is_available",
           "is_safety_text",
           "LANGUAGE_NAMES", "SUPPORTED_LANGUAGES", "clear_cache"]
