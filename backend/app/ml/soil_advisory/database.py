"""
ICAR (Indian Council of Agricultural Research) & Soil Health Card (SHC) Knowledge Base
Contains standardized nutrient classification thresholds, crop-specific Recommended Dose of Fertilizers (RDF),
fertilizer conversion factors, commercial packaging, and bio-fertilizer protocols.
"""

# ICAR Standard Nutrient Classification Thresholds (kg/ha for macronutrients, % for OC, ppm for micronutrients)
SOIL_BENCHMARKS = {
    "nitrogen": {
        "unit": "kg/ha",
        "low_max": 280.0,
        "medium_max": 560.0,
        "label": "Available Nitrogen (N)",
        "description": "Primary driver of vegetative vigor, chlorophyll synthesis, and vegetative biomass."
    },
    "phosphorus": {
        "unit": "kg/ha",
        "low_max": 10.0,
        "medium_max": 25.0,
        "label": "Available Phosphorus (P₂O₅)",
        "description": "Critical for root architecture, energy transfer (ATP), and early crop establishment."
    },
    "potassium": {
        "unit": "kg/ha",
        "low_max": 108.0,
        "medium_max": 280.0,
        "label": "Available Potassium (K₂O)",
        "description": "Regulates stomatal conductance, water stress tolerance, disease resistance, and grain filling."
    },
    "organic_carbon": {
        "unit": "%",
        "low_max": 0.50,
        "medium_max": 0.75,
        "label": "Organic Carbon (OC)",
        "description": "Fundamental proxy for microbial biodiversity, cation exchange capacity (CEC), and soil water holding capacity."
    },
    "ph": {
        "unit": "pH scale",
        "very_acidic_max": 5.5,
        "acidic_max": 6.5,
        "neutral_max": 7.5,
        "alkaline_max": 8.5,
        "label": "Soil Reaction (pH)",
        "description": "Governs chemical solubility and bioavailability of all primary and micronutrients."
    },
    "electrical_conductivity": {
        "unit": "dS/m",
        "normal_max": 1.0,
        "critical_max": 2.0,
        "label": "Electrical Conductivity (EC)",
        "description": "Measures total soluble salt concentration and soil salinity risk."
    },
    "micronutrients": {
        "zinc": {"unit": "ppm (mg/kg)", "critical_level": 0.60, "label": "Zinc (Zn)"},
        "iron": {"unit": "ppm (mg/kg)", "critical_level": 4.50, "label": "Iron (Fe)"},
        "copper": {"unit": "ppm (mg/kg)", "critical_level": 0.20, "label": "Copper (Cu)"},
        "manganese": {"unit": "ppm (mg/kg)", "critical_level": 2.00, "label": "Manganese (Mn)"},
        "boron": {"unit": "ppm (mg/kg)", "critical_level": 0.50, "label": "Boron (B)"},
        "sulphur": {"unit": "ppm (mg/kg)", "critical_level": 10.0, "label": "Available Sulphur (S)"}
    }
}

