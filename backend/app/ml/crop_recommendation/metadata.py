"""
AgriMind AI — Crop Agronomic Metadata & Economic Profitability Parameters
Curated agricultural statistics across 22 crops based on ICAR, Directorate of Economics & Statistics (DES),
and Agmarknet mandi benchmarks.
"""

CROP_CATALOG = {
    "rice": {
        "name": "Rice (Paddy)",
        "hindi_name": "धान / चावल",
        "category": "Cereal",
        "season": "Kharif (Monsoon)",
        "duration_days": 120,
        "water_requirement": "High",
        "soil_pref": "Clay or clay-loamy soil with good water retention",
        "yield_range_quintal_per_acre": (18, 25),
        "avg_mandi_price_per_quintal": 2300,
        "production_cost_per_acre": 22000,
        "risk_level": "Low",
        "suitability_reason": "High rainfall (>200mm) and high humidity are ideal for standing flood conditions."
    },
    "maize": {
        "name": "Maize (Corn)",
        "hindi_name": "मक्का",
        "category": "Cereal",
        "season": "Kharif / Rabi",
        "duration_days": 100,
        "water_requirement": "Medium",
        "soil_pref": "Well-drained fertile loamy soil rich in organic matter",
        "yield_range_quintal_per_acre": (22, 30),
        "avg_mandi_price_per_quintal": 2250,
        "production_cost_per_acre": 18000,
        "risk_level": "Low",
        "suitability_reason": "Moderate rainfall and warm growing temperatures encourage rapid vegetative biomass."
    },
    "chickpea": {
        "name": "Chickpea (Gram / Chana)",
        "hindi_name": "चना",
        "category": "Pulse / Legume",
        "season": "Rabi (Winter)",
        "duration_days": 105,
        "water_requirement": "Low",
        "soil_pref": "Neutral to slightly alkaline loamy or black soil with good drainage",
        "yield_range_quintal_per_acre": (8, 12),
        "avg_mandi_price_per_quintal": 5800,
        "production_cost_per_acre": 14000,
        "risk_level": "Low",
        "suitability_reason": "Low moisture conditions and mild temperatures prevent root rot and maximize pod setting."
    },
    "kidneybeans": {
        "name": "Kidney Beans (Rajma)",
        "hindi_name": "राजमा",
        "category": "Pulse",
        "season": "Rabi / Hill Kharif",
        "duration_days": 110,
        "water_requirement": "Medium",
        "soil_pref": "Rich, well-aerated loam with pH 5.5 - 6.5",
        "yield_range_quintal_per_acre": (6, 9),
        "avg_mandi_price_per_quintal": 9500,
        "production_cost_per_acre": 20000,
        "risk_level": "Medium",
        "suitability_reason": "Slightly acidic soil and cool moderate humidity provide optimal flowering conditions."
    },
    "pigeonpeas": {
        "name": "Pigeon Peas (Arhar / Tur)",
        "hindi_name": "अरहर / तुअर",
        "category": "Pulse",
        "season": "Kharif",
        "duration_days": 160,
        "water_requirement": "Medium",
        "soil_pref": "Deep black soils or well-drained red loams",
        "yield_range_quintal_per_acre": (7, 11),
        "avg_mandi_price_per_quintal": 7200,
        "production_cost_per_acre": 16000,
        "risk_level": "Low",
        "suitability_reason": "Deep taproot system thrives in moderate rainfall with long sunny maturation periods."
    },
    "mothbeans": {
        "name": "Moth Beans (Matki)",
        "hindi_name": "मटकी / मोठ",
        "category": "Pulse",
        "season": "Kharif (Arid)",
        "duration_days": 85,
        "water_requirement": "Very Low",
        "soil_pref": "Sandy to light loamy arid soils",
        "yield_range_quintal_per_acre": (4, 7),
        "avg_mandi_price_per_quintal": 6400,
        "production_cost_per_acre": 9000,
        "risk_level": "Low",
        "suitability_reason": "Exceptional drought tolerance in high-temperature, low-rainfall zones."
    },
    "mungbean": {
        "name": "Mung Bean (Green Gram)",
        "hindi_name": "मूंग",
        "category": "Pulse",
        "season": "Kharif / Zaid",
        "duration_days": 70,
        "water_requirement": "Low",
        "soil_pref": "Fertile loam or sandy loam with good internal drainage",
        "yield_range_quintal_per_acre": (5, 8),
        "avg_mandi_price_per_quintal": 7800,
        "production_cost_per_acre": 11000,
        "risk_level": "Low",
        "suitability_reason": "Short duration crop ideal for rotation with low water footprint."
    },
    "blackgram": {
        "name": "Black Gram (Urad)",
        "hindi_name": "उड़द",
        "category": "Pulse",
        "season": "Kharif / Summer",
        "duration_days": 80,
        "water_requirement": "Low to Medium",
        "soil_pref": "Heavy black cotton soils or alluvial soils",
        "yield_range_quintal_per_acre": (5, 9),
        "avg_mandi_price_per_quintal": 7500,
        "production_cost_per_acre": 12000,
        "risk_level": "Low",
        "suitability_reason": "Warm temperatures (30°C) accelerate pod formation and root rhizobia nitrogen fixation."
    },
    "lentil": {
        "name": "Lentil (Masoor)",
        "hindi_name": "मसूर",
        "category": "Pulse",
        "season": "Rabi",
        "duration_days": 110,
        "water_requirement": "Low",
        "soil_pref": "Clay loams to light sandy soils with neutral pH",
        "yield_range_quintal_per_acre": (6, 9),
        "avg_mandi_price_per_quintal": 6700,
        "production_cost_per_acre": 12500,
        "risk_level": "Low",
        "suitability_reason": "Thrives under modest residual winter moisture and cool vegetative conditions."
    },
    "pomegranate": {
        "name": "Pomegranate (Anar)",
        "hindi_name": "अनार",
        "category": "Fruit (Horticulture)",
        "season": "Perennial (Bahar treatment)",
        "duration_days": 180,
        "water_requirement": "Low to Medium (Drip)",
        "soil_pref": "Well-drained light loamy or alluvial soil up to 1m depth",
        "yield_range_quintal_per_acre": (40, 60),
        "avg_mandi_price_per_quintal": 7000,
        "production_cost_per_acre": 65000,
        "risk_level": "Medium",
        "suitability_reason": "High market profitability in semi-arid regions with drip irrigation."
    },
    "banana": {
        "name": "Banana",
        "hindi_name": "केला",
        "category": "Fruit",
        "season": "Year-round",
        "duration_days": 330,
        "water_requirement": "High",
        "soil_pref": "Deep rich loamy soil with high organic matter and drainage",
        "yield_range_quintal_per_acre": (250, 350),
        "avg_mandi_price_per_quintal": 1600,
        "production_cost_per_acre": 90000,
        "risk_level": "Medium",
        "suitability_reason": "Substantial nitrogen and moisture requirements yield massive volumetric returns."
    },
    "mango": {
        "name": "Mango",
        "hindi_name": "आम",
        "category": "Fruit Orchard",
        "season": "Perennial (Summer harvest)",
        "duration_days": 120,
        "water_requirement": "Medium",
        "soil_pref": "Deep alluvial or well-drained laterite soils, pH 5.5 - 7.5",
        "yield_range_quintal_per_acre": (35, 55),
        "avg_mandi_price_per_quintal": 4200,
        "production_cost_per_acre": 35000,
        "risk_level": "Low",
        "suitability_reason": "Warm summer temperatures and moderate rainfall suit flowering and fruit maturation."
    },
    "grapes": {
        "name": "Grapes",
        "hindi_name": "अंगूर",
        "category": "Fruit (Vineyard)",
        "season": "Perennial (Winter/Spring harvest)",
        "duration_days": 140,
        "water_requirement": "Medium (Micro-irrigation)",
        "soil_pref": "Sandy loam or medium black soil with excellent drainage",
        "yield_range_quintal_per_acre": (80, 120),
        "avg_mandi_price_per_quintal": 4800,
        "production_cost_per_acre": 110000,
        "risk_level": "High",
        "suitability_reason": "High potassium availability and controlled irrigation yield premium table/wine grape bunches."
    },
    "watermelon": {
        "name": "Watermelon",
        "hindi_name": "तरबूज",
        "category": "Fruit / Vegetable",
        "season": "Zaid (Summer)",
        "duration_days": 85,
        "water_requirement": "Medium",
        "soil_pref": "Sandy loam or riverbed soil rich in organic manure",
        "yield_range_quintal_per_acre": (120, 180),
        "avg_mandi_price_per_quintal": 1200,
        "production_cost_per_acre": 32000,
        "risk_level": "Medium",
        "suitability_reason": "High sunny heat and light soil promote rapid sugar accumulation."
    },
    "muskmelon": {
        "name": "Muskmelon (Kharbooja)",
        "hindi_name": "खरबूजा",
        "category": "Fruit / Vegetable",
        "season": "Zaid (Summer)",
        "duration_days": 80,
        "water_requirement": "Medium",
        "soil_pref": "Sandy loam with high drainage and pH 6.0 - 7.0",
        "yield_range_quintal_per_acre": (70, 110),
        "avg_mandi_price_per_quintal": 1800,
        "production_cost_per_acre": 28000,
        "risk_level": "Medium",
        "suitability_reason": "Thrives under low rainfall, high temperature, and warm root zone."
    },
    "apple": {
        "name": "Apple",
        "hindi_name": "सेब",
        "category": "Temperate Fruit",
        "season": "Temperate (Aug-Oct)",
        "duration_days": 150,
        "water_requirement": "Medium",
        "soil_pref": "Loamy soil with rich organic matter and deep drainage",
        "yield_range_quintal_per_acre": (50, 80),
        "avg_mandi_price_per_quintal": 7500,
        "production_cost_per_acre": 75000,
        "risk_level": "Medium",
        "suitability_reason": "Cool temperate climates with high phosphorus and potassium demand."
    },
    "orange": {
        "name": "Orange (Citrus)",
        "hindi_name": "संतरा",
        "category": "Citrus Fruit",
        "season": "Mrig / Ambiya Bahar",
        "duration_days": 240,
        "water_requirement": "Medium",
        "soil_pref": "Well-drained light loamy or black soils, free of hardpan",
        "yield_range_quintal_per_acre": (50, 75),
        "avg_mandi_price_per_quintal": 3600,
        "production_cost_per_acre": 40000,
        "risk_level": "Medium",
        "suitability_reason": "Moderate humidity and neutral pH support deep citrus root aeration."
    },
    "papaya": {
        "name": "Papaya",
        "hindi_name": "पपीता",
        "category": "Fruit",
        "season": "Year-round",
        "duration_days": 270,
        "water_requirement": "Medium",
        "soil_pref": "Rich sandy loam with zero water stagnation",
        "yield_range_quintal_per_acre": (200, 300),
        "avg_mandi_price_per_quintal": 1500,
        "production_cost_per_acre": 55000,
        "risk_level": "Low to Medium",
        "suitability_reason": "High warmth and ample humidity produce exceptionally high year-round tonnage."
    },
    "coconut": {
        "name": "Coconut",
        "hindi_name": "नारियल",
        "category": "Plantation",
        "season": "Perennial (Coastal)",
        "duration_days": 365,
        "water_requirement": "High",
        "soil_pref": "Coastal sandy, alluvial or laterite soils",
        "yield_range_quintal_per_acre": (35, 50),
        "avg_mandi_price_per_quintal": 3200,
        "production_cost_per_acre": 30000,
        "risk_level": "Low",
        "suitability_reason": "Warm humid tropical climate (>90% humidity) with high annual rainfall."
    },
    "cotton": {
        "name": "Cotton (Kapas)",
        "hindi_name": "कपास",
        "category": "Fiber / Cash Crop",
        "season": "Kharif",
        "duration_days": 160,
        "water_requirement": "Medium",
        "soil_pref": "Deep black cotton soil with high moisture retention",
        "yield_range_quintal_per_acre": (8, 14),
        "avg_mandi_price_per_quintal": 7100,
        "production_cost_per_acre": 26000,
        "risk_level": "Medium",
        "suitability_reason": "High nitrogen demand and warm temperatures drive strong boll development."
    },
    "jute": {
        "name": "Jute (Golden Fiber)",
        "hindi_name": "पटसन / जूट",
        "category": "Fiber",
        "season": "Kharif",
        "duration_days": 120,
        "water_requirement": "High",
        "soil_pref": "New alluvial soils along river basins",
        "yield_range_quintal_per_acre": (10, 16),
        "avg_mandi_price_per_quintal": 4900,
        "production_cost_per_acre": 19000,
        "risk_level": "Low",
        "suitability_reason": "Warm humid conditions (>75% humidity) and high rainfall allow rapid fiber retting."
    },
    "coffee": {
        "name": "Coffee",
        "hindi_name": "कॉफ़ी",
        "category": "Beverage / Plantation",
        "season": "Perennial (Hilly)",
        "duration_days": 240,
        "water_requirement": "High",
        "soil_pref": "Deep, porous friable loam with rich humus layer and pH 6.0 - 6.5",
        "yield_range_quintal_per_acre": (5, 9),
        "avg_mandi_price_per_quintal": 22000,
        "production_cost_per_acre": 50000,
        "risk_level": "Medium",
        "suitability_reason": "Hill shade canopy, balanced rainfall, and cool temperatures produce premium aromatic beans."
    }
}


