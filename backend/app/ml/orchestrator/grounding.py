"""
AgriMind AI — Answer Grounding Checks (agent path)
Deterministic checks on an LLM-written answer before it reaches the farmer:

1. Quantities: every agronomic quantity in the answer (a number attached to kg, g, quintal, tonne,
   ml, litre, bags, ₹/Rs/rupees or %) must match a number in this answer's tool results, the
   farmer's message or the app context block.
2. Chemicals: every pesticide active ingredient or chemical class the answer names must appear in
   this answer's tool results (a banned chemical may also come from the farmer's own message: the
   answer may warn about it, and the banned-chemical notice is appended anyway).
3. Tool names: internal function names (check_pesticide_safety, ...) are replaced by plain words.

What counts as a match (quantities). A source number s grounds an answer value v when v equals s,
or s converted by ONE of these, after rounding:
- hectare <-> acre (x2.471, /2.471) for kg, litre and rupee values: tools report soil values per
  hectare, farmers think in acres;
- a fraction shown as a percentage (0.767 -> 76.7 %) for % values;
- a unit change implied by the answer's own unit (kg <-> g, kg <-> quintal, kg <-> tonne, L <-> ml);
- a tool bag count times the bag size (19 bags of urea -> 855 kg; 45 kg urea / 50 kg other bags).
Rounding: v may be s rounded down or up to a whole number, to 1 or 2 decimals, or to 2 or 3
significant figures (326.1 -> 330; 1,34,100 -> 1.34 lakh), or within 0.5 % of it (float noise).
Two conversions are never chained, and the model's own arithmetic (sums, per-acre splits of a total,
new doses) is not accepted: rule 3 of the system prompt asks for figures exactly as the tools give
them. Allowed without a source: 45 and 50 (kg, the bag sizes the prompt tells the model to use),
15 (litres, the standard knapsack) and 1 kg / 1 L (the unit in "2 g per 1 L").

What is NOT checked, to avoid false positives on ordinary advice: numbers without one of the units
above (dates, days after sowing, step counts, temperatures in °C, cm depths, areas in acres or
hectares), and percentages next to humidity, moisture, germination, flowering or cover words.
This is a heuristic: a coincidental match with some tool number lets an invented figure through,
so it narrows ungrounded numbers but does not prove grounding. Chemicals are matched against a
fixed vocabulary (the treatment database plus COMMON_PESTICIDE_TERMS below); a name outside it is
not detected. Devanagari digits and common Hindi/Marathi unit words are handled; Devanagari
chemical names are covered only for banned chemicals (banned_matcher).
"""

import math
import re
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from app.ml.treatment_advisor import APPROVED_PESTICIDES, ORGANIC_REMEDIES
from app.ml.treatment_advisor.registry import registered_active_names
from app.ml.treatment_advisor.banned_matcher import find_banned_chemicals, fold_text

# ─── Quantity Patterns ───────────────────────────────────────────────────────

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

ACRE_PER_HA = 2.47105
UREA_BAG_KG = 45.0
OTHER_BAG_KG = 50.0
_ALWAYS_GROUNDED = {"mass": {1.0, UREA_BAG_KG, OTHER_BAG_KG}, "volume": {1.0, 15.0}}

