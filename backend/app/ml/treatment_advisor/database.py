"""
AgriMind AI — Verified Pesticide & Agro-Chemical Knowledge Base
Contains Central Insecticides Board & Registration Committee (CIBRC) approved chemicals,
certified organic bio-controls, and banned hazardous chemical guardrails.
"""

# ─── Banned / Severely Restricted Chemical Guardrail List ────────────────────
BANNED_CHEMICALS = {
    "endosulfan": {
        "chemical": "Endosulfan",
        "trade_names": ["Thiodan", "Endocel", "Hildan"],
        "aliases": ["Endosulphan", "एंडोसल्फान", "एन्डोसल्फान"],
        "status": "Strictly Banned Globally & in India",
        "reason": "Extreme environmental persistence, endocrine disruption, and congenital disorders (Supreme Court ban).",
        "hazard_category": "Red Label (Extremely Toxic)",
        "notification_ref": "Supreme Court of India Order (WP(C) No. 213/2011) & MoAFW Notification S.O. 1224(E)",
        "safe_alternatives": [
            "Emamectin Benzoate 5% SG (4-5 g per 15L pump) for bollworm & caterpillars",
            "Chlorantraniliprole 18.5% SC (Coragen - 6 ml per 15L pump)",
            "Neem Oil 10,000 PPM (Azadirachtin - 30 ml per 15L pump)"
        ]
    },
    "monocrotophos": {
        "chemical": "Monocrotophos",
        "trade_names": ["Nuvacron", "Monocil", "Phoskill"],
        "aliases": ["Monocrotofos", "मोनोक्रोटोफॉस", "मोनोक्रोटोफास", "नुवाक्रॉन"],
        "status": "Banned on Vegetables in India",
        "reason": "High acute mammalian neurotoxicity and acute bird/bee mortality.",
        "hazard_category": "Red Label (Highly Toxic)",
        "notification_ref": "CIBRC Ban Notification No. 17-2/2014-PP.I",
        "safe_alternatives": [
            "Flonicamid 50% WG (Ulala - 6 g per 15L pump) for sucking pests",
            "Acetamiprid 20% SP (4 g per 15L pump)",
            "Lecanicillium lecanii bio-pesticide (50 g per 15L pump)"
        ]
    },
    "carbofuran": {
        "chemical": "Carbofuran",
        "trade_names": ["Furadan 3G", "Carbofur"],
        "aliases": ["कार्बोफ्यूरान", "कार्बोफुरान", "फ्यूराडान"],
        "status": "Banned / Withdrawn in India",
        "reason": "Systemic cholinesterase inhibitor causing high acute wildlife and ground water toxicity.",
        "hazard_category": "Red Label (Extremely Toxic)",
        "notification_ref": "Gazette of India Notification S.O. 3951(E)",
        "safe_alternatives": [
            "Trichoderma viride + Pseudomonas fluorescens soil application",
            "Chlorantraniliprole 0.4% GR (4 kg per acre soil application)"
        ]
    },
    "methyl parathion": {
        "chemical": "Methyl Parathion",
        "trade_names": ["Metacid 50", "Folidol"],
        "aliases": ["Parathion-methyl", "मिथाइल पैराथियान", "मिथाइल पैराथियॉन"],
        "status": "Banned in India",
        "reason": "Extremely dangerous organophosphate with severe worker exposure mortality risks.",
        "hazard_category": "Red Label",
        "notification_ref": "Ministry of Agriculture Gazette Notification S.O. 520(E)",
        "safe_alternatives": [
            "Spinetoram 11.7% SC (Delegate - 18 ml per 15L pump)",
            "Bacillus thuringiensis (Bt) kurstaki (30 g per 15L pump)"
        ]
    },
    "dichlorvos": {
        "chemical": "Dichlorvos (DDVP)",
        "trade_names": ["Nuvan", "Vapona", "Doom"],
        "aliases": ["DDVP", "Dichlorovos", "डाइक्लोरवॉस", "डाइक्लोरवास", "डीडीवीपी", "नुवान"],
        "status": "Banned for Domestic & Most Crop Applications",
        "reason": "High inhalation vapor toxicity and suspected carcinogenicity.",
        "hazard_category": "Yellow Label",
        "notification_ref": "CIBRC Resolution on Insecticides Act 1968",
        "safe_alternatives": [
            "Azadirachtin 5% (Neem-based broad spectrum repellant)",
            "Diafenthiuron 50% WP (Pegasus - 20 g per 15L pump)"
        ]
    },
    "paraquat": {
        "chemical": "Paraquat Dichloride",
        "trade_names": ["Gramoxone", "Uniquat"],
        "aliases": ["पैराक्वाट", "पेराक्वाट", "ग्रामोक्सोन"],
        "status": "Severely Restricted",
        "reason": "Fatal if ingested; causes progressive pulmonary fibrosis with no known antidote.",
        "hazard_category": "Red Label",
        "notification_ref": "Insecticide Rule 1971 / CIBRC Restriction",
        "safe_alternatives": [
            "Manual or mechanical weed mulching",
            "Glufosinate Ammonium 13.5% SL (directed spray with hood)"
        ]
    },
    "phorate": {
        "chemical": "Phorate 10G",
        "trade_names": ["Thimet 10G", "Foratox"],
        "aliases": ["फोरेट", "थिमेट"],
        "status": "Banned in India",
        "reason": "Severe neurotoxic granular chemical posing life-threatening risks to applicators.",
        "hazard_category": "Red Label",
        "notification_ref": "Gazette S.O. 3951(E)",
        "safe_alternatives": [
            "Neem cake soil application (150-200 kg per acre)",
            "Cartap Hydrochloride 4% GR (7.5 kg per acre)"
        ]
    },
    "phosphamidon": {
        "chemical": "Phosphamidon",
        "trade_names": ["Dimecron"],
        "aliases": ["फॉस्फामिडॉन", "फास्फामिडान"],
        "status": "Banned in India",
        "reason": "Organophosphate with rapid systemic poisoning danger.",
        "hazard_category": "Red Label",
        "notification_ref": "MoAFW Gazette S.O. 837(E)",
        "safe_alternatives": [
            "Thiamethoxam 25% WG (5 g per 15L pump)",
            "Beauveria bassiana bio-insecticide (40 g per 15L pump)"
        ]
    },
    "chlorpyrifos": {
        "chemical": "Chlorpyrifos (Restricted)",
        "trade_names": ["Dursban", "Radar"],
        "aliases": ["Chlorpyriphos", "Chloropyrifos", "क्लोरपायरीफॉस", "क्लोरपाइरीफॉस", "क्लोरपायरीफास", "डर्सबान"],
        "status": "Restricted / Phased-out on food crops",
        "reason": "Developmental neurotoxicity concerns in children and long-term aquatic hazard.",
        "hazard_category": "Yellow Label",
        "notification_ref": "MoAFW Draft Gazette on 27 Pesticides",
        "safe_alternatives": [
            "Fipronil 5% SC (30 ml per 15L pump)",
            "Steinernema feltiae beneficial entomopathogenic nematodes"
        ]
    },
    "memc": {
        "chemical": "MEMC (Methoxy Ethyl Mercury Chloride)",
        "trade_names": ["Emisan-6", "Emisan"],
        "aliases": ["Methoxy Ethyl Mercury Chloride", "Methoxyethyl Mercury Chloride"],
        "status": "Banned in India (manufacture, import and use)",
        "reason": "Organo-mercury seed dressing: mercury is highly toxic and persists in soil and food chains.",
        "hazard_category": "Red Label (Extremely Toxic)",
        "notification_ref": "MoAFW Notification S.O. 3951(E) dated 8 August 2018",
        "safe_alternatives": [
            "Trichoderma bio-fungicide seed/tuber treatment (dose as on the product label)",
            "Certified disease-free seed tubers / seed from an approved source"
        ]
    }
}

