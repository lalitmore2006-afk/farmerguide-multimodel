"""
AgriMind AI — Banned / Restricted Chemical Matcher
Finds the BANNED_CHEMICALS entries named in free text: farmer questions, model-written answers,
tool arguments and AgriMind's own knowledge text. The chat guardrail, the chat agent's
check_pesticide_safety tool and TreatmentAdvisor.check_chemical_safety all use it, so every
surface flags the same names.

How a name is matched:
- Text and terms are folded the same way: Unicode NFKC, invisible format characters removed
  (zero-width space and joiners, soft hyphen, BOM), Markdown emphasis (* _ ~ `) removed, casefold,
  "ph" -> "f" (so Chlorpyriphos and
  Endosulphan match), and a light Devanagari fold (nukta dropped, long i/u -> short, candra o/e ->
  o/e, chandrabindu -> anusvara).
- Terms come from each entry's key, trade names, the brand word of multi-word trade names
  ("Furadan 3G" -> "furadan") and its `aliases` list. Display names are never parsed into terms.
- Latin terms need a character that is not an ASCII letter or digit (or the text edge) on both sides.
- Devanagari terms need a boundary on the left only. Python's `\\b` treats Devanagari vowel signs as
  non-word characters, so it cannot be used; and Marathi attaches case suffixes directly to the word
  ("मोनोक्रोटोफॉसची"), so the right side is left open.
- Terms of 8 or more characters also match a copy of the text with everything except letters, marks
  and digits removed, which catches "mono-crotophos" and "mono crotophos".
- Trade names that are everyday English words ("Radar", "Doom") count only with pesticide context in
  the same sentence (a formulation code such as "20 EC", a dose, or a spray / pesticide word) and not
  next to a weather word ("Doppler weather radar"). In model-written text they must also be
  capitalised as a brand.

Limitation: this is a deny-list. It knows only the chemicals recorded in BANNED_CHEMICALS and the
names recorded for them. A chemical missing from that list, or written in a spelling none of its terms
covers, is not flagged, so "not found" never means "permitted": callers must say that the list is not
exhaustive and point to the CIB&RC registration on the product label.
"""

import re
import unicodedata
from typing import Any, Dict, List, NamedTuple, Set, Tuple

from app.ml.treatment_advisor.database import BANNED_CHEMICALS, RESTRICTED_USES

# ─── Text Folding ────────────────────────────────────────────────────────────

_DEVANAGARI_FOLD = str.maketrans({
    "़": None,      # nukta: फ़ -> फ (NFKC already split the precomposed nukta letters)
    "ी": "ि",  # vowel sign ii -> i
    "ू": "ु",  # vowel sign uu -> u
    "ई": "इ",  # letter ii -> i
    "ऊ": "उ",  # letter uu -> u
    "ॉ": "ो",  # vowel sign candra o -> o   (फॉस -> फोस)
    "ऑ": "ओ",  # letter candra o -> o
    "ॅ": "े",  # vowel sign candra e -> e
    "ऍ": "ए",  # letter candra e -> e
    "ँ": "ं",  # chandrabindu -> anusvara
})


def normalize_visible(text: Any) -> str:
    """NFKC with invisible format characters (Unicode category Cf) removed; case and spacing kept."""
    normalized = unicodedata.normalize("NFKC", "" if text is None else str(text))
    return "".join(ch for ch in normalized if unicodedata.category(ch) != "Cf")


_MARKDOWN_EMPHASIS = str.maketrans("", "", "*_~`")


def _fold_visible(visible: str) -> str:
    # Markdown emphasis is removed first, so "**Pho**rate" is read as "Phorate".
    folded = visible.translate(_MARKDOWN_EMPHASIS).casefold().replace("ph", "f").translate(_DEVANAGARI_FOLD)
    return " ".join(folded.split())


def fold_text(text: Any) -> str:
    """The matching form of a text: see the module docstring."""
    return _fold_visible(normalize_visible(text))