# (kind, scale to the kind's base unit) per unit spelling; base units: kg, litre, bag, rupee, percent.
_UNITS: Dict[str, Tuple[str, float]] = {}
for _spellings, _kind, _scale in (
    (("kg", "kgs", "kilo", "kilos", "kilogram", "kilograms", "kilogramme", "kilogrammes",
      "किलो", "किलोग्राम", "किग्रा", "कि.ग्रा.", "किलोग्रॅम"), "mass", 1.0),
    (("g", "gm", "gms", "gram", "grams", "gramme", "grammes", "ग्राम", "ग्रॅम"), "mass", 0.001),
    (("mg", "milligram", "milligrams", "मिलीग्राम"), "mass", 0.000001),
    (("q", "qtl", "qtls", "quintal", "quintals", "क्विंटल", "क्विंटल्स"), "mass", 100.0),
    (("t", "tonne", "tonnes", "ton", "tons", "टन"), "mass", 1000.0),
    (("l", "lt", "ltr", "ltrs", "litre", "litres", "liter", "liters", "लीटर", "लिटर"), "volume", 1.0),
    (("ml", "millilitre", "millilitres", "milliliter", "milliliters", "मिली", "मि.ली.", "मिलीलीटर", "मिलीलिटर"),
     "volume", 0.001),
    (("bag", "bags", "sack", "sacks", "बोरी", "बोरियां", "बोरियाँ", "बोरियों", "बैग", "पोती", "पोत्या",
      "गोणी", "गोण्या", "थैली", "थैले"), "bags", 1.0),
    (("rupees", "rupee", "rs", "rs.", "inr", "रुपये", "रुपए", "रुपया", "रु", "रु."), "currency", 1.0),
    (("%", "percent", "per cent", "प्रतिशत", "टक्के"), "percent", 1.0),
):
    for _s in _spellings:
        _UNITS[_s] = (_kind, _scale)

_MULTIPLIER_WORDS = {"thousand": 1e3, "हजार": 1e3, "हज़ार": 1e3,
                     "lakh": 1e5, "lakhs": 1e5, "lac": 1e5, "lacs": 1e5, "लाख": 1e5,
                     "crore": 1e7, "crores": 1e7, "cr": 1e7, "करोड़": 1e7, "करोड": 1e7, "कोटी": 1e7}

_NUM = r"(?<!\w)(?<!\d\.)(\d{1,3}(?:,\d{2,3})+(?:\.\d+)?|\d+(?:\.\d+)?)(?![\d])"
_RANGE_SEP = r"\s*(?:-|–|—|to|से|ते)\s*"
_NUM_RANGE = _NUM + r"(?:" + _RANGE_SEP + _NUM + r")?"
# A unit must not run on into a longer word: ASCII letters for Latin units, Devanagari letters and
# signs (not the danda) for Devanagari units.
_UNIT_END = r"(?![A-Za-zऀ-ॣ०-ॿ])"


def _alternation(words: Iterable[str]) -> str:
    return "|".join(re.escape(w) for w in sorted(set(words), key=len, reverse=True))


_MULT_ALT = _alternation(_MULTIPLIER_WORDS)
_CURRENCY_PREFIX = r"(?:₹|(?<![A-Za-z])(?:rs|inr)\.?|रु\.?)"
_SUFFIX_QUANTITY = re.compile(
    _NUM_RANGE + r"\s*-?\s*(?:(" + _MULT_ALT + r")\s*)?(" + _alternation(_UNITS) + r")" + _UNIT_END,
    re.IGNORECASE,
)
_PREFIX_CURRENCY = re.compile(
    _CURRENCY_PREFIX + r"\s*" + _NUM_RANGE + r"(?:\s*(" + _MULT_ALT + r")" + _UNIT_END + r")?",
    re.IGNORECASE,
)
_ANY_NUMBER = re.compile(r"(?<![\d.])(\d{1,3}(?:,\d{2,3})+(?:\.\d+)?|\d+(?:\.\d+)?)")
_BAG_COUNT_IN_TEXT = re.compile(r"(\d+(?:\.\d+)?)\s*bags?\b", re.IGNORECASE)
# A percentage near these words is weather, soil or crop-stage advice, not a dose or a confidence.
_PERCENT_EXEMPT = re.compile(
    r"humid|moisture|\brh\b|germinat|flower|emergence|canopy|cover|shade|relative|"
    r"आर्द्रता|नमी|ओलावा|अंकुरण|फूल|फुलोरा",
    re.IGNORECASE,
)


