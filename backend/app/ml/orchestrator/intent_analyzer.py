"""
AgriMind AI — Deep Natural Language Intent & Agronomic Entity Analyzer
Performs multi-dimensional linguistic decomposition of farmer queries,
extracting agricultural entities, constraints, active context, and analytical goals.
"""

import re
from typing import Any, Dict, List, Optional

SUPPORTED_CROPS = {
    "rice": ["rice", "paddy", "dhan", "chawal"],
    "wheat": ["wheat", "gehu", "gehun"],
    "cotton": ["cotton", "kapas", "bt cotton"],
    "maize": ["maize", "corn", "makka"],
    "sugarcane": ["sugarcane", "ganna"],
    "soybean": ["soybean", "soya"],
    "tomato": ["tomato", "tamatar"],
    "potato": ["potato", "aloo", "alu"],
    "onion": ["onion", "pyaz", "kanda"],
    "chickpea": ["chickpea", "gram", "chana"],
    "mustard": ["mustard", "sarson", "rai"],
    "groundnut": ["groundnut", "peanut", "moongfali"],
    "apple": ["apple", "seb"],
    "grape": ["grape", "angoor"],
    "banana": ["banana", "kela"],
    "mango": ["mango", "aam"],
    "coffee": ["coffee"],
    "jute": ["jute", "patson"],
    "pigeonpeas": ["pigeonpea", "arhar", "tur"],
    "mothbeans": ["mothbean", "matki"],
    "mungbean": ["mungbean", "moong"],
    "blackgram": ["blackgram", "urad"],
    "lentil": ["lentil", "masoor"],
    "pomegranate": ["pomegranate", "anar"],
    "watermelon": ["watermelon", "tarbooz"],
    "muskmelon": ["muskmelon", "kharbooza"],
    "orange": ["orange", "santra"],
    "papaya": ["papaya", "papita"],
    "coconut": ["coconut", "nariyal"]
}

SOIL_TYPES = {
    "black": ["black", "regur", "cotton soil"],
    "alluvial": ["alluvial", "loam", "loamy", "indo-gangetic"],
    "red": ["red soil", "laterite", "lateritic"],
    "sandy": ["sandy", "coarse", "desert"],
    "clay": ["clay", "heavy soil"],
    "saline": ["saline", "alkaline", "sodic", "usar", "kallar"],
    "acidic": ["acidic", "sour soil"]
}

SEASONS = {
    "kharif": ["kharif", "monsoon", "rainy season", "july", "august", "autumn"],
    "rabi": ["rabi", "winter", "november", "december", "january", "spring"],
    "zaid": ["zaid", "summer", "march", "april", "may"]
}

DISEASE_SYMPTOMS = [
    "spot", "spots", "yellow", "yellowing", "brown", "black spot", "black spots", "black rot", "blackening", "blight", "wilt",
    "wilting", "curling", "curl", "rot", "rotting", "fungus", "fungal", "mildew",
    "powdery", "rust", "mosaic", "halo", "lesion", "lesions", "dieback", "scab",
    "canker", "stunt", "stunted", "pest", "caterpillar", "borer", "aphid", "whitefly",
    "target", "ring", "rings", "concentric"
]

FERTILIZER_TERMS = [
    "urea", "dap", "ssp", "mop", "npk", "fertilizer", "fertiliser", "manure",
    "fym", "vermicompost", "potash", "phosphate", "nitrogen", "zinc", "boron",
    "rhizobium", "azotobacter", "psb", "dosage", "bags", "hectare", "acre"
]

PESTICIDE_TERMS = [
    "pesticide", "fungicide", "insecticide", "spray", "spraying", "tank",
    "knapsack", "mancozeb", "chlorpyrifos", "endosulfan", "monocrotophos",
    "imidacloprid", "neem", "banned", "safety", "phi", "waiting period"
]

