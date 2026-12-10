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
        "status": "Banned for manufacture, import and use in India",
        "reason": "Extreme environmental persistence, endocrine disruption, and congenital disorders (Supreme Court ban).",
        "hazard_category": "Red Label (Extremely Toxic)",
        "notification_ref": "Supreme Court of India ad-interim order in Writ Petition (Civil) No. 213 of 2011 dated 13 May 2011, finally disposed of 10 January 2017",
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
        "status": "Restricted in India: banned for use on vegetables; registrations of the 36% SL formulation stand cancelled one year after S.O. 4294(E) (sale and use only to clear existing stock until its expiry)",
        "reason": "High acute mammalian neurotoxicity and acute bird/bee mortality.",
        "hazard_category": "Red Label (Highly Toxic)",
        "notification_ref": "S.O. 1482(E) dated 10 October 2005; S.O. 4294(E) dated 3 October 2023",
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
        "status": "Restricted in India: all formulations except Carbofuran 3% encapsulated granule (CG), used as per its crop labels, are stopped from use",
        "reason": "Systemic cholinesterase inhibitor causing high acute wildlife and ground water toxicity.",
        "hazard_category": "Red Label (Extremely Toxic)",
        "notification_ref": "S.O. 4294(E) dated 3 October 2023",
        "safe_alternatives": [
            "Trichoderma viride + Pseudomonas fluorescens soil application",
            "Chlorantraniliprole 0.4% GR (4 kg per acre soil application)"
        ]
    },
    "methyl parathion": {
        "chemical": "Methyl Parathion",
        "trade_names": ["Metacid 50", "Folidol"],
        "aliases": ["Parathion-methyl", "मिथाइल पैराथियान", "मिथाइल पैराथियॉन"],
        "status": "Banned for manufacture, import and use in India",
        "reason": "Extremely dangerous organophosphate with severe worker exposure mortality risks.",
        "hazard_category": "Red Label",
        "notification_ref": "S.O. 3951(E) dated 8 August 2018",
        "safe_alternatives": [
            "Spinetoram 11.7% SC (Delegate - 18 ml per 15L pump)",
            "Bacillus thuringiensis (Bt) kurstaki (30 g per 15L pump)"
        ]
    },
    "dichlorvos": {
        "chemical": "Dichlorvos (DDVP)",
        "trade_names": ["Nuvan", "Vapona", "Doom"],
        "aliases": ["DDVP", "Dichlorovos", "डाइक्लोरवॉस", "डाइक्लोरवास", "डीडीवीपी", "नुवान"],
        "status": "Banned for manufacture, import and use in India (manufacture allowed for export only)",
        "reason": "High inhalation vapor toxicity and suspected carcinogenicity.",
        "hazard_category": "Yellow Label",
        "notification_ref": "S.O. 3951(E) dated 8 August 2018; S.O. 1196(E) dated 20 March 2020",
        "safe_alternatives": [
            "Azadirachtin 5% (Neem-based broad spectrum repellant)",
            "Diafenthiuron 50% WP (Pegasus - 20 g per 15L pump)"
        ]
    },
    "paraquat": {
        "chemical": "Paraquat (dichloride and dimethyl sulphate)",
        "trade_names": ["Gramoxone", "Uniquat"],
        "aliases": ["पैराक्वाट", "पेराक्वाट", "ग्रामोक्सोन"],
        "status": "Banned for manufacture, import and use in India",
        "reason": "Fatal if ingested; causes progressive pulmonary fibrosis with no known antidote.",
        "hazard_category": "Red Label",
        "notification_ref": "Paraquat Dichloride: S.O. 5234(E) dated 22 September 2026; Paraquat Dimethyl Sulphate: on the banned list",
        "safe_alternatives": [
            "Manual or mechanical weed mulching",
            "Glufosinate Ammonium 13.5% SL (directed spray with hood)"
        ]
    },
    "phorate": {
        "chemical": "Phorate",
        "trade_names": ["Thimet 10G", "Foratox"],
        "aliases": ["फोरेट", "थिमेट"],
        "status": "Banned for manufacture, import and use in India (manufacture allowed for export only)",
        "reason": "Severe neurotoxic granular chemical posing life-threatening risks to applicators.",
        "hazard_category": "Red Label",
        "notification_ref": "S.O. 3951(E) dated 8 August 2018; S.O. 1196(E) dated 20 March 2020",
        "safe_alternatives": [
            "Neem cake soil application (150-200 kg per acre)",
            "Cartap Hydrochloride 4% GR (7.5 kg per acre)"
        ]
    },
    "phosphamidon": {
        "chemical": "Phosphamidon",
        "trade_names": ["Dimecron"],
        "aliases": ["फॉस्फामिडॉन", "फास्फामिडान"],
        "status": "Banned for manufacture, import and use in India",
        "reason": "Organophosphate with rapid systemic poisoning danger.",
        "hazard_category": "Red Label",
        "notification_ref": "S.O. 3951(E) dated 8 August 2018",
        "safe_alternatives": [
            "Thiamethoxam 25% WG (5 g per 15L pump)",
            "Beauveria bassiana bio-insecticide (40 g per 15L pump)"
        ]
    },
    "chlorpyrifos": {
        "chemical": "Chlorpyrifos (Restricted)",
        "trade_names": ["Dursban", "Radar"],
        "aliases": ["Chlorpyriphos", "Chloropyrifos", "क्लोरपायरीफॉस", "क्लोरपाइरीफॉस", "क्लोरपायरीफास", "डर्सबान"],
        "status": "Restricted in India: banned for use on ber, citrus and tobacco",
        "reason": "Developmental neurotoxicity concerns in children and long-term aquatic hazard.",
        "hazard_category": "Yellow Label",
        "notification_ref": "S.O. 4294(E) dated 3 October 2023",
        "safe_alternatives": [
            "Fipronil 5% SC (30 ml per 15L pump)",
            "Steinernema feltiae beneficial entomopathogenic nematodes"
        ]
    },
    "memc": {
        "chemical": "MEMC (Methoxy Ethyl Mercury Chloride)",
        "trade_names": ["Emisan-6", "Emisan"],
        "aliases": ["Methoxy Ethyl Mercury Chloride", "Methoxyethyl Mercury Chloride"],
        "status": "Banned for manufacture, import and use in India",
        "reason": "Organo-mercury seed dressing: mercury is highly toxic and persists in soil and food chains.",
        "hazard_category": "Red Label (Extremely Toxic)",
        "notification_ref": "S.O. 3951(E) dated 8 August 2018",
        "safe_alternatives": [
            "Trichoderma bio-fungicide seed/tuber treatment (dose as on the product label)",
            "Certified disease-free seed tubers / seed from an approved source"
        ]
    }
}