def _to_float(raw: str) -> Optional[float]:
    try:
        value = float(raw.replace(",", ""))
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def extract_quantities(text: str) -> List[Dict[str, Any]]:
    """[{value, kind, unit_scale, snippet}] for each number with an agronomic unit (both ends of a
    range). value is in the unit the answer wrote (lakh/crore already applied)."""
    norm = (text or "").translate(_DEVANAGARI_DIGITS)
    found: List[Dict[str, Any]] = []
    taken: List[Tuple[int, int]] = []

    def add(m: "re.Match[str]", numbers: List[Optional[str]], mult_word: Optional[str], kind: str, scale: float):
        if any(s < m.end() and m.start() < e for s, e in taken):
            return
        if kind == "percent":
            window = norm[max(0, m.start() - 30): m.end() + 30]
            if _PERCENT_EXEMPT.search(window):
                return
        taken.append((m.start(), m.end()))
        mult = _MULTIPLIER_WORDS.get((mult_word or "").lower(), 1.0)
        for raw in numbers:
            value = _to_float(raw) if raw else None
            if value is not None:
                found.append({"value": value * mult, "kind": kind, "unit_scale": scale,
                              "snippet": " ".join(m.group(0).split())})

    for m in _PREFIX_CURRENCY.finditer(norm):
        add(m, [m.group(1), m.group(2)], m.group(3), "currency", 1.0)
    for m in _SUFFIX_QUANTITY.finditer(norm):
        unit = m.group(4).lower()
        kind, scale = _UNITS.get(unit) or _UNITS.get(m.group(4), ("", 1.0))
        if kind:
            add(m, [m.group(1), m.group(2)], m.group(3), kind, scale)
    return found


# ─── Source Numbers ──────────────────────────────────────────────────────────

def _walk(value: Any, key: str, numbers: Set[float], bag_counts: Set[float]) -> None:
    if isinstance(value, bool) or value is None:
        return
    if isinstance(value, (int, float)):
        if math.isfinite(value):
            numbers.add(float(value))
            if key == "bags":
                bag_counts.add(float(value))
    elif isinstance(value, str):
        add_text_numbers(value, numbers, bag_counts)
    elif isinstance(value, dict):
        for k, v in value.items():
            _walk(v, str(k), numbers, bag_counts)
    elif isinstance(value, (list, tuple)):
        for v in value:
            _walk(v, key, numbers, bag_counts)


def add_text_numbers(text: str, numbers: Set[float], bag_counts: Set[float]) -> None:
    norm = (text or "").translate(_DEVANAGARI_DIGITS)
    for m in _ANY_NUMBER.finditer(norm):
        value = _to_float(m.group(1))
        if value is not None:
            numbers.add(value)
    for q in extract_quantities(norm):  # '₹1.2 lakh' in a source counts as 120000 as well
        numbers.add(q["value"])
    for m in _BAG_COUNT_IN_TEXT.finditer(norm):
        value = _to_float(m.group(1))
        if value is not None:
            bag_counts.add(value)


def source_numbers(tool_results: Iterable[Any], texts: Iterable[str]) -> Tuple[Set[float], Set[float]]:
    """(every number, bag counts) in the tool results and the given texts (farmer message, context)."""
    numbers: Set[float] = set()
    bag_counts: Set[float] = set()
    for result in tool_results:
        _walk(result, "", numbers, bag_counts)
    for text in texts:
        add_text_numbers(text, numbers, bag_counts)
    return numbers, bag_counts


# ─── Matching ────────────────────────────────────────────────────────────────

def _sig_round(x: float, digits: int) -> float:
    if x == 0:
        return 0.0
    return round(x, digits - 1 - int(math.floor(math.log10(abs(x)))))


def _matches(v: float, s: float) -> bool:
    if math.isclose(v, s, rel_tol=0.005, abs_tol=1e-9):
        return True
    roundings = {math.floor(s), math.ceil(s), round(s, 1), round(s, 2), _sig_round(s, 2), _sig_round(s, 3)}
    return any(math.isclose(v, r, rel_tol=1e-9, abs_tol=1e-9) for r in roundings)


