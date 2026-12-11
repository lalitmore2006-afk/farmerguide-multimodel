"""
AgriMind AI — Registered pesticide uses (CIB&RC Major Uses) and tank-mix checks

Reads ``data/cibrc/major_uses.json`` (built by ``ml_training/build_cibrc_major_uses.py`` from the official
CIB&RC "Major Uses of Pesticides" lists) and answers three questions, all deterministic:

1. ``find_registered_uses(crop, problem)``: which products are registered for this crop and pest/disease/weed,
   at what dose, spray-water volume and waiting period (PHI).
2. ``spray_plan(...)``: the same, converted into farmer units: amount per acre, for the farmer's area, and
   per 15 L knapsack tank. Quantities are computed **only** from rows whose a.i. dose agrees with the
   formulation dose × product strength (``check == "verified"``), or from rows printed as a spray
   concentration (% or per litre). Every other row is shown "as printed — confirm on the label".
3. ``check_tank_mix(products, crop)``: can these products go in one tank? Banned/restricted status, crop
   registration, registered ready-mixes, the type matrix and the specific incompatibilities in the MANAGE
   DAESI study material (Table 2 p.282, p.229–231), plus the jar test and mixing order. The answer is never
   "100 % safe": the label and a jar test decide.

No DB access. The data file loads lazily on first use, under a lock.
"""

from __future__ import annotations

import json
import re
import threading
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from app.ml.treatment_advisor.banned_matcher import find_banned_chemicals, find_restricted_uses

DATA_PATH = Path(__file__).resolve().parents[3] / "data" / "cibrc" / "major_uses.json"
HA_PER_ACRE = 0.404686  # 1 acre = 0.404686 ha
DEFAULT_TANK_LITRES = 15.0

DAESI_SOURCE = {
    "title": "Revised Study Material on DAESI (Diploma in Agricultural Extension Services for Input Dealers)",
    "publisher": "National Institute of Agricultural Extension Management (MANAGE)",
    "url": "https://www.manage.gov.in/publications/eBooks/Revised%20DAESI%20Study%20Material.pdf",
}

# ─── Crop Names ──────────────────────────────────────────────────────────────
# canonical key -> names (English spellings, common Hindi/Marathi names in Latin and Devanagari).
CROP_NAMES: Dict[str, List[str]] = {
    "rice": ["rice", "paddy", "dhan", "chawal", "bhat", "धान", "चावल", "भात"],
    "wheat": ["wheat", "gehu", "gehun", "gahu", "गेहूं", "गेहूँ", "गहू"],
    "cotton": ["cotton", "kapas", "kapus", "bt cotton", "कपास", "कापूस"],
    "maize": ["maize", "corn", "makka", "maka", "मक्का", "मका"],
    "sugarcane": ["sugarcane", "ganna", "गन्ना", "ऊस"],
    "soybean": ["soybean", "soyabean", "soya", "सोयाबीन"],
    "tomato": ["tomato", "tamatar", "tomato", "टमाटर", "टोमॅटो", "टोमाटो"],
    "potato": ["potato", "aloo", "alu", "batata", "आलू", "बटाटा"],
    "onion": ["onion", "pyaz", "pyaj", "kanda", "प्याज", "कांदा"],
    "chilli": ["chilli", "chillies", "chili", "chilies", "mirchi", "mirch", "मिर्च", "मिरची"],
    "brinjal": ["brinjal", "eggplant", "baingan", "vangi", "बैंगन", "वांगी", "वांगे"],
    "okra": ["okra", "bhindi", "bhendi", "lady finger", "ladies finger", "भिंडी", "भेंडी"],
    "cabbage": ["cabbage", "patta gobhi", "kobi", "पत्ता गोभी", "पत्तागोभी", "कोबी"],
    "cauliflower": ["cauliflower", "phool gobhi", "phulkobi", "फूलगोभी", "फूल गोभी", "फुलकोबी"],
    "cucumber": ["cucumber", "kheera", "khira", "kakdi", "खीरा", "काकडी"],
    "chickpea": ["chickpea", "chick pea", "bengal gram", "gram", "chana", "harbhara", "चना", "हरभरा"],
    "pigeonpea": ["pigeon pea", "pigeonpea", "red gram", "arhar", "tur", "toor", "अरहर", "तूर"],
    "blackgram": ["black gram", "blackgram", "urad", "udid", "उड़द", "उडद"],
    "greengram": ["green gram", "greengram", "moong", "mung", "mungbean", "मूंग", "मूग"],
    "groundnut": ["groundnut", "ground nut", "peanut", "moongfali", "shengdana", "मूंगफली", "भुईमूग"],
    "mustard": ["mustard", "rapeseed", "sarson", "rai", "mohari", "सरसों", "मोहरी"],
    "sorghum": ["sorghum", "jowar", "jwari", "ज्वार", "ज्वारी"],
    "pearl millet": ["pearl millet", "bajra", "bajri", "बाजरा", "बाजरी"],
    "grape": ["grape", "grapes", "angoor", "draksha", "अंगूर", "द्राक्ष"],
    "mango": ["mango", "aam", "amba", "आम", "आंबा"],
    "banana": ["banana", "kela", "keli", "केला", "केळी"],
    "pomegranate": ["pomegranate", "anar", "dalimb", "अनार", "डाळिंब"],
    "citrus": ["citrus", "orange", "mandarin", "mandarins", "lime", "lemon", "santra", "mosambi", "संतरा", "संत्रा"],
    "apple": ["apple", "seb", "सेब"],
    "tea": ["tea", "chai", "चाय"],
    "coffee": ["coffee"],
    "cumin": ["cumin", "jeera", "jira", "जीरा", "जिरे"],
    "pea": ["pea", "peas", "green pea", "matar", "वाटाणा", "मटर"],
    "cowpea": ["cow pea", "cowpea", "lobia", "chavali", "चवळी", "लोबिया"],
    "barley": ["barley", "jau", "जौ"],
    "sunflower": ["sunflower", "surajmukhi", "सूरजमुखी", "सूर्यफूल"],
    "sesame": ["sesamum", "sesame", "til", "तिल", "तीळ"],
    "jute": ["jute", "patson"],
    "tobacco": ["tobacco", "tambaku", "तंबाकू", "तंबाखू"],
    "watermelon": ["watermelon", "tarbooz", "kalingad", "तरबूज", "कलिंगड"],
    "coconut": ["coconut", "nariyal", "naral", "नारियल", "नारळ"],
    "cardamom": ["cardamom", "elaichi", "इलायची", "वेलची"],
    "french bean": ["french bean", "french beans", "rajma"],
    "bitter gourd": ["bitter gourd", "bittergourd", "karela", "karle", "करेला", "कारले"],
    "bottle gourd": ["bottle gourd", "lauki", "dudhi", "लौकी", "दुधी"],
    "castor": ["castor", "arandi", "erandi", "अरंडी", "एरंडी"],
    "safflower": ["safflower", "kardai", "करडई"],
    "guava": ["guava", "amrud", "peru", "अमरूद", "पेरू"],
    "rose": ["rose", "gulab", "गुलाब"],
}
# Other crops whose names contain one of the names above: matched first so they are never read as that
# crop ('sweet potato' is not potato, 'horse gram' is not chickpea), and never resolved.
OTHER_CROPS = ["sweet potato", "shakarkand", "horse gram", "kulthi", "moth bean", "cluster bean", "lima bean",
               "broad bean", "ridge gourd", "sponge gourd", "snake gourd", "ash gourd", "sweet orange",
               "sugar beet", "water chestnut", "elephant foot yam", "pea nut butter"]