# ─── Official Government of India List (DPPQ&S, updated 31.10.2026) ─────────
# Source: Directorate of Plant Protection, Quarantine & Storage, "List of pesticides which are banned, refused
# registration and restricted in use", updated 31.10.2026 (downloaded 2026-12-10):
# https://ppqs.gov.in/sites/default/files/list_of_pesticides_which_are_banned_refused_registration_and_restricted_in_use%20%2831.10.26%29.pdf
# The curated entries above keep AgriMind's alternatives; their statuses and references follow this list.
# Chlorpyrifos, monocrotophos and carbofuran are only restricted by law, but AgriMind does not recommend them.
# The entries below record only what the list states: no reasons, hazard labels or alternatives are added.
OFFICIAL_LIST_REF = ("DPPQ&S list of pesticides banned, refused registration and restricted in use "
                     "(updated 31.10.2026)")
_BANNED = "Banned for manufacture, import and use in India"
_EXPORT_ONLY = "Banned for use in India (manufacture allowed for export only)"
_WITHDRAWN = "Withdrawn in India (until complete data are submitted and accepted by the Registration Committee)"
_REFUSED = "Refused registration in India"
_SO_1989 = "S.O. 569(E) dated 25 July 1989"
_SO_2001 = "S.O. 682(E) dated 17 July 2001"
_SO_2018 = "S.O. 3951(E) dated 8 August 2018"
_SO_2023 = "S.O. 4294(E) dated 3 October 2023"


def _listed(chemical, status, order="", trade_names=(), aliases=()):
    return {
        "chemical": chemical,
        "trade_names": list(trade_names),
        "aliases": list(aliases),
        "status": status,
        "reason": "On the Government of India's official list.",
        "hazard_category": "",
        "notification_ref": f"{order}; {OFFICIAL_LIST_REF}" if order else OFFICIAL_LIST_REF,
        "safe_alternatives": [],
    }


