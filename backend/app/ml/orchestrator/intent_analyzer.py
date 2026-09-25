"""
AgriMind AI — Deep Natural Language Intent & Agronomic Entity Analyzer
Performs multi-dimensional linguistic decomposition of farmer queries,
extracting agricultural entities, constraints, active context, and analytical goals.
"""

import re
from typing import Dict, Any, List, Optional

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
    "spot", "spots", "yellow", "yellowing", "brown", "black", "blight", "wilt",
    "wilting", "curling", "curl", "rot", "rotting", "fungus", "fungal", "mildew",
    "powdery", "rust", "mosaic", "halo", "lesion", "lesions", "dieback", "scab",
    "canker", "stunt", "stunted", "pest", "caterpillar", "borer", "aphid", "whitefly"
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

MARKET_TERMS = [
    "price", "rate", "mandi", "market", "sell", "selling", "bhav", "quintal",
    "transport", "freight", "profit", "revenue", "cost", "apmc"
]


def analyze_user_query(text: str, user_farm: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Deconstructs user input into intents, extracted agronomic parameters,
    and missing context needed for specialist reasoning.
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
    acreage = None
    acre_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:acres?|acre|ac|bigha|bighas|hectares?|ha)', text_clean)
    if acre_match:
        val = float(acre_match.group(1))
        # Convert bigha approximately to acre (1 bigha ~ 0.4 acre in north India)
        if "bigha" in text_clean:
            acreage = round(val * 0.4, 1)
        elif "hectare" in text_clean or "ha" in text_clean:
            acreage = round(val * 2.47, 1)
        else:
            acreage = val
    elif user_farm and user_farm.get("area_acres"):
        acreage = float(user_farm["area_acres"])
    else:
        acreage = 5.0  # Default benchmark acreage

    # 5. Extract Symptoms
    detected_symptoms = [s for s in DISEASE_SYMPTOMS if re.search(r'\b' + re.escape(s) + r'\b', text_clean)]

    # 6. Extract Chemical / Fertilizer mentions
    detected_fertilizers = [f for f in FERTILIZER_TERMS if re.search(r'\b' + re.escape(f) + r'\b', text_clean)]
    detected_pesticides = [p for p in PESTICIDE_TERMS if re.search(r'\b' + re.escape(p) + r'\b', text_clean)]

    # 7. Intent Classification Scoring
    scores = {
        "disease_diagnosis": len(detected_symptoms) * 2 + (2 if any(w in text_clean for w in ["disease", "cure", "medicine", "leaf"]) else 0),
        "crop_recommendation": (3 if any(w in text_clean for w in ["what should i grow", "which crop", "recommend crop", "crop suggestion", "suitable crop", "grow", "sow", "plant", "cultivate"]) else 0) + (1 if detected_soil else 0) + (1 if detected_season else 0),
        "soil_fertilizer": len(detected_fertilizers) * 2 + (3 if any(w in text_clean for w in ["how much urea", "dap bags", "fertilizer dose", "soil test", "ph balance", "fym"]) else 0),
        "pesticide_treatment": len(detected_pesticides) * 2 + (3 if any(w in text_clean for w in ["tank dose", "spray dose", "banned chemical", "safe to spray", "waiting period"]) else 0),
        "growth_guide": (3 if any(w in text_clean for w in ["stage", "schedule", "days to harvest", "package of practices", "after sowing", "timeline", "transplanting"]) else 0),
        "market_economics": (3 if any(w in text_clean for w in MARKET_TERMS) else 0),
        "weather_irrigation": (3 if any(w in text_clean for w in ["rain", "weather", "irrigate", "watering", "drip", "flood", "frost", "heatwave"]) else 0)
    }

    # Determine Top Intent
    top_intent = max(scores, key=scores.get)
    if scores[top_intent] == 0:
        top_intent = "general_agronomy"

    # Context enrichment from Active Farm if not specified in text
    if not detected_soil and user_farm and user_farm.get("soil_type"):
        detected_soil = user_farm["soil_type"].lower()
    
    return {
        "raw_text": text,
        "intent": top_intent,
        "intent_confidence": min(0.99, 0.70 + (scores[top_intent] * 0.05)),
        "entities": {
            "crops": detected_crops,
            "primary_crop": detected_crops[0] if detected_crops else (user_farm.get("primary_crop") if user_farm else None),
            "soil_type": detected_soil,
            "season": detected_season,
            "acreage": acreage,
            "symptoms": detected_symptoms,
            "fertilizers": detected_fertilizers,
            "pesticides": detected_pesticides
        },
        "scores": scores
    }