# ─── Certified Chemical Pesticides (CIBRC Standard) ──────────────────────────
APPROVED_PESTICIDES = [
    {
        "id": "pest_01",
        "name": "Mancozeb 75% WP",
        "active_ingredient": "Mancozeb",
        "type": "Fungicide (Contact Protectant)",
        "frac_code": "M03 (Multi-site)",
        "target_diseases": ["Early Blight", "Late Blight", "Apple Scab", "Leaf Spot", "Black Rot", "Rust"],
        "target_crops": ["Tomato", "Potato", "Apple", "Grape", "Chilli", "Onion"],
        "dosage_per_litre_gm": 2.0,
        "dosage_per_acre_gm": 600,
        "pre_harvest_interval_days": 7,
        "bee_toxicity": "Low",
        "precautions": "Apply early before visual spore spread. Ensure complete coverage of both upper and lower leaf surfaces.",
        "approved": True
    },
    {
        "id": "pest_02",
        "name": "Azoxystrobin 18.2% + Difenoconazole 11.4% SC",
        "active_ingredient": "Azoxystrobin + Difenoconazole",
        "type": "Fungicide (Broad-spectrum Systemic)",
        "frac_code": "11 + 3",
        "target_diseases": ["Early Blight", "Target Spot", "Powdery Mildew", "Anthracnose", "Gray Leaf Spot"],
        "target_crops": ["Tomato", "Chilli", "Corn (Maize)", "Grape", "Onion"],
        "dosage_per_litre_gm": 1.0,  # ml
        "dosage_per_acre_gm": 200,   # ml
        "pre_harvest_interval_days": 5,
        "bee_toxicity": "Moderate",
        "precautions": "Do not apply more than 2 consecutive sprays to prevent fungal resistance.",
        "approved": True
    },
    {
        "id": "pest_03",
        "name": "Metalaxyl-M 4% + Mancozeb 64% WP",
        "active_ingredient": "Metalaxyl-M + Mancozeb",
        "type": "Fungicide (Systemic & Contact)",
        "frac_code": "4 + M03",
        "target_diseases": ["Late Blight", "Downy Mildew", "Damping-off"],
        "target_crops": ["Potato", "Tomato", "Grape", "Mustard"],
        "dosage_per_litre_gm": 2.5,
        "dosage_per_acre_gm": 750,
        "pre_harvest_interval_days": 7,
        "bee_toxicity": "Low",
        "precautions": "CRITICAL EMERGENCY: Apply within 24-48 hours of weather alert or first symptom.",
        "approved": True
    },
    {
        "id": "pest_04",
        "name": "Copper Oxychloride 50% WP",
        "active_ingredient": "Copper Oxychloride",
        "type": "Bactericide & Fungicide (Contact)",
        "frac_code": "M01",
        "target_diseases": ["Bacterial Spot", "Bacterial Canker", "Anthracnose", "Black Rot", "Leaf Blight"],
        "target_crops": ["Tomato", "Bell Pepper", "Peach", "Grape", "Citrus", "Pomegranate"],
        "dosage_per_litre_gm": 2.5,
        "dosage_per_acre_gm": 800,
        "pre_harvest_interval_days": 5,
        "bee_toxicity": "Low",
        "precautions": "Do not spray in extreme heat (>32°C). Do not mix directly with acidic fertilizers.",
        "approved": True
    },
    {
        "id": "pest_05",
        "name": "Streptomycin Sulfate 9% + Tetracycline Hydrochloride 1% SP",
        "active_ingredient": "Streptomycin + Tetracycline",
        "type": "Bactericide (Systemic Antibiotic)",
        "frac_code": "25",
        "target_diseases": ["Bacterial Spot", "Bacterial Blight", "Bacterial Wilt"],
        "target_crops": ["Tomato", "Bell Pepper", "Pomegranate", "Citrus", "Rice"],
        "dosage_per_litre_gm": 0.5,
        "dosage_per_acre_gm": 50,
        "pre_harvest_interval_days": 10,
        "bee_toxicity": "Low",
        "precautions": "Always tank-mix with Copper Oxychloride (2g/L) for maximum bactericidal efficacy.",
        "approved": True
    },
    {
        "id": "pest_06",
        "name": "Wettable Sulfur 80% WDG",
        "active_ingredient": "Sulfur",
        "type": "Fungicide & Acaricide (Contact)",
        "frac_code": "M02",
        "target_diseases": ["Powdery Mildew", "Rust", "Two-Spotted Spider Mites"],
        "target_crops": ["Grape", "Cherry", "Apple", "Squash", "Mango", "Chilli"],
        "dosage_per_litre_gm": 2.5,
        "dosage_per_acre_gm": 750,
        "pre_harvest_interval_days": 3,
        "bee_toxicity": "Low",
        "precautions": "Do not apply within 14 days of any oil spray. Never apply when temperature exceeds 30°C.",
        "approved": True
    },
    {
        "id": "pest_07",
        "name": "Hexaconazole 5% SC",
        "active_ingredient": "Hexaconazole",
        "type": "Fungicide (Systemic Triazole)",
        "frac_code": "3",
        "target_diseases": ["Powdery Mildew", "Sheath Blight", "Scab", "Tikka Leaf Spot"],
        "target_crops": ["Grape", "Apple", "Rice", "Groundnut", "Mango"],
        "dosage_per_litre_gm": 1.0,  # ml
        "dosage_per_acre_gm": 300,   # ml
        "pre_harvest_interval_days": 14,
        "bee_toxicity": "Moderate",
        "precautions": "Provide protective mask; apply in early morning hours under calm wind conditions.",
        "approved": True
    },
    {
        "id": "pest_08",
        "name": "Chlorothalonil 75% WP",
        "active_ingredient": "Chlorothalonil",
        "type": "Fungicide (Broad-spectrum Multi-site)",
        "frac_code": "M05",
        "target_diseases": ["Early Blight", "Septoria Leaf Spot", "Target Spot", "Anthracnose"],
        "target_crops": ["Tomato", "Potato", "Groundnut", "Watermelon"],
        "dosage_per_litre_gm": 2.0,
        "dosage_per_acre_gm": 600,
        "pre_harvest_interval_days": 7,
        "bee_toxicity": "Low",
        "precautions": "Excellent rain-fastness. Wear protective eye goggles during spray preparation.",
        "approved": True
    },
    {
        "id": "pest_09",
        "name": "Spiromesifen 22.9% SC",
        "active_ingredient": "Spiromesifen",
        "type": "Acaricide / Insecticide (Lipid Synthesis Inhibitor)",
        "frac_code": "IRAC 23",
        "target_diseases": ["Two-Spotted Spider Mites", "Whiteflies", "Mite Gall"],
        "target_crops": ["Tomato", "Brinjal", "Chilli", "Cotton", "Tea"],
        "dosage_per_litre_gm": 1.0,  # ml
        "dosage_per_acre_gm": 200,   # ml
        "pre_harvest_interval_days": 5,
        "bee_toxicity": "Low",
        "precautions": "Direct spray to the underside of foliage where spider mite colonies feed.",
        "approved": True
    },
    {
        "id": "pest_10",
        "name": "Diafenthiuron 50% WP",
        "active_ingredient": "Diafenthiuron",
        "type": "Insecticide / Acaricide",
        "frac_code": "IRAC 12A",
        "target_diseases": ["Whiteflies (TYLCV vector)", "Mites", "Aphids", "Thrips"],
        "target_crops": ["Tomato", "Cotton", "Chilli", "Cabbage"],
        "dosage_per_litre_gm": 1.2,
        "dosage_per_acre_gm": 250,
        "pre_harvest_interval_days": 10,
        "bee_toxicity": "High (Spray post-dusk)",
        "precautions": "Photodegrades in sunlight into more active derivative; spray in late afternoon to minimize bee hazard.",
        "approved": True
    },
    {
        "id": "pest_11",
        "name": "Imidacloprid 17.8% SL",
        "active_ingredient": "Imidacloprid",
        "type": "Systemic Neonicotinoid Insecticide",
        "frac_code": "IRAC 4A",
        "target_diseases": ["Asian Citrus Psyllid (HLB vector)", "Aphids", "Jassids", "Thrips"],
        "target_crops": ["Citrus", "Cotton", "Rice", "Sugarcane", "Chilli"],
        "dosage_per_litre_gm": 0.4,  # ml
        "dosage_per_acre_gm": 80,    # ml
        "pre_harvest_interval_days": 15,
        "bee_toxicity": "Very High (Strictly avoid during active bloom)",
        "precautions": "NEVER spray during flowering when honeybees are foraging.",
        "approved": True
    }
]