# ─── Intent Keywords ─────────────────────────────────────────────────────────
# Regex fragments matched as whole words (\b on both sides), so "sow" does not match "sowing",
# "grow" does not match "growth", "rain" does not match "grain" and "rate" does not match "moderate".
# Inflections are listed on purpose: "sowing" and "growth" are timing / growth-stage cues, while the
# base verbs "grow", "sow", "plant" and "cultivate" are weak crop-choice cues.

DISEASE_INTENT_WORDS = [
    r"diseases?", r"diseased", r"cures?", r"medicines?", r"leaf", r"leaves", r"rot", r"rots", r"rotting",
    r"rotten", r"blights?", r"blighted", r"spots?", r"spotted",
]
CROP_CHOICE_PHRASES = [  # an explicit crop-choice question: strong cue
    r"what (?:should|can) i (?:grow|sow|plant|cultivate)", r"which crops?", r"recommend(?:ed)? (?:a )?crops?",
    r"crop suggestions?", r"suitable crops?",
]
CROP_CHOICE_VERBS = [r"grow", r"grows", r"grown", r"sow", r"plant", r"cultivate"]  # weak cue
SOIL_INTENT_PHRASES = [
    r"how much urea", r"dap bags?", r"fertili[sz]er doses?", r"soil tests?", r"soil testing", r"ph balance",
    r"fym", r"npk", r"fertili[sz]er schedules?",
]
PESTICIDE_INTENT_PHRASES = [
    r"tank doses?", r"spray doses?", r"banned chemicals?", r"safe to spray", r"waiting period",
    r"spray rates?", r"how to spray",
]
GROWTH_INTENT_WORDS = [  # growth stages, timing and how-to-grow practice
    r"stages?", r"schedules?", r"days to harvest", r"package of practices?", r"after sowing", r"sowing",
    r"timelines?", r"transplant(?:ing|ed)?", r"growth guide", r"growth", r"growing",
    r"how (?:do|to|can|should) (?:i |we )?grow",
]
MARKET_INTENT_WORDS = [
    r"prices?", r"rates?", r"mandis?", r"markets?", r"sell", r"selling", r"bhav", r"quintals?", r"transport",
    r"freight", r"profits?", r"revenue", r"costs?", r"apmc",
]
WEATHER_INTENT_WORDS = [
    r"rain", r"rains", r"rainy", r"raining", r"rainfall", r"weather", r"irrigat(?:e|es|ed|ing|ion)",
    r"watering", r"drip", r"floods?", r"flooding", r"frost", r"heat ?waves?",
]
FOLLOW_UP_TREATMENT_WORDS = [r"treatments?", r"cures?", r"spray(?:s|ing)?", r"remed(?:y|ies)", r"what to do"]
FOLLOW_UP_FERTILIZER_WORDS = [r"fertili[sz]ers?", r"doses?", r"bags?", r"urea", r"dap"]

# Tie-break when two intents score the same: the more specific intent wins. Crop recommendation is
# last because its verbs ("grow", "sow", "plant") appear in many questions about other topics.
INTENT_PRIORITY = [
    "disease_diagnosis", "pesticide_treatment", "soil_fertilizer", "growth_guide",
    "weather_irrigation", "market_economics", "crop_recommendation",
]


def _word_pattern(fragments: List[str]) -> "re.Pattern[str]":
    return re.compile(r"\b(?:" + "|".join(fragments) + r")\b")


_DISEASE_INTENT = _word_pattern(DISEASE_INTENT_WORDS)
_CROP_CHOICE_PHRASE = _word_pattern(CROP_CHOICE_PHRASES)
_CROP_CHOICE_VERB = _word_pattern(CROP_CHOICE_VERBS)
_SOIL_INTENT = _word_pattern(SOIL_INTENT_PHRASES)
_PESTICIDE_INTENT = _word_pattern(PESTICIDE_INTENT_PHRASES)
_GROWTH_INTENT = _word_pattern(GROWTH_INTENT_WORDS)
_MARKET_INTENT = _word_pattern(MARKET_INTENT_WORDS)
_WEATHER_INTENT = _word_pattern(WEATHER_INTENT_WORDS)
_FOLLOW_UP_TREATMENT = _word_pattern(FOLLOW_UP_TREATMENT_WORDS)
_FOLLOW_UP_FERTILIZER = _word_pattern(FOLLOW_UP_FERTILIZER_WORDS)