_OTHER = "_other"
_CROP_TERMS: List[Tuple[str, str]] = sorted(
    [(name.lower(), key) for key, names in CROP_NAMES.items() for name in names]
    + [(name, _OTHER) for name in OTHER_CROPS],
    key=lambda t: -len(t[0]))


def _word_re(term: str) -> re.Pattern:
    body = r"[\s-]*".join(re.escape(w) for w in term.split())
    return re.compile(r"(?<![a-z0-9ऀ-ॿ])" + body + r"(?![a-z0-9ऀ-ॿ])")


_CROP_PATTERNS = [(_word_re(t), key) for t, key in _CROP_TERMS]


def crop_keys_in(text: Any) -> Set[str]:
    """Canonical crops named in a text, longest names first ('black gram' is not also 'gram')."""
    s = " ".join(str(text or "").lower().split())
    found: Set[str] = set()
    for pattern, key in _CROP_PATTERNS:
        if pattern.search(s):
            found.add(key)
            s = pattern.sub(" # ", s)
    return found - {_OTHER}


def resolve_crop(name: Any) -> Optional[str]:
    """The canonical crop for a farmer's crop name, or None (never another crop)."""
    raw = " ".join(str(name or "").lower().replace("_", " ").split())
    if not raw or len(raw) > 60:
        return None
    raw = re.sub(r"\b(crop|crops|field|farm|plants?|plantation|orchard|nursery)\b", " ", raw)
    raw = " ".join(raw.split())
    forms = [raw]
    if raw.endswith("oes"):
        forms.append(raw[:-2])
    if raw.endswith("ies"):
        forms += [raw[:-3] + "y", raw[:-2]]
    if raw.endswith("s") and not raw.endswith("ss"):
        forms.append(raw[:-1])
    for form in forms:
        for term, key in _CROP_TERMS:
            if form == term:
                return None if key == _OTHER else key
    # 'transplanted rice' -> rice, but never part of a longer name ('sweet potato' is not potato)
    s = raw
    keys: Set[str] = set()
    for pattern, key in _CROP_PATTERNS:
        if pattern.search(s):
            keys.add(key)
            s = pattern.sub(" ", s)
    if _OTHER in keys:
        return None
    leftover = set(re.findall(r"[a-z\u0900-\u097f]+", s)) - {"transplanted", "direct", "seeded", "irrigated",
                                                              "rainfed", "hybrid", "bt", "summer", "kharif", "rabi"}
    return next(iter(keys)) if len(keys) == 1 and not leftover else None


# ─── Pest Names ──────────────────────────────────────────────────────────────
# farmer words -> English pest names used in the official lists.
PEST_ALIASES: Dict[str, List[str]] = {
    "aphid": ["mava", "maava", "mahu", "chepa", "मावा", "माहू", "चेपा", "एफिड"],
    "whitefly": ["white fly", "safed makhi", "pandhari mashi", "सफेद मक्खी", "पांढरी माशी", "व्हाइटफ्लाई"],
    "jassid": ["leafhopper", "leaf hopper", "tudtude", "tudtudi", "हरा फुदका", "तुडतुडे"],
    "thrips": ["fulkide", "thrip", "फुलकिडे", "थ्रिप्स", "थ्रिप्स"],
    "bollworm": ["boll worm", "bond ali", "bondali", "sundi", "बोंड अळी", "बोंडअळी", "सुंडी"],
    "fruit borer": ["fal pokharnari ali", "फळ पोखरणारी अळी", "फल छेदक"],
    "stem borer": ["khod kida", "tana chhedak", "तना छेदक", "खोडकिडा"],
    "mite": ["mites", "kolhi", "lal kolhi", "कोळी", "माइट"],
    "termite": ["white ant", "deemak", "udai", "वाळवी", "दीमक", "उधई"],
    "weed": ["weeds", "khar patwar", "kharpatwar", "खरपतवार", "तण"],
    "powdery mildew": ["bhuri", "bhuri rog", "भुरी", "चूर्णिल आसिता"],
    "downy mildew": ["kevda", "केवडा", "मृदुरोमिल आसिता"],
    "blast": ["karpa", "करपा", "झोंका", "ब्लास्ट"],
    "wilt": ["mar rog", "उकठा", "मर रोग"],
    "fall armyworm": ["faw", "lashkari ali", "लष्करी अळी"],
    "brown plant hopper": ["bph", "brown planthopper", "tapkiri tudtude"],
}
_STOP = {"the", "of", "in", "on", "and", "a", "an", "my", "for", "attack", "problem", "pest", "disease", "control",
         "infestation", "insect", "insects", "kida", "rog", "keeda"}


def _singular(word: str) -> str:
    if len(word) > 3 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith("es") and word[-3] in "sxh":
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def _tokens(text: Any) -> List[str]:
    return [_singular(w) for w in re.findall(r"[a-z0-9]+", str(text or "").lower()) if w not in _STOP]