# ─── Certified Organic & Biological Controls ─────────────────────────────────
ORGANIC_REMEDIES = [
    {
        "name": "Trichoderma harzianum 1% WP (Bio-Fungicide)",
        "type": "Biological Beneficial Fungus",
        "target_diseases": ["Damping-off", "Root Rot", "Wilt", "Early Blight Prophylaxis"],
        "dosage_per_litre": "5.0 g per litre of water (foliar spray) or 2 kg/acre in FYM manure",
        "safety_interval_days": 0,
        "safety_category": "Green (100% Eco-Safe)",
        "benefits": "Colonizes plant roots and foliage, actively parasitizes pathogenic fungi, and stimulates plant immunity."
    },
    {
        "name": "Neem Oil 10,000 PPM (Azadirachtin 1%)",
        "type": "Botanical Insecticide & Antifeedant",
        "target_diseases": ["Whiteflies", "Two-Spotted Spider Mites", "Aphids", "Powdery Mildew prevention"],
        "dosage_per_litre": "3.0 - 4.0 ml per litre with 1 ml liquid soap surfactant",
        "safety_interval_days": 0,
        "safety_category": "Green (Organic Certified)",
        "benefits": "Disrupts insect hormonal molting, acts as an oviposition deterrent, and suppresses fungal spore germination."
    },
    {
        "name": "Pseudomonas fluorescens 1% WP (Bio-Bactericide)",
        "type": "Beneficial Soil & Foliar Bacterium",
        "target_diseases": ["Bacterial Spot", "Bacterial Blight", "Sheath Blight", "Downy Mildew"],
        "dosage_per_litre": "5.0 g per litre of water",
        "safety_interval_days": 0,
        "safety_category": "Green (100% Eco-Safe)",
        "benefits": "Produces siderophores that starve pathogens of iron and synthesizes natural antibiotic phenazines."
    },
    {
        "name": "Beauveria bassiana 1.15% WP (Entomopathogenic Fungus)",
        "type": "Biological Insect Controller",
        "target_diseases": ["Whitefly nymphs", "Thrips", "Caterpillars", "Beetle grubs"],
        "dosage_per_litre": "5.0 g per litre of water",
        "safety_interval_days": 0,
        "safety_category": "Green (Eco-Safe)",
        "benefits": "Fungal spores penetrate insect cuticles directly, proliferating inside and eliminating insect vectors without chemicals."
    },
    {
        "name": "Potassium Bicarbonate (Organic Mineral Spray)",
        "type": "Organic Contact Fungicide",
        "target_diseases": ["Powdery Mildew", "Black Rot", "Leaf Scorch"],
        "dosage_per_litre": "3.0 - 4.0 g per litre of water",
        "safety_interval_days": 1,
        "safety_category": "Green (Food-Grade Safe)",
        "benefits": "Alters surface pH on leaf blades, desiccating fungal mycelium within hours of application."
    }
]