# Crop Recommended Dose of Fertilizers (RDF) in kg/hectare (N : P2O5 : K2O)
# (1 Hectare = 2.47105 Acres; 1 Acre = 0.404686 Hectare)
CROP_RDF = {
    "rice": {
        "crop_name": "Paddy / Rice",
        "category": "Cereal",
        "standard_rdf": {"N": 120.0, "P": 60.0, "K": 40.0},
        "split_ratio": {"basal": 0.50, "vegetative": 0.25, "panicle": 0.25},
        "recommended_biofertilizers": ["Azospirillum", "Phosphobacteria (PSB)", "Blue Green Algae (BGA)"],
        "fym_tonnes_per_acre": 4.0,
        "zinc_requirement_kg_per_acre": 10.0
    },
    "wheat": {
        "crop_name": "Wheat",
        "category": "Cereal",
        "standard_rdf": {"N": 120.0, "P": 60.0, "K": 40.0},
        "split_ratio": {"basal": 0.50, "crown_root": 0.25, "flowering": 0.25},
        "recommended_biofertilizers": ["Azotobacter", "Phosphobacteria (PSB)"],
        "fym_tonnes_per_acre": 4.0,
        "zinc_requirement_kg_per_acre": 8.0
    },
    "cotton": {
        "crop_name": "Cotton (Bt)",
        "category": "Cash / Fibre",
        "standard_rdf": {"N": 120.0, "P": 60.0, "K": 60.0},
        "split_ratio": {"basal": 0.25, "squaring": 0.50, "boll_formation": 0.25},
        "recommended_biofertilizers": ["Azotobacter", "PSB", "Potash Mobilizing Bacteria (KMB)"],
        "fym_tonnes_per_acre": 5.0,
        "zinc_requirement_kg_per_acre": 10.0
    },
    "maize": {
        "crop_name": "Maize / Corn",
        "category": "Cereal",
        "standard_rdf": {"N": 120.0, "P": 60.0, "K": 40.0},
        "split_ratio": {"basal": 0.33, "knee_high": 0.33, "tasseling": 0.34},
        "recommended_biofertilizers": ["Azotobacter", "PSB"],
        "fym_tonnes_per_acre": 4.0,
        "zinc_requirement_kg_per_acre": 10.0
    },
    "sugarcane": {
        "crop_name": "Sugarcane",
        "category": "Cash",
        "standard_rdf": {"N": 250.0, "P": 115.0, "K": 115.0},
        "split_ratio": {"basal": 0.10, "tillering_45d": 0.40, "tillering_90d": 0.30, "earthing_up_120d": 0.20},
        "recommended_biofertilizers": ["Gluconacetobacter diazotrophicus", "PSB", "KMB"],
        "fym_tonnes_per_acre": 10.0,
        "zinc_requirement_kg_per_acre": 15.0
    },
    "soybean": {
        "crop_name": "Soybean",
        "category": "Legume / Oilseed",
        "standard_rdf": {"N": 30.0, "P": 60.0, "K": 40.0},  # Legumes fix atmospheric N, require lower starter N
        "split_ratio": {"basal": 1.0, "top_dressing": 0.0},
        "recommended_biofertilizers": ["Rhizobium japonicum", "PSB", "Trichoderma"],
        "fym_tonnes_per_acre": 3.0,
        "zinc_requirement_kg_per_acre": 6.0
    },
    "tomato": {
        "crop_name": "Tomato",
        "category": "Horticulture",
        "standard_rdf": {"N": 150.0, "P": 100.0, "K": 120.0},
        "split_ratio": {"basal": 0.30, "vegetative_30d": 0.40, "fruiting_60d": 0.30},
        "recommended_biofertilizers": ["Azospirillum", "PSB", "Mycorrhiza (VAM)"],
        "fym_tonnes_per_acre": 8.0,
        "zinc_requirement_kg_per_acre": 10.0
    },
    "potato": {
        "crop_name": "Potato",
        "category": "Horticulture",
        "standard_rdf": {"N": 180.0, "P": 100.0, "K": 150.0},
        "split_ratio": {"basal": 0.50, "tuber_initiation": 0.50},
        "recommended_biofertilizers": ["Azotobacter", "PSB", "KMB"],
        "fym_tonnes_per_acre": 8.0,
        "zinc_requirement_kg_per_acre": 10.0
    },
    "onion": {
        "crop_name": "Onion",
        "category": "Horticulture",
        "standard_rdf": {"N": 100.0, "P": 50.0, "K": 50.0},
        "split_ratio": {"basal": 0.50, "bulb_enlargement": 0.50},
        "recommended_biofertilizers": ["Azotobacter", "PSB"],
        "fym_tonnes_per_acre": 6.0,
        "zinc_requirement_kg_per_acre": 8.0
    },
    "chickpea": {
        "crop_name": "Chickpea / Gram",
        "category": "Legume / Pulse",
        "standard_rdf": {"N": 20.0, "P": 50.0, "K": 20.0},
        "split_ratio": {"basal": 1.0, "top_dressing": 0.0},
        "recommended_biofertilizers": ["Rhizobium ciceri", "PSB"],
        "fym_tonnes_per_acre": 3.0,
        "zinc_requirement_kg_per_acre": 5.0
    },
    "mustard": {
        "crop_name": "Mustard / Rapeseed",
        "category": "Oilseed",
        "standard_rdf": {"N": 80.0, "P": 40.0, "K": 40.0},
        "split_ratio": {"basal": 0.50, "flowering": 0.50},
        "recommended_biofertilizers": ["Azotobacter", "PSB", "Sulphur Oxidizing Bacteria"],
        "fym_tonnes_per_acre": 4.0,
        "zinc_requirement_kg_per_acre": 8.0
    },
    "groundnut": {
        "crop_name": "Groundnut / Peanut",
        "category": "Legume / Oilseed",
        "standard_rdf": {"N": 25.0, "P": 50.0, "K": 75.0},
        "split_ratio": {"basal": 1.0, "top_dressing": 0.0},
        "recommended_biofertilizers": ["Rhizobium", "PSB"],
        "fym_tonnes_per_acre": 4.0,
        "zinc_requirement_kg_per_acre": 8.0
    }
}

# Commercial Fertilizer Specs
FERTILIZERS = {
    "urea": {
        "name": "Neem Coated Urea",
        "grade": "46-0-0",
        "n_pct": 0.46,
        "p_pct": 0.0,
        "k_pct": 0.0,
        "bag_weight_kg": 45.0,
        "approx_bag_price_inr": 266.50,
        "govt_subsidized": True
    },
    "dap": {
        "name": "Di-Ammonium Phosphate (DAP)",
        "grade": "18-46-0",
        "n_pct": 0.18,
        "p_pct": 0.46,
        "k_pct": 0.0,
        "bag_weight_kg": 50.0,
        "approx_bag_price_inr": 1350.00,
        "govt_subsidized": True
    },
    "ssp": {
        "name": "Single Super Phosphate (SSP)",
        "grade": "0-16-0 + 11% S + 19% Ca",
        "n_pct": 0.0,
        "p_pct": 0.16,
        "k_pct": 0.0,
        "s_pct": 0.11,
        "ca_pct": 0.19,
        "bag_weight_kg": 50.0,
        "approx_bag_price_inr": 500.00,
        "govt_subsidized": True
    },
    "mop": {
        "name": "Muriate of Potash (MOP)",
        "grade": "0-0-60",
        "n_pct": 0.0,
        "p_pct": 0.0,
        "k_pct": 0.60,
        "bag_weight_kg": 50.0,
        "approx_bag_price_inr": 1650.00,
        "govt_subsidized": True
    },
    "zinc_sulphate": {
        "name": "Zinc Sulphate Heptahydrate (21% Zn)",
        "grade": "21% Zn + 10% S",
        "bag_weight_kg": 25.0,
        "approx_bag_price_inr": 950.00
    },
    "gypsum": {
        "name": "Agricultural Grade Gypsum (CaSO4·2H2O)",
        "purpose": "Alkali/Sodic soil reclamation and secondary calcium/sulphur nutrition",
        "bag_weight_kg": 50.0,
        "approx_bag_price_inr": 250.00
    },
    "lime": {
        "name": "Agricultural Dolomitic Lime / Limestone (CaCO3)",
        "purpose": "Acidic soil neutralization and pH buffering",
        "bag_weight_kg": 50.0,
        "approx_bag_price_inr": 280.00
    }
}