def problem_variants(problem: Any) -> List[List[str]]:
    """Token sequences to look for: the farmer's words plus the English names of any alias they used."""
    raw = " ".join(str(problem or "").lower().split())[:120]
    variants: List[List[str]] = []
    for english, aliases in PEST_ALIASES.items():
        if any(_word_re(a.lower()).search(raw) for a in aliases) or _word_re(english).search(raw):
            variants.append(_tokens(english))
            variants += [_tokens(a) for a in aliases if re.fullmatch(r"[a-z ]+", a)]
    own = _tokens(raw)
    if own:
        variants.insert(0, own)
    out: List[List[str]] = []
    for v in variants:
        if v and v not in out:
            out.append(v)
    return out


def _matches_seq(item_tokens: List[str], query: List[str]) -> bool:
    """True if the query tokens appear as consecutive whole words of the item, or as consecutive words
    whose letters join up ('boll worm' ~ 'bollworm', 'whitefly' ~ 'white fly')."""
    if not query:
        return False
    n = len(query)
    for i in range(len(item_tokens) - n + 1):
        if item_tokens[i:i + n] == query:
            return True
    joined_q = "".join(query)
    for i in range(len(item_tokens)):
        acc = ""
        for j in range(i, min(i + 4, len(item_tokens))):
            acc += item_tokens[j]
            if acc == joined_q:
                return True
            if len(acc) >= len(joined_q):
                break
    return False


def target_matches(problem: Any, target: str, category: str) -> bool:
    variants = problem_variants(problem)
    if category == "herbicide" and any(v in (["weed"], ["weed", "control"]) for v in variants):
        return True
    tokens = _tokens(re.sub(r"[(),;&/]", " , ", target))
    return any(_matches_seq(tokens, v) for v in variants)


# ─── Data Loading ────────────────────────────────────────────────────────────
_lock = threading.Lock()
_state: Dict[str, Any] = {}


def _actives(product: str) -> List[str]:
    """'Azoxystrobin 8.3% + Mancozeb 66.7% WG' -> ['Azoxystrobin', 'Mancozeb']."""
    name = re.sub(r"\([^)]*\)", " ", product).replace("(", " ").replace(")", " ")
    out = []
    for part in re.split(r"\+", name):
        m = re.match(r"\s*(.*?)\s*\d+(?:\.\s?\d+)?\s*(?:%|g\s*/\s*l)", part, re.I)
        label = (m.group(1) if m else re.split(r"\s\d", part.strip())[0]).strip(" .,-")
        # Labels with notes ('Pre and post construction: Bifenthrin', '... @') are not active names.
        if label and re.search(r"[A-Za-z]", label) and len(label) <= 45 and not re.search(r"[:@]", label):
            out.append(" ".join(label.split()))
    return out


def active_key(name: Any) -> str:
    """Spelling-insensitive key: 'Thiophanate-methyl' and 'Thiophanatemethyl' -> 'thiophanatemethyl'."""
    return re.sub(r"[^a-z0-9]", "", str(name or "").lower())


def _load() -> Dict[str, Any]:
    if _state:
        return _state
    with _lock:
        if _state:
            return _state
        try:
            raw = json.loads(DATA_PATH.read_text(encoding="utf-8"))
            records = raw["records"]
        except (OSError, ValueError, KeyError):
            _state.update(available=False, records=[], meta={}, actives={})
            return _state
        actives: Dict[str, Dict[str, Any]] = {}
        for r in records:
            r["_actives"] = _actives(r["product"])
            r["_active_keys"] = [active_key(a) for a in r["_actives"]]
            # Rows for herbicide-tolerant varieties ('... Herbicide Tolerant Rice') would kill an ordinary
            # crop: they never match a crop name.
            r["_crops"] = set() if re.search(r"toleran", r["crop"], re.I) else crop_keys_in(r["crop"])
            for a, k in zip(r["_actives"], r["_active_keys"], strict=True):
                entry = actives.setdefault(k, {"name": a, "categories": set(), "all_categories": set(),
                                               "formulations": set(), "crops": set()})
                entry["all_categories"].add(r["category"])
                if len(r["_actives"]) == 1:
                    entry["categories"].add(r["category"])
                if r.get("formulation") and len(r["_actives"]) == 1:
                    entry["formulations"].add(r["formulation"])
                entry["crops"] |= r["_crops"]
        for entry in actives.values():
            if not entry["categories"]:
                entry["categories"] = set(entry["all_categories"])
        meta = {k: raw.get(k) for k in ("source", "source_url", "edition", "disclaimer")}
        _state.update(available=True, records=records, meta=meta, actives=actives)
        return _state


def is_available() -> bool:
    return bool(_load()["available"])


def source_info() -> Dict[str, Any]:
    return dict(_load()["meta"])


def registered_active_names() -> List[str]:
    """Display names of every active ingredient in the registered-use lists (for the grounding vocabulary)."""
    return sorted({v["name"] for v in _load()["actives"].values()})


_SALT_SUFFIX = re.compile(
    r"\s+(?:(?:di)?methyl\s+amine\s+salt|amine\s+salt|sodium\s+salt|sodium|ethyl\s+ester|potassium\s+salt|"
    r"isopropyl\s+ammonium|ammonium\s+salt|amine)$", re.IGNORECASE)


def base_active_names() -> List[str]:
    """Salt/ester forms reduced to the name farmers use: '2,4-D Amine salt' -> '2,4-D'."""
    out = set()
    for name in registered_active_names():
        base = _SALT_SUFFIX.sub("", name).strip()
        if base != name and len(active_key(base)) >= 3:
            out.add(re.sub(r"\s*,\s*", ",", base).strip(" ,"))
    return sorted(out)


def registered_crop_keys() -> List[str]:
    keys: Set[str] = set()
    for r in _load()["records"]:
        keys |= r["_crops"]
    return sorted(keys)


# ─── Quantities ──────────────────────────────────────────────────────────────
def _r(x: float) -> float:
    """Round for farmers: 2 significant figures below 10, 1 decimal below 100, whole numbers above."""
    if x < 10:
        return float(f"{x:.2g}") if x < 1 else round(x, 1)
    if x < 100:
        return round(x, 0)
    return float(round(x))


def _unit_pair(unit: str) -> Tuple[str, float]:
    """Per-hectare formulation unit -> (small unit, factor to it): 'L' -> ('ml', 1000)."""
    return {"ml": ("ml", 1.0), "g": ("g", 1.0), "L": ("ml", 1000.0), "kg": ("g", 1000.0)}[unit]