def _unit_factors(kind: str, unit_scale: float) -> List[float]:
    """Factors that turn a source number into the answer's unit: the identity, hectare <-> acre, and
    a change between the answer's unit and the kind's other common units."""
    factors = [1.0]
    if kind in ("mass", "volume", "currency"):  # per hectare <-> per acre
        factors += [ACRE_PER_HA, 1.0 / ACRE_PER_HA]
    if kind == "mass":
        for other in (0.001, 1.0, 100.0, 1000.0):  # g, kg, quintal, tonne
            if not math.isclose(other, unit_scale):
                factors.append(other / unit_scale)
    elif kind == "volume":
        for other in (0.001, 1.0):  # ml, litre
            if not math.isclose(other, unit_scale):
                factors.append(other / unit_scale)
    return factors


def is_grounded(q: Dict[str, Any], numbers: Set[float], bag_counts: Set[float]) -> bool:
    v, kind, scale = q["value"], q["kind"], q["unit_scale"]
    if v == 0 or v in _ALWAYS_GROUNDED.get(kind, ()):
        return True
    candidates = [s * f for s in numbers for f in _unit_factors(kind, scale)]
    if kind == "percent":
        candidates += [s * 100.0 for s in numbers if 0 < abs(s) <= 1]
    if kind == "mass":
        candidates += [b * size / scale for b in bag_counts for size in (UREA_BAG_KG, OTHER_BAG_KG)]
    return any(_matches(v, c) for c in candidates)


def ungrounded_quantities(answer: str, tool_results: Iterable[Any], texts: Iterable[str]) -> List[str]:
    """Snippets ('112 kg', '₹2,500') of answer quantities that match no source number; [] if all match."""
    quantities = extract_quantities(answer)
    if not quantities:
        return []
    numbers, bag_counts = source_numbers(tool_results, texts)
    out: List[str] = []
    for q in quantities:
        if not is_grounded(q, numbers, bag_counts) and q["snippet"] not in out:
            out.append(q["snippet"])
    return out


# ─── Chemical Names ──────────────────────────────────────────────────────────

# Well-known pesticide active ingredients and chemical classes that are NOT in AgriMind's treatment
# database, so that an answer naming them from the model's own knowledge is caught. Real, widely sold
# names only; deliberately modest. Nutrient words (sulphur, copper, zinc) are left out because
# fertilizer advice uses them.
COMMON_PESTICIDE_TERMS: Tuple[str, ...] = (
    # chemical classes
    "triazole", "triazoles", "strobilurin", "strobilurins", "neonicotinoid", "neonicotinoids",
    "organophosphate", "organophosphates", "organophosphorus", "pyrethroid", "pyrethroids", "carbamate",
    "carbamates", "dithiocarbamate", "dithiocarbamates", "benzimidazole", "diamide", "diamides",
    # fungicides and bactericides
    "propiconazole", "tebuconazole", "difenoconazole", "hexaconazole", "azoxystrobin", "pyraclostrobin",
    "trifloxystrobin", "kresoxim-methyl", "carbendazim", "thiophanate-methyl", "metalaxyl", "cymoxanil",
    "fosetyl", "dimethomorph", "captan", "thiram", "zineb", "ziram", "propineb", "chlorothalonil",
    "copper oxychloride", "copper hydroxide", "tricyclazole", "validamycin", "kasugamycin",
    "streptocycline", "streptomycin", "isoprothiolane",
    # insecticides and acaricides
    "imidacloprid", "thiamethoxam", "acetamiprid", "clothianidin", "dinotefuran", "chlorantraniliprole",
    "cyantraniliprole", "flubendiamide", "emamectin benzoate", "emamectin", "abamectin", "spinosad",
    "spinetoram", "indoxacarb", "fipronil", "cypermethrin", "lambda-cyhalothrin", "deltamethrin",
    "bifenthrin", "fenvalerate", "acephate", "profenofos", "quinalphos", "dimethoate", "malathion",
    "triazophos", "buprofezin", "pymetrozine", "diafenthiuron", "spiromesifen", "fenpyroximate",
    "propargite", "novaluron", "lufenuron", "flonicamid", "cartap hydrochloride", "cartap", "thiodicarb",
    # herbicides
    "glyphosate", "glufosinate", "atrazine", "pendimethalin", "butachlor", "pretilachlor", "metribuzin",
    "oxyfluorfen", "bispyribac", "imazethapyr", "2,4-d",
)