def _is_word_char(ch: str) -> bool:
    """Letters, combining marks and digits of any script (Devanagari vowel signs included)."""
    return bool(ch) and unicodedata.category(ch)[0] in "LMN"


def _is_ascii_alnum(ch: str) -> bool:
    return bool(ch) and ch.isascii() and ch.isalnum()


def _compact(folded: str) -> str:
    return "".join(ch for ch in folded if _is_word_char(ch))


def _has_devanagari(text: str) -> bool:
    return any("ऀ" <= ch <= "ॿ" for ch in text)


def has_latin_letters(text: Any) -> bool:
    """True if the text contains at least one A-Z letter (after NFKC, so fullwidth letters count)."""
    return re.search(r"[A-Za-z]", normalize_visible(text)) is not None


# ─── Terms ───────────────────────────────────────────────────────────────────

# Trade names that are also everyday English words; they need pesticide context (see docstring).
_COMMON_WORD_TRADE_NAMES = {"doom", "radar"}
# Words next to a common-word trade name that show the everyday meaning: (word before, word after).
_COMMON_WORD_EXCLUSIONS: Dict[str, Tuple[Set[str], Set[str]]] = {
    "radar": (
        {"weather", "doppler", "rain", "imd", "storm", "cyclone", "cloud", "satellite", "speed", "police",
         "aircraft", "ground", "marine"},
        {"image", "images", "imagery", "map", "maps", "forecast", "forecasts", "data", "station", "stations",
         "loop", "picture", "pictures", "reading", "readings", "screen", "network"},
    ),
    "doom": ({"spell", "spells", "spelled", "spelt", "impending", "certain"}, set()),
}
_MIN_COMPACT_LEN = 8


class _Term(NamedTuple):
    key: str        # BANNED_CHEMICALS (or RESTRICTED_USES) key
    shown: str      # the recorded name, lowercased: reported as matched_term
    folded: str
    compact: str    # "" when the folded term is shorter than _MIN_COMPACT_LEN or is a common word
    kind: str       # "latin" | "devanagari" | "common"


def _build_terms(table: Dict[str, Dict[str, Any]]) -> List[_Term]:
    terms: List[_Term] = []
    for key, info in table.items():
        trade_names = [str(n) for n in info.get("trade_names", []) or []]
        names = [key] + trade_names + [str(a) for a in info.get("aliases", []) or []]
        for trade in trade_names:  # "Furadan 3G" -> also "furadan"
            words = trade.split()
            if len(words) > 1 and words[0].isalpha() and len(words[0]) >= 5:
                names.append(words[0])
        seen: Set[str] = set()
        for raw in names:
            folded = fold_text(raw)
            if not folded or folded in seen:
                continue
            seen.add(folded)
            if folded in _COMMON_WORD_TRADE_NAMES:
                kind = "common"
            elif _has_devanagari(folded):
                kind = "devanagari"
            else:
                kind = "latin"
            compact = _compact(folded) if kind != "common" else ""
            terms.append(_Term(
                key=key,
                shown=" ".join(str(raw).lower().split()),
                folded=folded,
                compact=compact if len(compact) >= _MIN_COMPACT_LEN else "",
                kind=kind,
            ))
    return terms


_TERMS: List[_Term] = _build_terms(BANNED_CHEMICALS)
_RESTRICTED_TERMS: List[_Term] = _build_terms(RESTRICTED_USES)


# ─── Pesticide Context (common-word trade names only) ────────────────────────

# Sentence breaks: ! ? ; newline, the Devanagari danda, and a full stop that is not a decimal point.
_SENTENCE_BREAK = re.compile(r"(?<!\d)\.|\.(?!\d)|[!?;\n।॥]")
_PESTICIDE_CUES = re.compile(
    r"\b\d+(?:\.\d+)?\s*%?\s*(?:ec|sc|sl|wp|wg|wdg|sg|gr|cs|od|ew|ds|fs|dp|ml|gm?|kg)\b"
    r"|\b(?:ec|sc|sl|wp|wg|wdg|sg|cs)\b"
    r"|\bper\s+(?:litre|liter|acre|pump|tank)\b"
    r"|\b(?:spray(?:s|ed|ing|er)?|pesticides?|insecticides?|fungicides?|herbicides?|weedicides?"
    r"|termiticides?|chemicals?|doses?|dosage|drench(?:es|ed|ing)?|knapsack|granules?)\b"
)
# Spray / pesticide / medicine words in Hindi and Marathi, folded like the text.
_DEVANAGARI_CUES = [fold_text(w) for w in ("छिड़काव", "फवारणी", "कीटनाशक", "कीटकनाशक", "दवा", "औषध", "स्प्रे")]