def _fmt_range(lo: float, hi: float, unit: str) -> str:
    a, b = _r(lo), _r(hi)
    num = lambda v: f"{v:g}"  # noqa: E731
    return f"{num(a)} {unit}" if a == b else f"{num(a)}–{num(b)} {unit}"


def quantities(rec: Dict[str, Any], area_acres: float = 1.0, tank_litres: float = DEFAULT_TANK_LITRES
               ) -> Optional[Dict[str, Any]]:
    """Farmer-unit quantities for a row, or None if the row's dose cannot be used for arithmetic."""
    liquid = (rec.get("formulation_unit") in ("ml", "L")) or (rec.get("formulation") in {
        "EC", "SC", "SL", "EW", "ME", "OD", "SE", "CS", "ZC", "AS", "ZW", "OL", "ES", "ZE", "DC", "EO"})
    if rec["check"] == "percent" and rec.get("percent_range") and rec["kind"] == "spray":
        lo, hi = rec["percent_range"]
        small = "ml" if liquid else "g"
        per_tank = (lo / 100 * tank_litres * 1000, hi / 100 * tank_litres * 1000)
        return {"basis": f"spray concentration {_fmt_range(lo, hi, '%')} of the product in water",
                "per_tank": _fmt_range(*per_tank, small), "per_litre": _fmt_range(lo * 10, hi * 10, small)}
    if rec["check"] == "per_litre" and rec.get("per_litre") and rec["kind"] == "spray":
        lo, hi, small = rec["per_litre"]
        return {"basis": "dose printed per litre of spray water",
                "per_litre": _fmt_range(lo, hi, small),
                "per_tank": _fmt_range(lo * tank_litres, hi * tank_litres, small)}
    if rec["check"] != "verified" or not rec.get("formulation_range"):
        return None
    if rec["kind"] not in ("spray", "granule_or_dust"):
        return None  # seed treatment (per kg seed) and per-plant/nursery doses are not per hectare
    water = rec.get("water_l_range")
    if rec["kind"] == "spray" and not _per_ha_water(rec.get("water_l") or "", water):
        return None  # water printed per tree/plant/m², or a low volume: the dose basis is not certain
    small, factor = _unit_pair(rec["formulation_unit"])
    f_lo, f_hi = (v * factor for v in rec["formulation_range"])
    per_acre = (f_lo * HA_PER_ACRE, f_hi * HA_PER_ACRE)
    total = (per_acre[0] * area_acres, per_acre[1] * area_acres)
    out: Dict[str, Any] = {
        "basis": "label dose per hectare, converted (1 acre = 0.4047 ha)",
        "per_hectare": _fmt_range(*_big_pair(f_lo, f_hi, small)),
        "per_acre": _fmt_range(*_big_pair(*per_acre, small)),
        "for_your_area": _fmt_range(*_big_pair(*total, small)),
        "area_acres": area_acres,
    }
    if rec["kind"] == "spray":
        w_acre = water[0] * HA_PER_ACRE
        tanks = w_acre / tank_litres
        per_tank = (per_acre[0] / tanks, per_acre[1] / tanks)
        out.update({
            "spray_water_per_acre": _fmt_range(water[0] * HA_PER_ACRE, water[1] * HA_PER_ACRE, "L"),
            "tank_litres": tank_litres,
            "tanks_per_acre": round(tanks, 1),
            "per_tank": _fmt_range(*per_tank, small),
            "tank_note": (f"Per-tank amount assumes the label's minimum water ({_r(w_acre):g} L per acre). "
                          "If you spray more water per acre, use more tanks; keep the total per acre the same."),
        })
    return out


_NOT_PER_HA = re.compile(r"tree|plant|vine|bush|hill|m2|m²|sq|/\s*l\b|per\s+l|litre\s*/|lit\s*/|ml|"
                         r"kg|seed|bag|drone|ulv", re.IGNORECASE)


def _per_ha_water(text: str, water: Optional[Sequence[float]]) -> bool:
    """True if the printed spray-water volume is a plain per-hectare figure of at least 100 L."""
    return bool(water) and water[0] >= 100 and not _NOT_PER_HA.search(text.split("(")[0])


def _big_pair(lo: float, hi: float, small: str) -> Tuple[float, float, str]:
    if hi >= 1000:
        return lo / 1000, hi / 1000, {"ml": "L", "g": "kg"}[small]
    return lo, hi, small


def _row_out(rec: Dict[str, Any], area_acres: float, tank_litres: float) -> Dict[str, Any]:
    q = quantities(rec, area_acres, tank_litres)
    row: Dict[str, Any] = {
        "product": rec["product"], "active_ingredients": rec["_actives"], "type": rec["category"],
        "ready_mix": rec["section"] == "combination", "crop_on_list": rec["crop"], "target_on_list": rec["target"],
        "application": rec["kind"],
        "waiting_period_days": rec.get("phi_days"),
        "as_printed": {"a_i_per_ha": rec["ai_dose"], "formulation_per_ha": rec["formulation_dose"],
                       "water_per_ha_litres": rec["water_l"], "waiting_period": rec["phi"]},
        "source_page": rec["page"], "source_list": f"CIB&RC Major Uses — {rec['category']}s",
    }
    if q:
        row["quantities"] = q
        row["dose_check"] = "verified" if rec["check"] == "verified" else "printed as spray concentration"
        if rec["kind"] == "granule_or_dust":
            row["note"] = "Granules/dust: applied dry, not mixed in a spray tank."
    else:
        row["dose_check"] = "as printed only — confirm the dose on the product label"
        if rec["kind"] == "seed_treatment":
            row["note"] = "Seed treatment: dose is per kg of seed as printed; not a spray."
        elif rec["kind"] == "granule_or_dust":
            row["note"] = "Granules/dust: applied dry, not mixed in a spray tank."
        elif rec["kind"] == "special":
            row["note"] = "Special use (per plant, nursery or soil drench): follow the label."
        else:
            row["note"] = "Dose not on a plain per-hectare basis in the list: follow the label."
    if re.search(r"directed|inter[\s-]*row|shielded", rec["crop"], re.I):
        row["note"] = (row.get("note", "") + " Directed spray only (between rows, not on the crop) — "
                       "see the crop text on the list.").strip()
    return row