# Registered "actives" that are ordinary words in fertilizer or general advice: not treated as chemical names.
_GENERIC_ACTIVE = re.compile(r"^(?:sulph|sulf|copper|zinc|lime|mineral|oil|neem|potassium|calcium|boron|"
                             r"magnesium|iron|gibberellic|humic|seaweed)", re.IGNORECASE)


def _ingredient_terms() -> List[str]:
    terms: List[str] = []
    for product in APPROVED_PESTICIDES:
        for part in str(product.get("active_ingredient") or "").split("+"):
            name = re.sub(r"-[A-Za-z]$", "", " ".join(part.split()))
            terms.append(name)
    for remedy in ORGANIC_REMEDIES:
        # 'Neem Oil 10,000 PPM (Azadirachtin 1%)' -> 'Neem Oil', 'Azadirachtin'
        name = str(remedy.get("name") or "")
        terms.append(re.split(r"\s*[\d(]", name, maxsplit=1)[0])
        terms += re.findall(r"\(([A-Za-z][A-Za-z ]+?)\s+\d", name)
    terms += COMMON_PESTICIDE_TERMS
    # Every active ingredient in the official CIB&RC registered-use lists: naming one is only allowed when a
    # tool result (find_registered_pesticides, check_tank_mix, ...) returned it.
    # Banned/restricted ones are left to the banned-chemical rule below (a farmer may name them).
    terms += [t for t in registered_active_names()
              if not _GENERIC_ACTIVE.search(t) and not find_banned_chemicals(t)]
    out: List[str] = []
    for term in terms:
        folded = fold_text(" ".join(term.split()))
        if len(folded) >= 4 and folded not in out and folded not in ("sulfur", "sulphur", "copper"):
            out.append(folded)
    return out


CHEMICAL_TERMS: List[str] = _ingredient_terms()
_TERM_PATTERNS = [
    (t, re.compile(r"(?<![a-z0-9])" + r"[\s-]*".join(re.escape(w) for w in re.split(r"[\s-]+", t))
                   + r"(?![a-z0-9])"))
    for t in CHEMICAL_TERMS
]


def _flatten_text(value: Any) -> str:
    if isinstance(value, dict):
        return " ".join(f"{k} {_flatten_text(v)}" for k, v in value.items())
    if isinstance(value, (list, tuple)):
        return " ".join(_flatten_text(v) for v in value)
    return "" if value is None else str(value)


# Devanagari words that look like a transliterated pesticide name (common active-ingredient endings:
# -zeb, -zole/-conazole, -fos/-phos, -thrin, -prid/-mid, -carb, -azim, -fen, -mate, -thion, -nil, -xyl,
# -ron, -zine, -lor, -tin, -mycin). The vocabulary check above reads Latin script only, so in Hindi/Marathi
# answers these must be written in English letters (prompt rule 13); a word like this means the rule was
# not followed and the chemical could not be checked. Words of 5 letters or fewer are ignored.
_DEVANAGARI_WORD = re.compile(r"[ऀ-ॿ]+")
_DEVANAGARI_CHEMICAL_ENDINGS = re.compile(
    r"(?:जेब|ज़ेब|जोल|ज़ोल|कोनाजोल|कोनाज़ोल|फॉस|फोस|फ़ॉस|फ़ोस|थ्रिन|थ्रीन|प्रिड|मिड|कार्ब|डाजिम|ज़िम|जिम|"
    r"फेन|फ़ेन|मेट|थियॉन|थियान|थिऑन|निल|क्सिल|ज़िल|रॉन|रोन|जीन|ज़ीन|ज़िन|जिन|क्लोर|लोर|टिन|मायसिन|क्साम|फोसेट|फ़ोसेट|झोल|झिन|झीन|यूरान|युरान|फ्यूरान)$")