BANNED_CHEMICALS.update({
    # Banned for manufacture, import and use
    "alachlor": _listed("Alachlor", _BANNED, _SO_2018),
    "aldicarb": _listed("Aldicarb", _BANNED, _SO_2001, trade_names=["Temik"]),
    "aldrin": _listed("Aldrin", _BANNED),
    "benzene hexachloride": _listed("Benzene Hexachloride (BHC)", _BANNED, aliases=["BHC", "Hexachlorocyclohexane"]),
    "benomyl": _listed("Benomyl", _BANNED, _SO_2018, trade_names=["Benlate"], aliases=["बेनोमिल"]),
    "calcium cyanide": _listed("Calcium Cyanide", _BANNED),
    "carbaryl": _listed("Carbaryl", _BANNED, _SO_2018, trade_names=["Sevin"], aliases=["कार्बारिल", "कार्बेरिल"]),
    "chlorobenzilate": _listed("Chlorobenzilate", _BANNED, _SO_2001, aliases=["Chlorbenzilate"]),
    "chlordane": _listed("Chlordane", _BANNED),
    "chlorfenvinphos": _listed("Chlorfenvinphos", _BANNED, aliases=["Chlorofenvinphos"]),
    "copper acetoarsenite": _listed("Copper Acetoarsenite", _BANNED, aliases=["Paris green"]),
    "diazinon": _listed("Diazinon", _BANNED, _SO_2018, trade_names=["Basudin"], aliases=["डायझिनॉन", "डायजिनॉन"]),
    "dibromochloropropane": _listed("Dibromochloropropane (DBCP)", _BANNED, _SO_1989, aliases=["DBCP"]),
    "dicofol": _listed("Dicofol", _BANNED, _SO_2023, trade_names=["Kelthane"], aliases=["डायकोफॉल", "डाइकोफॉल"]),
    "dieldrin": _listed("Dieldrin", _BANNED, _SO_2001),
    # No "Karathane" trade name: that brand also covers Karathane Gold (meptyldinocap), a different fungicide.
    "dinocap": _listed("Dinocap", _BANNED, _SO_2023, aliases=["डायनोकॅप", "डाइनोकैप"]),
    "endrin": _listed("Endrin", _BANNED),
    "ethyl mercury chloride": _listed("Ethyl Mercury Chloride", _BANNED),
    "ethyl parathion": _listed("Ethyl Parathion", _BANNED, aliases=["Parathion"]),
    "ethylene dibromide": _listed("Ethylene Dibromide (EDB)", _BANNED, _SO_2001, aliases=["EDB"]),
    "fenarimol": _listed("Fenarimol", _BANNED, _SO_2018),
    "fenthion": _listed("Fenthion", _BANNED, _SO_2018, trade_names=["Lebaycid"], aliases=["फेन्थियॉन"]),
    "heptachlor": _listed("Heptachlor", _BANNED),
    "lindane": _listed("Lindane (Gamma-HCH)", _BANNED, aliases=["Gamma-HCH", "लिंडेन"]),
    "linuron": _listed("Linuron", _BANNED, _SO_2018),
    "maleic hydrazide": _listed("Maleic Hydrazide", _BANNED, _SO_2001),
    "menazon": _listed("Menazon", _BANNED),
    "methomyl": _listed("Methomyl", _BANNED, _SO_2023, trade_names=["Lannate"], aliases=["मिथोमिल", "मेथोमिल"]),
    "metoxuron": _listed("Metoxuron", _BANNED),
    "nitrofen": _listed("Nitrofen", _BANNED),
    "pentachloronitrobenzene": _listed("Pentachloro Nitrobenzene (PCNB)", _BANNED, _SO_1989,
                                       aliases=["Pentachloro Nitrobenzene", "PCNB", "Quintozene"]),
    "pentachlorophenol": _listed("Pentachlorophenol", _BANNED),
    "phenyl mercury acetate": _listed("Phenyl Mercury Acetate", _BANNED, aliases=["Phenylmercury acetate"]),
    "sodium cyanide": _listed("Sodium Cyanide",
                              "Banned in India for insecticidal use (other uses stay regulated as before)", _SO_2018),
    "sodium methane arsonate": _listed("Sodium Methane Arsonate", _BANNED),
    "tetradifon": _listed("Tetradifon", _BANNED),
    "thiometon": _listed("Thiometon", _BANNED, _SO_2018, trade_names=["Ekatin"]),
    "toxaphene": _listed("Toxaphene (Camphechlor)", _BANNED, _SO_1989, aliases=["Camphechlor"]),
    "triazophos": _listed("Triazophos", f"{_BANNED} (manufacture allowed for export only)",
                          f"{_SO_2018}; S.O. 1196(E) dated 20 March 2020", trade_names=["Hostathion"],
                          aliases=["ट्रायझोफॉस", "ट्रायजोफॉस", "ट्राइजोफॉस"]),
    "tridemorph": _listed("Tridemorph", _BANNED, _SO_2018, trade_names=["Calixin"]),
    "trichloroacetic acid": _listed("Trichloro Acetic Acid (TCA)", _BANNED, _SO_2001, aliases=["Trichloro acetic acid"]),
    "trichlorfon": _listed("Trichlorfon", _BANNED, _SO_2018, trade_names=["Dipterex"], aliases=["ट्रायक्लोरफॉन"]),
    # Banned for use, manufacture for export only (captafol 80% powder: see RESTRICTED_USES)
    "nicotine sulphate": _listed("Nicotine Sulphate", _EXPORT_ONLY, "S.O. 325(E) dated 11 May 1992",
                                 aliases=["Nicotine sulfate"]),
    # Withdrawn
    "dalapon": _listed("Dalapon", _WITHDRAWN),
    "ferbam": _listed("Ferbam", _WITHDRAWN),
    "formothion": _listed("Formothion", _WITHDRAWN),
    "nickel chloride": _listed("Nickel Chloride", _WITHDRAWN),
    "paradichlorobenzene": _listed("Paradichlorobenzene (PDCB)", _WITHDRAWN, aliases=["PDCB"]),
    "simazine": _listed("Simazine", _WITHDRAWN),
    "sirmate": _listed("Sirmate", _WITHDRAWN, "S.O. 2485(E) dated 24 September 2014"),
    "warfarin": _listed("Warfarin", _WITHDRAWN, "S.O. 915(E) dated 15 June 2006"),
    # Refused registration
    "2,4,5-t": _listed("2,4,5-T", _REFUSED, aliases=["2,4, 5-T", "2, 4, 5-T", "2,4,5 T", "245-T", "245T"]),
    "ammonium sulphamate": _listed("Ammonium Sulphamate", _REFUSED, aliases=["Ammonium sulfamate"]),
    "azinphos-ethyl": _listed("Azinphos Ethyl", _REFUSED, aliases=["Azinphos ethyl"]),
    "azinphos-methyl": _listed("Azinphos Methyl", _REFUSED, aliases=["Azinphos methyl"]),
    "binapacryl": _listed("Binapacryl", _REFUSED),
    "calcium arsenate": _listed("Calcium Arsenate", _REFUSED),
    "carbophenothion": _listed("Carbophenothion", _REFUSED),
    "chinomethionate": _listed("Chinomethionate", _REFUSED, trade_names=["Morestan"]),
    "dicrotophos": _listed("Dicrotophos", _REFUSED),
    "epn": _listed("EPN", _REFUSED),
    "fentin acetate": _listed("Fentin Acetate", _REFUSED),
    "fentin hydroxide": _listed("Fentin Hydroxide", _REFUSED),
    "lead arsenate": _listed("Lead Arsenate", _REFUSED),
    "leptophos": _listed("Leptophos", _REFUSED, trade_names=["Phosvel"]),
    "mephosfolan": _listed("Mephosfolan", _REFUSED),
    "mevinphos": _listed("Mevinphos", _REFUSED, trade_names=["Phosdrin"]),
    "disulfoton": _listed("Disulfoton (Thiodemeton)", _REFUSED, aliases=["Thiodemeton"]),
    "vamidothion": _listed("Vamidothion", _REFUSED),
    # Restricted, but withdrawn from or banned in agriculture
    "ddt": _listed("DDT (Dichloro Diphenyl Trichloroethane)",
                   "Withdrawn from use in agriculture in India (restricted to the public health programme)",
                   "S.O. 378(E) dated 26 May 1989; S.O. 295(E) dated 8 March 2006",
                   aliases=["Dichlorodiphenyltrichloroethane", "डीडीटी"]),
    "fenitrothion": _listed("Fenitrothion",
                            "Banned in agriculture in India except locust control in scheduled desert areas and "
                            "public health", "S.O. 706(E) dated 3 May 2007"),
})