# ─── Lookup ──────────────────────────────────────────────────────────────────
def _crop_match(rec: Dict[str, Any], crop_key: str) -> bool:
    return crop_key in rec["_crops"]


def find_registered_uses(crop: Any, problem: Any = None, category: Optional[str] = None,
                         active: Any = None) -> Dict[str, Any]:
    """Registered rows for a crop (and optionally a pest/disease/weed, type or active ingredient)."""
    state = _load()
    if not state["available"]:
        return {"status": "not_available", "message": "The registered-use list is not installed on this server."}
    crop_key = resolve_crop(crop)
    if not crop_key:
        return {"status": "not_available",
                "message": f"Crop not found in the official registered-use lists. Known crops: "
                           f"{', '.join(registered_crop_keys())}."}
    want_active = active_key(active) if active else None
    rows = []
    for rec in state["records"]:
        if not _crop_match(rec, crop_key):
            continue
        if category and rec["category"] != category:
            continue
        if want_active and not any(k == want_active or k.startswith(want_active) for k in rec["_active_keys"]):
            continue
        if problem and not target_matches(problem, rec["target"], rec["category"]):
            continue
        rows.append(rec)
    return {"status": "ok" if rows else "no_match", "crop": crop_key, "records": rows}


def _rank(rec: Dict[str, Any]) -> Tuple:
    usable = 0 if rec["check"] == "verified" else 1 if rec["check"] in ("percent", "per_litre") else 2
    return (usable, rec["kind"] != "spray", rec["section"] == "combination", rec["product"].lower())


def spray_plan(crop: Any, problems: Sequence[str], area_acres: float = 1.0, tank_litres: float = DEFAULT_TANK_LITRES,
               max_options: int = 6) -> Dict[str, Any]:
    """Registered options per problem with farmer-unit quantities, plus registered ready-mixes that cover
    two or more of the problems at once."""
    state = _load()
    if not state["available"]:
        return {"status": "not_available", "message": "The registered-use list is not installed on this server."}
    crop_key = resolve_crop(crop)
    if not crop_key:
        return {"status": "not_available",
                "message": "Crop not found in the official registered-use lists.",
                "known_crops": registered_crop_keys()}
    per_problem = []
    for problem in problems:
        found = find_registered_uses(crop_key, problem)
        recs = sorted(found.get("records", []), key=_rank)
        seen: Set[str] = set()
        options = []
        for rec in recs:
            key = rec["product"].lower()
            if key in seen or banned_actives(rec["_actives"]):
                continue
            seen.add(key)
            options.append(_row_out(rec, area_acres, tank_litres))
            if len(options) >= max_options:
                break
        per_problem.append({"problem": problem, "registered_options_found": len({r["product"].lower() for r in recs}),
                            "options": options})
    combined = []
    if len(problems) >= 2:
        for rec in sorted(state["records"], key=_rank):
            if rec["section"] != "combination" or not _crop_match(rec, crop_key) or banned_actives(rec["_actives"]):
                continue
            covered = [p for p in problems if target_matches(p, rec["target"], rec["category"])]
            if len(covered) >= 2 and all(c["product"] != rec["product"] for c in combined):
                row = _row_out(rec, area_acres, tank_litres)
                row["covers"] = covered
                combined.append(row)
            if len(combined) >= 4:
                break
    return {
        "status": "ok" if any(p["options"] for p in per_problem) else "no_match",
        "crop": crop_key, "area_acres": area_acres, "tank_litres": tank_litres,
        "by_problem": per_problem, "registered_ready_mixes_covering_several": combined,
        "source": _source_line(),
        "rules": [
            "Use only one product per pest/disease from this list; alternate products with different "
            "active ingredients between sprays.",
            "Respect the waiting period (days from the last spray to harvest).",
            "Rows marked 'as printed' could not be cross-checked: read the dose from the product label.",
            "Before putting two products in one tank, run the tank-mix check and a jar test.",
        ],
    }


def _source_line() -> str:
    meta = source_info()
    return (f"{meta.get('source')}, as on {meta.get('edition')} ({meta.get('source_url')}). "
            f"{meta.get('disclaimer')}")


def banned_actives(names: Iterable[str]) -> List[str]:
    return [c["chemical"] for n in names for c in find_banned_chemicals(n)]


# ─── Tank-Mix Check ──────────────────────────────────────────────────────────
VERDICT_ORDER = ["do_not_mix", "avoid", "test_first", "generally_compatible"]
VERDICT_TEXT = {
    "do_not_mix": "Do not mix",
    "avoid": "Avoid mixing",
    "test_first": "Mix only after a jar test",
    "generally_compatible": "Generally compatible — still do a jar test",
}

# DAESI Table 2 (p.282): general compatibility of agrochemical types.
TYPE_MATRIX: Dict[frozenset, str] = {
    frozenset({"fertilizer"}): "generally_compatible",
    frozenset({"insecticide", "fertilizer"}): "test_first",
    frozenset({"insecticide"}): "generally_compatible",
    frozenset({"herbicide", "fertilizer"}): "avoid",
    frozenset({"herbicide", "insecticide"}): "test_first",
    frozenset({"herbicide"}): "generally_compatible",
    frozenset({"fungicide", "fertilizer"}): "test_first",
    frozenset({"fungicide", "insecticide"}): "test_first",
    frozenset({"fungicide", "herbicide"}): "avoid",
    frozenset({"fungicide"}): "generally_compatible",
}

FERTILIZER_WORDS = ("urea", "dap", "mop", "potash", "npk", "19:19:19", "19 19 19", "13:0:45", "0:52:34", "12:61:0",
                    "potassium nitrate", "mono potassium phosphate", "monopotassium phosphate", "calcium nitrate",
                    "zinc sulphate", "zinc sulfate", "boron", "borax", "boric acid", "ferrous sulphate",
                    "magnesium sulphate", "micronutrient", "ammonium sulphate", "ammonium sulfate",
                    "water soluble fertilizer", "wsf", "fertilizer", "fertiliser", "khad", "खत", "खाद", "यूरिया")
ADJUVANT_WORDS = ("sticker", "spreader", "surfactant", "adjuvant", "wetting agent", "silicone", "silicon sticker",
                  "chipko", "teepol")