def _has_pesticide_context(sentence: str) -> bool:
    folded = _fold_visible(sentence)
    return bool(_PESTICIDE_CUES.search(folded)) or any(cue in folded for cue in _DEVANAGARI_CUES)


def _plain_words(text: str) -> List[str]:
    return re.findall(r"[a-z]+", re.sub(r"['’]s\b", "", text.casefold()))


# Brand signals right next to a common-word trade name ("Radar", "Doom"). A spray word elsewhere
# in the sentence is NOT enough: "Will this pest doom my crop if I do not spray?" and "Is the radar
# showing rain before I spray?" are ordinary questions, not chemical names.
_CODE_OR_DOSE_AFTER = re.compile(
    r"^\s*\d+(?:\.\d+)?\s*%?\s*(?:ec|sc|sl|wp|wg|wdg|sg|gr|cs|od|ew|ds|fs|dp|ml|gm?|kg)\b", re.IGNORECASE)
_APPLY_VERBS_BEFORE = {"spray", "sprayed", "spraying", "apply", "applied", "applying", "use", "used",
                       "using", "mix", "mixed", "mixing", "buy", "bought", "drench"}
_PESTICIDE_NOUNS_AFTER = {"spray", "insecticide", "pesticide", "ec", "sc", "sl", "wp", "wg", "granules"}
# "will doom", "to doom": the word used as a verb, never a product name.
_VERB_MARKERS_BEFORE = {"will", "can", "could", "may", "might", "would", "shall", "should", "must", "to"}


def _common_word_named(term: _Term, visible: str, strict: bool, assume_context: bool) -> bool:
    pattern = re.compile(r"(?<![A-Za-z0-9])" + re.escape(term.folded) + r"(?![A-Za-z0-9])", re.IGNORECASE)
    before_words, after_words = _COMMON_WORD_EXCLUSIONS.get(term.folded, (set(), set()))
    for sentence in _SENTENCE_BREAK.split(visible):
        for m in pattern.finditer(sentence):
            word = m.group(0)
            capitalised = word in (word.title(), word.upper())
            if strict and not capitalised:
                continue
            previous = _plain_words(sentence[:m.start()])
            following = _plain_words(sentence[m.end():])
            if (previous and previous[-1] in before_words) or (following and following[0] in after_words):
                continue
            if previous and previous[-1] in _VERB_MARKERS_BEFORE:
                continue
            if assume_context:
                return True
            # A capital letter only signals a brand mid-sentence, not on a sentence's first word.
            brand_case = capitalised and bool(previous)
            if (_CODE_OR_DOSE_AFTER.match(sentence[m.end():])
                    or (previous and previous[-1] in _APPLY_VERBS_BEFORE)
                    or (following and following[0] in _PESTICIDE_NOUNS_AFTER)
                    or (brand_case and _has_pesticide_context(sentence))):
                return True
    return False


# ─── Matching ────────────────────────────────────────────────────────────────

def _found_in_folded(term: _Term, folded: str) -> bool:
    start, size = 0, len(term.folded)
    while True:
        i = folded.find(term.folded, start)
        if i < 0:
            return False
        before = folded[i - 1] if i > 0 else ""
        after = folded[i + size] if i + size < len(folded) else ""
        if term.kind == "devanagari":
            if not _is_word_char(before):
                return True
        elif not _is_ascii_alnum(before) and not _is_ascii_alnum(after):
            return True
        start = i + 1