def resolve_soil_type(value: Any) -> Optional[str]:
    """Canonical SOIL_TYPES key named by a soil description ("Black cotton soil" -> "black"), or None
    when it names no soil type or more than one ("sandy loam" is ambiguous) — never a guess."""
    text = " ".join(str(value or "").lower().replace("_", " ").split())
    if not text:
        return None
    if text in SOIL_TYPES:
        return text
    hits = [
        canonical for canonical, aliases in SOIL_TYPES.items()
        if any(re.search(r"\b" + re.escape(name) + r"\b", text) for name in [canonical] + aliases)
    ]
    return hits[0] if len(hits) == 1 else None


# Area mention with its unit. The unit is captured so conversion uses the matched unit,
# not a substring search of the whole message ("what" contains "ha").
ACREAGE_PATTERN = re.compile(r'(\d+(?:\.\d+)?)\s*(acres?|ac|bighas?|hectares?|ha)\b', re.IGNORECASE)


# Hindi/Marathi area units, matched by a stable prefix: "एकड़" may be stored with the precomposed
# ड़ (U+095C) or as ड + nukta, and Marathi writes "एकर". Hectare: हेक्टेयर / हेक्टर; bigha: बीघा / बिघा.
DEVANAGARI_ACREAGE_PATTERN = re.compile(
    r'(\d+(?:\.\d+)?)\s*'
    '(एक(?:ड़|ड|र)'   # एकड़ (precomposed U+095C or ड + nukta) / एकर
    '|हेक्ट'           # हेक्ट(ेयर/र)
    '|ब(?:ी|ि)घ)'           # बीघा / बिघा
)
_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def extract_acreage(text: str) -> Optional[float]:
    """Area in acres if the text states one (bigha ~0.4 acre, hectare = 2.47 acres), else None.
    Understands English units and Hindi/Marathi units, with ASCII or Devanagari digits."""
    text = (text or "").translate(_DEVANAGARI_DIGITS)
    match = ACREAGE_PATTERN.search(text)
    if match:
        val, unit = float(match.group(1)), match.group(2).lower()
        if unit.startswith("bigha"):
            return round(val * 0.4, 1)
        if unit.startswith("hectare") or unit == "ha":
            return round(val * 2.47, 1)
        return val
    match = DEVANAGARI_ACREAGE_PATTERN.search(text)
    if not match:
        return None
    val, unit = float(match.group(1)), match.group(2)
    if unit.startswith("हेक्ट"):
        return round(val * 2.47, 1)
    if "घ" in unit:
        return round(val * 0.4, 1)
    return val


def _extract_numerical_parameter(pattern: str, text: str) -> Optional[float]:
    """Helper to extract a float value using regex pattern."""
    match = re.search(pattern, text, re.IGNORECASE)
    if match:
        try:
            return float(match.group(1))
        except (ValueError, IndexError):
            return None
    return None