ORGANOPHOSPHATES = {"acephate", "chlorpyrifos", "dimethoate", "ethion", "fenitrothion", "malathion", "monocrotophos",
                    "phorate", "phosalone", "profenofos", "quinalphos", "triazophos", "diazinon", "dichlorvos",
                    "oxydemetonmethyl", "phenthoate", "fenthion", "pirimiphosmethyl", "chlorpyrifosmethyl",
                    "temephos", "methylparathion", "phosphamidon"}
SULFONYLUREAS = {"metsulfuron", "metsulfuronmethyl", "chlorimuron", "chlorimuronethyl", "sulfosulfuron",
                 "halosulfuron", "halosulfuronmethyl", "ethoxysulfuron", "pyrazosulfuron", "pyrazosulfuronethyl",
                 "bensulfuron", "bensulfuronmethyl", "iodosulfuron", "iodosulfuronmethylsodium", "mesosulfuron",
                 "mesosulfuronmethyl", "nicosulfuron", "triasulfuron", "azimsulfuron", "flazasulfuron",
                 "tribenuron", "tribenuronmethyl", "thifensulfuronmethyl", "orthosulfamuron"}
CARBAMATE_INSECTICIDES = {"carbofuran", "carbaryl", "carbosulfan", "thiodicarb", "methomyl", "fenobucarb", "propoxur"}

# Specific combinations named in DAESI (pp.229–231): (set A, set B, verdict, reason, page).
SPECIFIC_RULES: List[Tuple[Set[str], Set[str], str, str, int]] = [
    (SULFONYLUREAS, ORGANOPHOSPHATES, "avoid",
     "Sulfonylurea herbicides with organophosphate insecticides increase crop injury (phytotoxicity), "
     "reported in maize.", 231),
    ({"phorate"}, {"diuron", "monuron"}, "avoid",
     "Phorate increases the phytotoxicity of diuron/monuron in cotton.", 229),
    ({"propanil"}, ORGANOPHOSPHATES | CARBAMATE_INSECTICIDES, "avoid",
     "Propanil with carbamate/organophosphate insecticides increased crop injury in rice.", 230),
    ({"metribuzin"}, {"phorate"}, "avoid", "Metribuzin with phorate reduced soybean yield.", 230),
    ({"glyphosate"}, {"24d"}, "avoid",
     "Glyphosate with 2,4-D amine reduced glyphosate uptake in some perennial weeds (antagonism).", 229),
]
# Combinations DAESI (pp.229–231) gives as compatible, with the crop it names.
DOCUMENTED_COMPATIBLE: List[Tuple[str, str, str, int]] = [
    ("atrazine", "24d", "maize, sorghum", 231),
    ("pendimethalin", "chlorpyrifos", "groundnut", 231),
    ("isoproturon", "24d", "wheat", 231),
    ("atrazine", "metolachlor", "maize", 229),
    ("pendimethalin", "imazethapyr", "soybean", 229),
    ("mancozeb", "24d", "wheat", 230),
    ("atrazine", "urea", "maize", 230),
]

MIXING_ORDER = ["WP", "WDG", "DF", "SC", "EC", "SL", "adjuvant", "fertilizer"]
_ORDER_GROUP = {"WP": "WP", "WG": "WDG", "WDG": "WDG", "SG": "WDG", "SP": "WDG", "DF": "DF", "SC": "SC", "CS": "SC",
                "SE": "SC", "ZC": "SC", "OD": "SC", "FS": "SC", "EC": "EC", "EW": "EC", "ME": "EC", "DC": "EC",
                "SL": "SL", "AS": "SL", "ZW": "SL"}
JAR_TEST = [
    "Fill a glass jar half full with the same water you will spray with.",
    "Add the products one at a time, in the mixing order below, in the same proportion as in the tank; stir well.",
    "Shake gently and wait 30 minutes.",
    "Lumps, layers, heat or a strong smell mean the products are not compatible — do not mix them.",
]
GENERAL_RULES = [
    "Read every label first: follow any mixing instruction or warning printed on it.",
    "Do not mix different chemicals unless recommended (label, agriculture officer or KVK).",
    "Keep the tank agitated and spray immediately after mixing; never store a mixed spray.",
    "Use clean water (not muddy or alkaline).",
    "Use each product at its own label dose — mixing never means reducing or adding to the dose.",
]


def _has(keys: Set[str], k: str) -> bool:
    """True if `keys` contains active `k`; '24d' covers every 2,4-D salt or ester."""
    return any(q.startswith("24d") for q in keys) if k == "24d" else k in keys


def resolve_product(name: Any) -> Dict[str, Any]:
    """Classify one item the farmer wants to put in the tank."""
    text = " ".join(str(name or "").split())[:100]
    low = text.lower()
    item: Dict[str, Any] = {"input": text, "kind": "unknown", "actives": [], "categories": [], "formulation": None}
    code = re.search(r"\b(WP|WDG|WG|DF|SC|EC|SL|EW|ME|OD|SE|CS|ZC|SG|SP|AS|DC|FS)\b", text.upper())
    if code:
        item["formulation"] = code.group(1)
    found = find_banned_chemicals(text)
    banned = [b for b in found if not str(b["status"]).lower().startswith("restricted")]
    if banned:
        item.update(kind="banned", banned=[{"name": b["chemical"], "status": b["status"]} for b in banned])
        return item
    on_list = [{"name": b["chemical"], "status": b["status"]} for b in found]
    if any(_word_re(w).search(low) for w in ADJUVANT_WORDS):
        item.update(kind="adjuvant", categories=["adjuvant"])
        return item
    state = _load()
    stripped = re.sub(r"(?<![\w,])\d+(?:\.\d+)?\s*%?(?![\w,-])|\b(?:w/w|w/v)\b", " ", low)
    parts = [p for p in re.split(r"\+|\band\b", stripped) if p.strip()]
    matched: List[Dict[str, Any]] = []
    for part in parts:
        words = re.sub(r"\b(WP|WDG|WG|DF|SC|EC|SL|EW|ME|OD|SE|CS|ZC|SG|SP|AS|DC|FS|GR)\b", " ", part, flags=re.I)
        key = active_key(words)
        if len(key) < 4 and key != "24d":
            continue
        hit = state["actives"].get(key)
        if not hit:
            cands = [v for k, v in state["actives"].items() if k.startswith(key) and (len(key) >= 6 or key == "24d")]
            hit = min(cands, key=lambda v: len(v["name"])) if cands else None
        if hit:
            matched.append(hit)
    if matched:
        cats = sorted({c for h in matched for c in h["categories"]})
        item.update(kind="pesticide", actives=[h["name"] for h in matched], categories=cats,
                    _keys=[active_key(h["name"]) for h in matched],
                    registered_formulations=sorted({f for h in matched for f in h["formulations"]}))
        if on_list:
            item["restricted_list"] = on_list
        restricted = find_restricted_uses(text)
        if restricted:
            item["restricted"] = [{"name": r["chemical"], "restriction": r.get("restriction")} for r in restricted]
        return item
    if on_list:
        item.update(kind="pesticide", restricted_list=on_list, _keys=[active_key(b["name"]) for b in on_list],
                    actives=[b["name"] for b in on_list])
        return item
    if any(_word_re(w).search(low) for w in FERTILIZER_WORDS):
        word = next(w for w in FERTILIZER_WORDS if _word_re(w).search(low))
        item.update(kind="fertilizer", categories=["fertilizer"], _keys=[active_key(word)])
    return item