# Ordinary loanwords and place names that happen to share an ending (IMD "bulletin", Bengaluru...).
_DEVANAGARI_NOT_CHEMICAL = {
    "बुलेटिन", "बुलेटीन", "बैंगलोर", "बेंगलोर", "बंगलोर", "बेंगळूर", "मंगलोर", "मैंगलोर", "बैंगलौर",
    "प्लेटिन", "कैंटीन", "मशीन", "क्लोरीन", "इंजिन", "इंजन", "डीजेल", "पेट्रोल",
}


def devanagari_chemical_words(text: str) -> List[str]:
    """Devanagari words in the text that look like transliterated pesticide names (heuristic)."""
    out: List[str] = []
    for word in _DEVANAGARI_WORD.findall(text or ""):
        if word in _DEVANAGARI_NOT_CHEMICAL:
            continue
        letters = re.sub(r"[ा-्ऀ-ःॢॣ]", "", word)  # without vowel signs
        if len(letters) >= 4 and len(word) >= 6 and _DEVANAGARI_CHEMICAL_ENDINGS.search(word) and word not in out:
            out.append(word)
    return out


def chemical_terms_in(text: str) -> Set[str]:
    """Vocabulary chemical names (folded) found in the text, plus the keys of banned chemicals named in it."""
    folded = fold_text(text or "")
    found = {term for term, pattern in _TERM_PATTERNS if pattern.search(folded)}
    found |= {f"banned:{c['key']}" for c in find_banned_chemicals(text or "")}
    return found


def ungrounded_chemicals(answer: str, tool_results: Iterable[Any], farmer_text: str) -> List[str]:
    """Chemical names in the answer that this answer's tool results do not contain. A banned chemical
    also counts as grounded when the farmer's own message names it."""
    results = list(tool_results)
    folded_answer = fold_text(answer)
    folded_sources = fold_text(" ".join(_flatten_text(r) for r in results))
    out: List[str] = []
    for term, pattern in _TERM_PATTERNS:
        if pattern.search(folded_answer) and not pattern.search(folded_sources):
            # a longer term already reported covers this one ('emamectin benzoate' -> 'emamectin')
            if not any(term in longer for longer in out):
                out.append(term)
    source_banned = {c["key"] for c in find_banned_chemicals(" ".join(_flatten_text(r) for r in results))}
    source_banned |= {c["key"] for c in find_banned_chemicals(farmer_text)}
    for c in find_banned_chemicals(answer, strict_common_words=True):
        if c["key"] not in source_banned and c["chemical"].lower() not in out:
            out.append(c["chemical"].lower())
    return out


# ─── Tool-Name Scrub ─────────────────────────────────────────────────────────

TOOL_PLAIN_NAMES: Dict[str, str] = {
    "recommend_crops": "crop recommendation",
    "fertilizer_plan": "fertilizer plan",
    "check_pesticide_safety": "pesticide safety check",
    "recommend_treatment": "treatment recommendation",
    "find_registered_pesticides": "registered pesticide lookup",
    "check_tank_mix": "tank-mix check",
    "lookup_crop_disease": "crop disease lookup",
    "get_growth_guide": "crop growth guide",
    "estimate_crop_economics": "crop profit estimate",
    "search_knowledge_base": "document library search",
}
_TOOL_NAME = re.compile(
    r"(?:\b(the)\s+)?[`'\"*]*\b(" + "|".join(re.escape(n) for n in TOOL_PLAIN_NAMES) + r")\b(?:\(\))?[`'\"*]*"
    r"(?:\s+(?:tool|function))?",
    re.IGNORECASE,
)


def scrub_tool_names(text: str) -> Tuple[str, int]:
    """(text with internal tool names replaced by plain words, number of replacements)."""
    def repl(m: "re.Match[str]") -> str:
        plain = f"AgriMind {TOOL_PLAIN_NAMES[m.group(2).lower()]}"
        return f"{m.group(1)} {plain}" if m.group(1) else plain
    return _TOOL_NAME.subn(repl, text or "")