def calculate_profitability(crop_key: str, area_acres: float = 1.0) -> dict:
    """Calculate projected cost, revenue, and net return for a given crop and land area."""
    meta = CROP_CATALOG.get(crop_key.lower())
    if not meta:
        return {}

    min_yield, max_yield = meta["yield_range_quintal_per_acre"]
    avg_yield = (min_yield + max_yield) / 2.0
    price_per_q = meta["avg_mandi_price_per_quintal"]
    cost_per_acre = meta["production_cost_per_acre"]

    total_yield = round(avg_yield * area_acres, 1)
    gross_revenue = round(total_yield * price_per_q, 0)
    total_cost = round(cost_per_acre * area_acres, 0)
    net_profit = round(gross_revenue - total_cost, 0)
    roi_percent = round((net_profit / total_cost) * 100, 1) if total_cost > 0 else 0

    return {
        "crop": meta["name"],
        "hindi_name": meta["hindi_name"],
        "category": meta["category"],
        "season": meta["season"],
        "duration_days": meta["duration_days"],
        "water_requirement": meta["water_requirement"],
        "soil_pref": meta["soil_pref"],
        "area_acres": area_acres,
        "estimated_yield_quintal": total_yield,
        "avg_mandi_rate_per_quintal": price_per_q,
        "estimated_cost_rs": total_cost,
        "estimated_revenue_rs": gross_revenue,
        "estimated_net_profit_rs": net_profit,
        "roi_percent": roi_percent,
        "risk_level": meta["risk_level"],
        "agronomic_reason": meta["suitability_reason"]
    }