def check_tank_mix(products: Sequence[str], crop: Any = None) -> Dict[str, Any]:
    """Can these products be sprayed together? Deterministic, cited verdict."""
    state = _load()
    names = [" ".join(str(p or "").split()) for p in products if str(p or "").strip()]
    if len(names) < 2:
        return {"status": "invalid_input", "message": "Give at least two products to check."}
    if len(names) > 5:
        return {"status": "invalid_input", "message": "Check at most five products at a time."}
    crop_key = resolve_crop(crop) if crop else None
    items = [resolve_product(n) for n in names]
    findings: List[Dict[str, Any]] = []
    verdicts: List[str] = []

    def add(verdict: str, reason: str, source: str) -> None:
        verdicts.append(verdict)
        findings.append({"verdict": VERDICT_TEXT[verdict], "reason": reason, "source": source})

    for it in items:
        if it["kind"] == "banned":
            for b in it["banned"]:
                add("do_not_mix", f"{b['name']} is not allowed in India ({b['status']}). Do not use it at all.",
                    "DPPQ&S list of banned/restricted pesticides")
        for b in it.get("restricted_list", []):
            add("avoid", f"{b['name']} is on the Government of India restricted list ({b['status']}). "
                         "AgriMind does not recommend it; choose another registered product.",
                "DPPQ&S list of banned/restricted pesticides")
        if it.get("restricted"):
            for r in it["restricted"]:
                findings.append({"verdict": "Legal restriction", "reason": f"{r['name']}: {r['restriction']}",
                                 "source": "DPPQ&S list of banned/restricted pesticides"})
    unknown = [it["input"] for it in items if it["kind"] == "unknown"]
    pests = [it for it in items if it["kind"] == "pesticide"]

    # Crop registration (CIB&RC): a product may be used only on the crops on its label.
    if crop and not crop_key:
        findings.append({"verdict": "Crop not recognised", "reason": "This crop is not in the registered-use lists, "
                         "so registration could not be checked.", "source": "CIB&RC Major Uses"})
    if crop_key:
        for it in pests:
            missing = [a for a, k in zip(it["actives"], it["_keys"], strict=True)
                       if crop_key not in state["actives"][k]["crops"]]
            if missing:
                # Not escalated: some uses are printed as notes outside the tables and are not extracted.
                findings.append({"verdict": "Check the label for this crop",
                                 "reason": f"{', '.join(missing)}: no use on {crop_key} found in the CIB&RC Major "
                                           f"Uses tables. Use it on {crop_key} only if the product label lists "
                                           f"{crop_key}.", "source": "CIB&RC Major Uses"})

    # Registered ready-mix with all these actives.
    all_keys = {k for it in pests for k in it["_keys"]}
    ready = []
    if len(all_keys) >= 2:
        for rec in state["records"]:
            if rec["section"] == "combination" and all_keys <= set(rec["_active_keys"]):
                entry = {"product": rec["product"], "crop": rec["crop"], "target": rec["target"],
                         "source_page": rec["page"]}
                if (not crop_key or crop_key in rec["_crops"]) and entry["product"] not in [r["product"] for r in ready]:
                    ready.append(entry)
            if len(ready) >= 5:
                break

    # Type matrix and specific rules, pair by pair.
    typed = [it for it in items if it["kind"] in ("pesticide", "fertilizer", "adjuvant")]
    for i in range(len(typed)):
        for j in range(i + 1, len(typed)):
            a, b = typed[i], typed[j]
            ka, kb = set(a.get("_keys", [])), set(b.get("_keys", []))
            pairs = [(crops, page) for x, y, crops, page in DOCUMENTED_COMPATIBLE
                     if (_has(ka, x) and _has(kb, y)) or (_has(kb, x) and _has(ka, y))]
            # A documented pair overrides the general table only on the crop DAESI names for it.
            documented = [(c, pg) for c, pg in pairs
                          if crop_key and crop_key in {resolve_crop(n) for n in c.split(",")}]
            for crops, page in pairs:
                findings.append({"verdict": "Documented combination",
                                 "reason": f"DAESI lists {a['input']} + {b['input']} as a compatible "
                                           f"combination in {crops}"
                                           + ("." if (crops, page) in documented else
                                              " only — not shown for your crop, so the general table applies."),
                                 "source": f"DAESI p.{page}"})
            if documented:
                verdicts.append("generally_compatible")
            rated = bool(documented)
            for ca in ([] if documented else a["categories"]):
                for cb in b["categories"]:
                    v = TYPE_MATRIX.get(frozenset({ca, cb}))
                    if v:
                        rated = True
                    if v and v != "generally_compatible":
                        add(v, f"{a['input']} ({ca}) + {b['input']} ({cb}): DAESI general compatibility table "
                               f"rates {ca} + {cb} as '{VERDICT_TEXT[v]}'.", "DAESI Table 2, p.282")
                    elif v:
                        verdicts.append(v)
            if not rated:
                verdicts.append("test_first")  # a pair the table does not rate is never assumed compatible
            for set_a, set_b, v, reason, page in SPECIFIC_RULES:
                if any(_has(ka, x) for x in set_a) and any(_has(kb, y) for y in set_b) or (
                        any(_has(kb, x) for x in set_a) and any(_has(ka, y) for y in set_b)):
                    add(v, f"{a['input']} + {b['input']}: {reason}", f"DAESI p.{page}")
    if any(it["kind"] == "pesticide" and "glyphosate" in it.get("_keys", []) for it in items):
        findings.append({"verdict": "Water quality", "reason": "Glyphosate is weakened by hard (calcium/magnesium) "
                         "water and broken down in strongly alkaline water: use clean, soft water.",
                         "source": "DAESI p.231"})

    if unknown:
        verdicts.append("test_first")
        findings.append({"verdict": VERDICT_TEXT["test_first"],
                         "reason": f"Not found in the official lists: {', '.join(unknown)}. Give the active "
                                   "ingredient printed on the label (for example 'Mancozeb 75% WP').",
                         "source": "CIB&RC Major Uses"})
    if ready:
        findings.append({"verdict": "Registered ready-mix exists",
                         "reason": "A factory ready-mix containing these active ingredients is registered "
                                   "(see ready_mixes). That shows the actives can be combined in that product; "
                                   "a home tank-mix of separate products can still behave differently.",
                         "source": "CIB&RC Major Uses (combination products)"})

    overall = min(verdicts, key=VERDICT_ORDER.index) if verdicts else "test_first"
    order = _mixing_order(items)
    return {
        "status": "ok",
        "crop": crop_key,
        "verdict": VERDICT_TEXT[overall],
        "verdict_code": overall,
        "products": [{k: v for k, v in it.items() if not k.startswith("_")} for it in items],
        "findings": findings,
        "ready_mixes": ready,
        "jar_test": JAR_TEST,
        "mixing_order": order,
        "general_rules": GENERAL_RULES,
        "sources": [
            {**DAESI_SOURCE, "pages": "229, 231, 281, 282"},
            {"title": source_info().get("source"), "url": source_info().get("source_url"),
             "edition": source_info().get("edition")},
        ],
    }