def _entry(key: str, matched_term: str) -> Dict[str, Any]:
    info = BANNED_CHEMICALS.get(key, {})
    return {
        "key": key,
        "chemical": info.get("chemical") or key.title(),
        "matched_term": matched_term,
        "trade_names": list(info.get("trade_names", []) or []),
        "status": info.get("status", "Banned / restricted in India"),
        "reason": info.get("reason", ""),
        "hazard_category": info.get("hazard_category", ""),
        "notification_ref": info.get("notification_ref", ""),
        "safe_alternatives": list(info.get("safe_alternatives", []) or []),
    }


def find_banned_chemicals(
    text: Any,
    strict_common_words: bool = False,
    assume_pesticide_context: bool = False,
) -> List[Dict[str, Any]]:
    """Every BANNED_CHEMICALS entry named in `text`, in list order, with its recorded details.

    strict_common_words=True (model-written or app-written text): common-word trade names must also be
    capitalised as a brand ("Radar", "RADAR").
    assume_pesticide_context=True (the text is itself a chemical name, e.g. a safety-check argument):
    common-word trade names need no pesticide words around them.
    """
    found = _find_terms(_TERMS, text, strict_common_words, assume_pesticide_context)
    return [_entry(key, shown) for key, shown in found.items()]


def _term_hit(term: _Term, visible: str, folded: str, compact: str, strict: bool, assume_context: bool) -> bool:
    if term.kind == "common":
        return _common_word_named(term, visible, strict, assume_context)
    return _found_in_folded(term, folded) or bool(term.compact and term.compact in compact)


def _find_terms(terms: List[_Term], text: Any, strict: bool, assume_context: bool) -> Dict[str, str]:
    """{key: matched term} for the terms named in `text`. An entry found only inside a longer name of another
    entry is dropped: "methyl parathion" names Methyl Parathion, not also Ethyl Parathion; but "ethyl parathion
    or methyl parathion" names both."""
    if not text:
        return {}
    visible = normalize_visible(text)
    folded = _fold_visible(visible)
    if not folded:
        return {}
    compact = _compact(folded)
    found: Dict[str, str] = {}
    for term in terms:
        if term.key not in found and _term_hit(term, visible, folded, compact, strict, assume_context):
            found[term.key] = term.shown
    if len(found) < 2:
        return found

    present = [t for t in terms if t.key in found and t.kind != "common"
               and (t.folded in folded or (t.compact and t.compact in compact))]
    kept: Dict[str, str] = {}
    for key, shown in found.items():
        own = [t for t in terms if t.key == key]
        # Longer names of other found entries that contain one of this entry's names.
        longer = [t for t in present if t.key != key and any(
            len(t.folded) > len(o.folded) and _compact(o.folded) in _compact(t.folded) for o in own)]
        if not longer:
            kept[key] = shown
            continue
        # Blank out the longer names in any spacing or hyphenation, then look for this entry again.
        masked = folded
        for t in sorted(longer, key=lambda t: -len(t.folded)):
            masked = re.sub(r"\W*".join(re.escape(ch) for ch in _compact(t.folded)), " ", masked)
        masked_compact = _compact(masked)
        if any(_term_hit(o, visible, masked, masked_compact, strict, assume_context) for o in own):
            kept[key] = shown
    return kept


def find_restricted_uses(text: Any) -> List[Dict[str, Any]]:
    """Every RESTRICTED_USES entry (legal, but banned on certain crops or uses) named in `text`, in list
    order, with the official restriction. These are not banned chemicals: callers add the restriction as
    information and never tell the farmer not to use the product at all."""
    found = _find_terms(_RESTRICTED_TERMS, text, strict=True, assume_context=True)
    out = []
    for key, shown in found.items():
        info = RESTRICTED_USES.get(key, {})
        out.append({"key": key, "chemical": info.get("chemical") or key.title(), "matched_term": shown,
                    "restriction": info.get("restriction", ""), "notification_ref": info.get("notification_ref", "")})
    return out