def analyze_user_query(
    text: str,
    user_farm: Optional[Dict[str, Any]] = None,
    conversation_history: Optional[List[Dict[str, str]]] = None,
    active_scan: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Deconstructs user input into intents, extracted agronomic parameters,
    numerical inputs (N, P, K, pH), conversation history coreference, and active scan context.
    """
    text_clean = text.lower().strip()

    # 1. Extract Crops
    detected_crops = []
    for canonical, aliases in SUPPORTED_CROPS.items():
        for alias in aliases:
            # Word boundary check
            if re.search(r'\b' + re.escape(alias) + r'\b', text_clean):
                detected_crops.append(canonical)
                break

    # 2. Extract Soil Types
    detected_soil = None
    for canonical, aliases in SOIL_TYPES.items():
        for alias in aliases:
            if re.search(r'\b' + re.escape(alias) + r'\b', text_clean):
                detected_soil = canonical
                break

    # 3. Extract Seasons
    detected_season = None
    for canonical, aliases in SEASONS.items():
        for alias in aliases:
            if re.search(r'\b' + re.escape(alias) + r'\b', text_clean):
                detected_season = canonical
                break

    # 4. Extract Acreage
    acreage = extract_acreage(text_clean)
    if acreage is not None:
        pass  # stated in the message
    elif user_farm and user_farm.get("area_acres"):
        acreage = float(user_farm["area_acres"])
    else:
        acreage = 5.0  # Default benchmark acreage

    # 5. Extract Symptoms (mask soil & crop context to prevent false positives)
    symptom_search_text = re.sub(r'\b(?:black\s+soil|black\s+cotton\s+soil|blackgram|black\s+gram)\b', ' ', text_clean)
    detected_symptoms = [s for s in DISEASE_SYMPTOMS if re.search(r'\b' + re.escape(s) + r'\b', symptom_search_text)]

    # 6. Extract Chemical / Fertilizer mentions
    detected_fertilizers = [f for f in FERTILIZER_TERMS if re.search(r'\b' + re.escape(f) + r'\b', text_clean)]
    detected_pesticides = [p for p in PESTICIDE_TERMS if re.search(r'\b' + re.escape(p) + r'\b', text_clean)]

    # 7. Extract Explicit Numerical Agronomic Values (N, P, K, pH, rainfall, temperature)
    # Leading \b so a single letter inside a word does not match ("in 5 acres" is not N=5,
    # "top 3" is not P=3, "week 2" is not K=2).
    parsed_nitrogen = _extract_numerical_parameter(r'\b(?:nitrogen|n)\s*[:=]?\s*(\d+(?:\.\d+)?)', text_clean)
    parsed_phosphorus = _extract_numerical_parameter(r'\b(?:phosphorus|phosphate|p)\s*[:=]?\s*(\d+(?:\.\d+)?)', text_clean)
    parsed_potassium = _extract_numerical_parameter(r'\b(?:potassium|potash|k)\s*[:=]?\s*(\d+(?:\.\d+)?)', text_clean)
    parsed_ph = _extract_numerical_parameter(r'\b(?:soil\s*ph|ph)\s*[:=]?\s*(\d+(?:\.\d+)?)', text_clean)
    parsed_rainfall = _extract_numerical_parameter(r'\b(?:rainfall|rain)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(?:mm)?', text_clean)
    parsed_temperature = _extract_numerical_parameter(r'\b(?:temperature|temp)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(?:°?c)?', text_clean)

    # 8. Multi-Turn Coreference Resolution from Conversation History
    resolved_crop_from_history = None
    resolved_disease_from_history = None
    # Only the farmer's own (user-role) messages count: an assistant answer can name crops the farmer
    # never chose (a list of supported crops, a substitute, a comparison).
    if not detected_crops and conversation_history:
        for prev in reversed(conversation_history):
            if not isinstance(prev, dict) or prev.get("role") != "user":
                continue
            prev_content = (prev.get("content") or "").lower()
            for canonical, aliases in SUPPORTED_CROPS.items():
                if any(re.search(r'\b' + re.escape(a) + r'\b', prev_content) for a in aliases):
                    resolved_crop_from_history = canonical
                    break
            if resolved_crop_from_history:
                break

    # 9. Active Scan Integration (when leaf scan was uploaded)
    scan_crop = None
    scan_disease = None
    scan_confidence = None
    if active_scan:
        scan_crop = (active_scan.get("crop") or active_scan.get("crop_detected", "")).lower()
        scan_disease = active_scan.get("disease") or active_scan.get("disease_detected", "")
        scan_confidence = active_scan.get("confidence")
        if scan_crop and scan_crop not in detected_crops:
            detected_crops.insert(0, scan_crop)

    # Resolve primary crop priority:
    # 1. Explicitly mentioned in current turn
    # 2. Uploaded active scan crop
    # 3. Coreference from previous conversation turns
    # 4. User's active farm profile crop
    if detected_crops:
        primary_crop = detected_crops[0]
    elif scan_crop:
        primary_crop = scan_crop
    elif resolved_crop_from_history:
        primary_crop = resolved_crop_from_history
    elif user_farm and user_farm.get("primary_crop"):
        primary_crop = user_farm["primary_crop"].lower()
    else:
        primary_crop = None

    # 10. Intent Classification Scoring (whole-word keyword matches; see the Intent Keywords section)
    crop_choice = 4 if _CROP_CHOICE_PHRASE.search(text_clean) else (2 if _CROP_CHOICE_VERB.search(text_clean) else 0)
    scores = {
        "disease_diagnosis": (
            len(detected_symptoms) * 2
            + (2 if _DISEASE_INTENT.search(text_clean) else 0)
            + (5 if active_scan or scan_disease else 0)
        ),
        "crop_recommendation": (
            crop_choice
            + (1 if detected_soil else 0)
            + (1 if detected_season else 0)
        ),
        "soil_fertilizer": (
            len(detected_fertilizers) * 2
            + (3 if _SOIL_INTENT.search(text_clean) else 0)
            + (2 if (parsed_nitrogen is not None or parsed_phosphorus is not None or parsed_ph is not None) else 0)
        ),
        "pesticide_treatment": (
            len(detected_pesticides) * 2
            + (3 if _PESTICIDE_INTENT.search(text_clean) else 0)
        ),
        "growth_guide": (
            (3 if _GROWTH_INTENT.search(text_clean) else 0)
        ),
        "market_economics": (
            (3 if _MARKET_INTENT.search(text_clean) else 0)
        ),
        "weather_irrigation": (
            (3 if _WEATHER_INTENT.search(text_clean) else 0)
        )
    }

    # Determine Top Intent: highest score; ties go to the intent earlier in INTENT_PRIORITY
    top_intent = max(scores, key=lambda name: (scores[name], -INTENT_PRIORITY.index(name)))
    if scores[top_intent] == 0:
        # Check if follow-up refers to treatment/fertilizer for context crop
        if _FOLLOW_UP_TREATMENT.search(text_clean):
            top_intent = "pesticide_treatment"
        elif _FOLLOW_UP_FERTILIZER.search(text_clean):
            top_intent = "soil_fertilizer"
        else:
            top_intent = "general_agronomy"

    # Context enrichment from the active farm if the text names no soil: only a recognised soil type
    if not detected_soil and user_farm and user_farm.get("soil_type"):
        detected_soil = resolve_soil_type(user_farm["soil_type"])

    return {
        "raw_text": text,
        "intent": top_intent,
        # .get(): the fallback intents ('general_agronomy', or a follow-up hint) are not keys in scores
        "intent_confidence": min(0.99, 0.70 + (scores.get(top_intent, 0) * 0.05)),
        "entities": {
            "crops": detected_crops,
            "primary_crop": primary_crop,
            "soil_type": detected_soil,
            "season": detected_season,
            "acreage": acreage,
            "symptoms": detected_symptoms,
            "fertilizers": detected_fertilizers,
            "pesticides": detected_pesticides,
            "numerical_inputs": {
                "n": parsed_nitrogen,
                "p": parsed_phosphorus,
                "k": parsed_potassium,
                "ph": parsed_ph,
                "rainfall": parsed_rainfall,
                "temperature": parsed_temperature,
            },
            "active_scan": active_scan,
            "resolved_from_history": bool(resolved_crop_from_history and not detected_crops),
        },
        "scores": scores
    }