def _mixing_order(items: List[Dict[str, Any]]) -> Dict[str, Any]:
    def group(it: Dict[str, Any]) -> Optional[str]:
        if it["kind"] == "adjuvant":
            return "adjuvant"
        if it["kind"] == "fertilizer":
            return "fertilizer"
        return _ORDER_GROUP.get(it.get("formulation") or "")

    known = [(MIXING_ORDER.index(g), it["input"]) for it in items if (g := group(it))]
    unknown = [it["input"] for it in items if not group(it) and it["kind"] not in ("banned",)]
    return {
        "general_order": "Wettable powders (WP) → water-dispersible granules (WDG/DF) → suspension concentrates (SC) "
                         "→ emulsifiable concentrates (EC) → soluble liquids (SL) → adjuvants → fertilizers",
        "your_products_in_order": [name for _, name in sorted(known)],
        "formulation_unknown": unknown,
        "note": "Fill the tank half with water first, add one product at a time and stir before adding the next. "
                "If a label gives its own order, follow the label.",
        "source": "DAESI pp.229, 231, 281",
    }


# ─── Free-Text Scanning (deterministic chat path) ───────────────────────────
MIX_WORDS = ("mix", "mixing", "mixed", "tank mix", "tank-mix", "together", "combine", "combined", "compatible",
             "compatibility", "मिला", "मिलाकर", "मिक्स", "मिसळ", "एकत्र", "एकसाथ", "साथ में")


def is_mix_question(text: Any) -> bool:
    low = str(text or "").lower()
    return any(_word_re(w).search(low) if w.isascii() else w in low for w in MIX_WORDS)


def find_products_in_text(text: Any) -> List[str]:
    """Registered actives, banned chemicals, fertilizers and adjuvants named in a text, in order of
    appearance, longest names first (so 'Thiophanate methyl' is not also 'methyl')."""
    state = _load()
    low = " ".join(str(text or "").lower().split())[:2000]
    hits: List[Tuple[int, str]] = []
    names = sorted({v["name"] for v in state["actives"].values()} | set(base_active_names()), key=len, reverse=True)
    masked = low
    for name in names:
        if len(active_key(name)) < 4 and active_key(name) != "24d":
            continue
        pattern = _word_re(name.lower())
        for m in pattern.finditer(masked):
            hits.append((m.start(), name))
        masked = pattern.sub(lambda m: " " * len(m.group(0)), masked)
    for b in find_banned_chemicals(text):
        term = str(b.get("matched_term") or b["chemical"])
        pos = low.find(term.lower())
        if all(active_key(b["chemical"]) != active_key(h) for _, h in hits):
            hits.append((pos if pos >= 0 else len(low), b["chemical"]))
    for words in (FERTILIZER_WORDS, ADJUVANT_WORDS):
        for w in sorted(words, key=len, reverse=True):
            m = _word_re(w).search(masked)
            if m:
                hits.append((m.start(), w))
                masked = masked[:m.start()] + " " * (m.end() - m.start()) + masked[m.end():]
    out: List[str] = []
    for _, name in sorted(hits):
        if name.lower() not in [o.lower() for o in out]:
            out.append(name)
    return out[:5]


def find_problems_in_text(text: Any, crop: Any) -> List[str]:
    """Pest/disease/weed names from this crop's registered-use targets that the text names (max 3)."""
    crop_key = resolve_crop(crop)
    if not crop_key:
        return []
    items: Set[str] = set()
    for rec in _load()["records"]:
        if crop_key in rec["_crops"]:
            for piece in re.split(r"[,;&/()]|\band\b", rec["target"]):
                words = _tokens(piece)
                if 1 <= len(words) <= 3 and len("".join(words)) >= 4:
                    items.add(" ".join(words))
    text_tokens = _tokens(text)
    low = str(text or "").lower()
    found: List[str] = []
    for item in sorted(items, key=len, reverse=True):
        compact = item.replace(" ", "")
        if _matches_seq(text_tokens, item.split()) and not any(compact in f.replace(" ", "") for f in found):
            found.append(item)
    for english, aliases in PEST_ALIASES.items():
        if english not in found and any(_word_re(a.lower()).search(low) for a in aliases):
            found.append(english)
    if any(w in text_tokens for w in ("weed", "weedicide", "herbicide")) and "weed" not in found:
        found.append("weed")
    return found[:3]