# ─── Crop- or Use-Specific Restrictions (legal otherwise) ───────────────────
# Same DPPQ&S list, section III. These are NOT banned outright, so they are not in BANNED_CHEMICALS
# (AgriMind recommends some of them, e.g. mancozeb). Whenever one is named, the chat guardrail adds the
# official restriction, worded as in the list. Cypermethrin's only restriction (3% smoke generator: pest
# control operators only) does not concern field use and is left out.
RESTRICTED_USES = {
    "aluminium phosphide": {
        "chemical": "Aluminium Phosphide",
        "aliases": ["Aluminum Phosphide", "Celphos"],
        "restriction": ("Pest control operations with aluminium phosphide may be undertaken only by Government "
                        "bodies or pest control operators under the strict supervision of approved experts, "
                        "except Aluminium Phosphide 15% 12 g tablets and 6% tablets. Tube packs of 10 and 20 "
                        "tablets of 3 g each are banned completely."),
        "notification_ref": "G.S.R. 371(E) dated 20 May 1999; S.O. 677(E) dated 17 July 2001",
    },
    "captafol": {
        "chemical": "Captafol",
        "aliases": [],
        "restriction": ("Use as a foliar spray is banned; captafol may be used only as a seed dresser. Captafol "
                        "80% powder for dry seed treatment is banned for use in India and may be manufactured only for "
                        "export."),
        "notification_ref": f"{_SO_1989}; S.O. 679(E) dated 17 July 2001",
    },
    "dazomet": {
        "chemical": "Dazomet",
        "aliases": [],
        "restriction": "Dazomet is not permitted on tea.",
        "notification_ref": "S.O. 3006(E) dated 31 December 2008",
    },
    "dimethoate": {
        "chemical": "Dimethoate",
        "aliases": ["Rogor", "डायमिथोएट", "डाइमेथोएट", "रोगोर"],
        "restriction": "Dimethoate is banned for use on fruits and vegetables that are eaten raw.",
        "notification_ref": _SO_2023,
    },
    "malathion": {
        "chemical": "Malathion",
        "aliases": ["मैलाथियान", "मैलाथियॉन", "मॅलेथिऑन", "मेलाथियान"],
        "restriction": ("Malathion is banned for use on sorghum, pea, soybean, castor, sunflower, bhindi (okra), "
                        "brinjal, cauliflower, radish, turnip, tomato, apple, mango and grape."),
        "notification_ref": _SO_2023,
    },
    "mancozeb": {
        "chemical": "Mancozeb",
        "aliases": ["Dithane M-45", "Diethane M-45", "Indofil M-45", "मैंकोजेब", "मॅन्कोझेब", "मॅंकोझेब"],
        "restriction": "Mancozeb is banned for use on guava, jowar (sorghum) and tapioca.",
        "notification_ref": _SO_2023,
    },
    "methyl bromide": {
        "chemical": "Methyl Bromide",
        "aliases": [],
        "restriction": ("Methyl bromide may be used only by Government bodies or pest control operators under the "
                        "strict supervision of approved experts."),
        "notification_ref": "G.S.R. 371(E) dated 20 May 1999",
    },
    "oxyfluorfen": {
        "chemical": "Oxyfluorfen",
        "aliases": ["ऑक्सिफ्लोरफेन", "ऑक्सीफ्लोरफेन"],
        "restriction": "Oxyfluorfen is banned for use on potato and groundnut.",
        "notification_ref": _SO_2023,
    },
    "quinalphos": {
        "chemical": "Quinalphos",
        "aliases": ["Ekalux", "क्विनॉलफॉस", "क्विनालफॉस"],
        "restriction": "Quinalphos is banned for use on jute, cardamom and sorghum.",
        "notification_ref": _SO_2023,
    },
    "trifluralin": {
        "chemical": "Trifluralin",
        "aliases": ["ट्रायफ्लुरालिन"],
        "restriction": ("All uses except in wheat are banned. The label must warn that it is toxic to aquatic "
                        "organisms and must not be used near water bodies, aquaculture or fish ponds."),
        "notification_ref": _SO_2018,
    },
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
