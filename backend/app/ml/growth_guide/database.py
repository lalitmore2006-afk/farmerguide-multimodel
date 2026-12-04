"""
AgriMind AI — Curated Crop Growth Guide & Package of Practices (POP)
Contains verified, stage-wise agronomic timelines, irrigation management, fertilizer splits,
pest vigilance, and post-harvest storage protocols based on ICAR and state agricultural universities.
"""

from datetime import date, datetime, timedelta, timezone

CROP_GROWTH_GUIDES = {
    "tomato": {
        "crop_name": "Tomato",
        "scientific_name": "Solanum lycopersicum",
        "category": "Solanaceous Vegetable",
        "recommended_varieties": ["Pusa Ruby", "Arka Rakshak", "Arka Vikas", "Abhinav (Syngenta)", "US-440"],
        "seed_rate": "100 - 125 grams/acre (Hybrids) or 200 - 250 grams/acre (Open Pollinated)",
        "spacing": "60 cm (row to row) x 45 cm (plant to plant) or 90 x 45 cm on raised beds",
        "sowing_depth": "1.0 - 1.5 cm in nursery beds",
        "seed_treatment": "Treat seeds with Thiram or Captan @ 2.5 g/kg seed + Trichoderma harzianum @ 10 g/kg seed.",
        "stages": [
            {
                "stage_number": 1,
                "stage_name": "Land Preparation & Basal Nutrition",
                "days_range": (-15, 0),
                "duration_text": "15 to 2 days before transplanting",
                "key_activities": [
                    "Plough land twice deeply followed by rotavator to bring soil to fine tilth.",
                    "Apply 8 - 10 tons/acre well-decomposed Farm Yard Manure (FYM) mixed with 2 kg Trichoderma.",
                    "Prepare raised beds of 90 cm width, 15 cm height with 40 cm furrows.",
                    "Lay drip lateral lines and install black-on-silver 25-micron polythene mulch."
                ],
                "irrigation_guidelines": "Pre-soak raised beds thoroughly 24 hours before transplanting to ensure uniform moisture.",
                "fertilizer_plan": "Basal application: 25% of total N (approx 30 kg Urea) + 100% P (Single Super Phosphate 150 kg) + 50% K (MOP 40 kg) per acre.",
                "pest_vigilance": "Scout for cutworms and soil grubs. Drench bed with Metarhizium if termite history exists; for any chemical drench, ask your local KVK or agriculture officer for a product registered for tomato.",
                "common_mistakes_to_avoid": "Do not transplant in dry, un-irrigated beds. Avoid fresh un-decomposed cow dung which causes termite attack."
            },
            {
                "stage_number": 2,
                "stage_name": "Nursery & Transplanting Establishment",
                "days_range": (0, 15),
                "duration_text": "Transplanting to Day 15",
                "key_activities": [
                    "Transplant 25 - 30 day old healthy seedlings (4-5 true leaves) in evening hours.",
                    "Maintain 60x45 cm plant spacing; avoid burying crown deeper than nursery level.",
                    "Inspect and replace any wilted dead seedlings within 4 days (gap filling)."
                ],
                "irrigation_guidelines": "Provide light daily irrigation through drip for first 5 days to facilitate root establishment.",
                "fertilizer_plan": "Apply 19:19:19 (NPK water-soluble) @ 3 kg/acre via drip fertigation on Day 7 and Day 12.",
                "pest_vigilance": "Monitor for damping-off and thrips. Spray bio-fungicide Pseudomonas fluorescens @ 5 g/L if rain occurs.",
                "common_mistakes_to_avoid": "Transplanting during hot midday sun leads to high seedling mortality. Avoid excessive water stagnation."
            },
            {
                "stage_number": 3,
                "stage_name": "Vegetative Growth & Trellising",
                "days_range": (15, 40),
                "duration_text": "Day 15 to Day 40",
                "key_activities": [
                    "Provide bamboo staking or trellis wire supports to indeterminate tomato vines.",
                    "Prune ground-level side shoots (suckers) up to 20 cm height to improve air circulation.",
                    "Perform shallow weeding or ensure mulch integrity."
                ],
                "irrigation_guidelines": "Irrigate every 2-3 days through drip (4-6 litres per plant daily depending on evapotranspiration).",
                "fertilizer_plan": "Fertigate with 12:61:0 (Mono Ammonium Phosphate) @ 3 kg/acre + 13:0:45 (Potassium Nitrate) @ 3 kg/acre weekly.",
                "pest_vigilance": "Scout for Early Blight and Leaf Miner trails. Install yellow sticky traps (10/acre) for whiteflies.",
                "common_mistakes_to_avoid": "Delaying trellising causes plants to collapse on wet soil, drastically increasing soil-borne fungal rot."
            },
            {
                "stage_number": 4,
                "stage_name": "Flowering & Fruit Setting",
                "days_range": (40, 75),
                "duration_text": "Day 40 to Day 75",
                "key_activities": [
                    "Support heavy fruiting branches with twine.",
                    "Scout flower clusters for blossom-end drop or fruit borer entry.",
                    "Avoid chemical spraying during morning hours (8 AM - 11 AM) to allow bumblebee pollination."
                ],
                "irrigation_guidelines": "Maintain strictly uniform soil moisture. Moisture stress followed by heavy watering causes blossom-end rot and fruit cracking.",
                "fertilizer_plan": "Apply Calcium Nitrate @ 4 kg/acre + Boron (20%) @ 250 g/acre via drip to ensure firm fruit walls and prevent blossom-end rot.",
                "pest_vigilance": "Install Pheromone traps for Helicoverpa fruit borer. Spray Neem Azadirachtin 10,000 ppm @ 3 ml/L preventative.",
                "common_mistakes_to_avoid": "Do not over-apply nitrogen during flowering — excessive N causes vegetative flushing and flower abortion."
            },
            {
                "stage_number": 5,
                "stage_name": "Fruit Maturation & Harvesting",
                "days_range": (75, 120),
                "duration_text": "Day 75 to Day 120 (Harvest Window)",
                "key_activities": [
                    "Harvest at 'Breaker' stage (pink blush at blossom end) for distant market transport.",
                    "Harvest fully red ripe fruit for immediate local mandi sale or processing.",
                    "Pick fruit early in the morning with pedicels intact using clean plastic crates."
                ],
                "irrigation_guidelines": "Reduce irrigation frequency 2-3 days prior to major harvests to enhance fruit brix (sweetness) and shelf life.",
                "fertilizer_plan": "Apply Potassium Sulphate (0:0:50) @ 3 kg/acre via drip to enhance fruit shine, color, and transport firmness.",
                "pest_vigilance": "Observe Pre-Harvest Interval (PHI) on any pesticide strictly — wait at least 5-7 days after spraying before picking.",
                "common_mistakes_to_avoid": "Do not pile harvested tomatoes in gunny bags; use ventilated plastic crates stacked no more than 3 high."
            },
            {
                "stage_number": 6,
                "stage_name": "Post-Harvest Handling & Spoilage Prevention",
                "days_range": (120, 140),
                "duration_text": "Post-Harvest",
                "key_activities": [
                    "Sort and discard any bruised or punctured fruits immediately to prevent spread of sour rot.",
                    "Grade by size (A, B, C grade) for maximum price realization at mandi.",
                    "Store in ventilated shade at 12°C - 15°C with 85-90% relative humidity. Never store below 10°C (causes chilling injury)."
                ],
                "irrigation_guidelines": "Clean and flush drip irrigation laterals with 1% acid solution for next season.",
                "fertilizer_plan": "Plough in crop residues or compost them to return organic matter to the soil.",
                "pest_vigilance": "Deep summer ploughing to expose fruit borer pupae and nematodes to sun heat.",
                "common_mistakes_to_avoid": "Storing tomatoes under direct sun causes rapid dehydration, softening, and 30%+ market price penalty."
            }
        ]
    },
    "potato": {
        "crop_name": "Potato",
        "scientific_name": "Solanum tuberosum",
        "category": "Tuber Crop",
        "recommended_varieties": ["Kufri Jyoti", "Kufri Pukhraj", "Kufri Chipsona-1", "Kufri Mohan", "Kufri Badshah"],
        "seed_rate": "12 - 15 quintals/acre of certified medium-sized whole tubers (35 - 45 grams each)",
        "spacing": "60 cm (ridge to ridge) x 20 cm (tuber to tuber)",
        "sowing_depth": "7 - 10 cm deep into loose ridges",
        "seed_treatment": "Use certified disease-free seed tubers. Dip sprouted tubers in Trichoderma @ 10 g/L for 10 minutes.",
        "stages": [
            {
                "stage_number": 1,
                "stage_name": "Land Preparation & Planting",
                "days_range": (-10, 0),
                "duration_text": "10 days to Planting Day",
                "key_activities": [
                    "Deep ploughing followed by fine clod-free harrowing; potato requires loose friable soil for tuber expansion.",
                    "Apply 10 tons FYM/acre + 100 kg Neem cake to repel white grubs.",
                    "Plant sprouted seed tubers on ridges with sprouts facing upward."
                ],
                "irrigation_guidelines": "Provide pre-sowing irrigation so ridges have ample moisture but are not waterlogged.",
                "fertilizer_plan": "Basal application: 50% total N (50 kg Urea) + 100% P (Single Super Phosphate 150 kg) + 50% K (MOP 50 kg) per acre.",
                "pest_vigilance": "Inspect seed tubers for scab or dry rot. Discard un-sprouted blind tubers.",
                "common_mistakes_to_avoid": "Planting non-sprouted cold-store seed tubers directly without 7-10 days pre-conditioning in shade."
            },
            {
                "stage_number": 2,
                "stage_name": "Sprouting & Vegetative Growth",
                "days_range": (0, 30),
                "duration_text": "Planting to Day 30",
                "key_activities": [
                    "Inspect sprout emergence (usually 10-14 days after planting).",
                    "Weed early before canopy closure.",
                    "First earthing-up when plants reach 15-20 cm height."
                ],
                "irrigation_guidelines": "Light frequent irrigations every 6-8 days; avoid water touching the ridge crest.",
                "fertilizer_plan": "Top dress remaining 25% Nitrogen (30 kg Urea/acre) just before the first earthing-up.",
                "pest_vigilance": "Scout for Cutworms and early Aphid colonies. Install yellow sticky traps.",
                "common_mistakes_to_avoid": "Delaying earthing-up leaves stolons exposed, preventing early tuber initiation."
            },
            {
                "stage_number": 3,
                "stage_name": "Tuber Initiation & Second Earthing-up",
                "days_range": (30, 60),
                "duration_text": "Day 30 to Day 60",
                "key_activities": [
                    "Second earthing-up at Day 45 to ensure 10-15 cm soil covering over developing tubers.",
                    "Maintain broad flat ridges to accommodate tuber swelling.",
                    "Inspect field weekly for late blight warnings."
                ],
                "irrigation_guidelines": "Critical moisture stage! Soil moisture deficit during tuber initiation drastically reduces tuber count per plant.",
                "fertilizer_plan": "Foliar spray with 0:52:34 (MKP) @ 5 g/L + Micronutrients at Day 45 to stimulate tuber enlargement.",
                "pest_vigilance": "CRITICAL LATE BLIGHT VIGILANCE: Apply prophylactic Mancozeb 75% WP @ 2 g/L before fog or cold damp weather.",
                "common_mistakes_to_avoid": "Exposed tubers turn green due to solanine alkaloid synthesis, making them toxic and unsellable."
            },
            {
                "stage_number": 4,
                "stage_name": "Tuber Bulking & Sizing",
                "days_range": (60, 85),
                "duration_text": "Day 60 to Day 85",
                "key_activities": [
                    "Maintain dense soil cover over ridges.",
                    "Scout for aphid population (vectors for viral degeneration)."
                ],
                "irrigation_guidelines": "Irrigate at 8-10 day intervals; maintain 65-70% available soil moisture.",
                "fertilizer_plan": "Apply Potassium Sulphate (0:0:50) @ 4 kg/acre via fertigation or 1% foliar spray to maximize tuber dry matter.",
                "pest_vigilance": "Spray systemic Metalaxyl + Mancozeb if Late Blight lesions are detected in surrounding district.",
                "common_mistakes_to_avoid": "Over-watering during late bulking creates lenticel enlargement and hollow heart defect."
            },
            {
                "stage_number": 5,
                "stage_name": "Dehaulming, Curing & Harvest",
                "days_range": (85, 110),
                "duration_text": "Day 85 to Day 110",
                "key_activities": [
                    "DEHAULMING: Cut green foliage (haulms) 10-15 days before harvest when crop matures.",
                    "Allow tubers to remain underground for 12 days to harden their skins (prevents peeling during harvest).",
                    "Harvest on dry sunny days using potato digger or country plough."
                ],
                "irrigation_guidelines": "Completely stop irrigation 10-12 days before dehaulming.",
                "fertilizer_plan": "None required.",
                "pest_vigilance": "Guard against Potato Tuber Moth (PTM) by covering tubers immediately upon digging.",
                "common_mistakes_to_avoid": "Harvesting immediately without skin curing causes massive skinning, bruising, and rapid rot in transit."
            },
            {
                "stage_number": 6,
                "stage_name": "Curing & Cold Storage Protocol",
                "days_range": (110, 130),
                "duration_text": "Post-Harvest Curing",
                "key_activities": [
                    "Cure tubers in heaps in dark, well-ventilated sheds at 15°C - 18°C for 10 days to heal digging cuts.",
                    "Grade into seed size (35-50g), table size (>50g), and small tubers.",
                    "Move table potatoes to cold storage at 4°C - 7°C with 90% RH."
                ],
                "irrigation_guidelines": "None.",
                "fertilizer_plan": "None.",
                "pest_vigilance": "Dust heaps with CIPC (Chlorpropham) sprout suppressant if storing for table consumption over 3 months.",
                "common_mistakes_to_avoid": "Never expose harvested potatoes to sunlight in field — sunlight turns tubers green within hours."
            }
        ]
    },
    "rice": {
        "crop_name": "Rice (Paddy)",
        "scientific_name": "Oryza sativa",
        "category": "Cereal Grain",
        "recommended_varieties": ["Pusa Basmati 1121", "Pusa 1509", "IR-64", "Swarna", "MTU-1010", "BPT-5204 (Samba Mahsuri)"],
        "seed_rate": "5 - 7 kg/acre (System of Rice Intensification - SRI) or 15 - 20 kg/acre (Standard Transplanted)",
        "spacing": "20 cm (row to row) x 15 cm (hill to hill) or 25 x 25 cm for SRI",
        "sowing_depth": "2 - 3 cm in puddled soil",
        "seed_treatment": "Salt water test (discard floating seeds) -> Treat with Carbendazim 2g/kg seed + Pseudomonas 10g/kg seed.",
        "stages": [
            {
                "stage_number": 1,
                "stage_name": "Nursery Raising & Puddling",
                "days_range": (-25, 0),
                "duration_text": "25 days before transplanting",
                "key_activities": [
                    "Prepare wet nursery bed of 1/10th acre per acre of main field.",
                    "Main field: Plough, flood, and puddle twice with disc harrow/puddler to destroy weeds and create impervious layer.",
                    "Level main field uniformly to prevent uneven standing water."
                ],
                "irrigation_guidelines": "Keep nursery bed saturated; puddle main field with 5 cm standing water.",
                "fertilizer_plan": "Basal in main field: 30% total Nitrogen + 100% Phosphorus (SSP 150 kg) + 50% Potash (MOP 40 kg) + Zinc Sulphate 10 kg/acre.",
                "pest_vigilance": "If gall midge or stem borer is endemic, collect and destroy stem borer egg masses in the nursery and ask your local KVK or agriculture officer for a nursery treatment registered for rice.",
                "common_mistakes_to_avoid": "Omitting Zinc Sulphate causes severe 'Khaira disease' (zinc deficiency bronzing) at Day 20."
            },
            {
                "stage_number": 2,
                "stage_name": "Transplanting & Tillering",
                "days_range": (0, 30),
                "duration_text": "Transplanting to Day 30",
                "key_activities": [
                    "Transplant 20-25 day old seedlings (2-3 seedlings per hill) at 2-3 cm depth.",
                    "Maintain 20x15 cm spacing; fill gaps within 7 days.",
                    "Cono-weeder or herbicide spray (Pretilachlor @ 600 ml/acre within 3 days of transplanting)."
                ],
                "irrigation_guidelines": "Maintain thin water depth of 2-3 cm for first 7 days, then 5 cm during active tillering.",
                "fertilizer_plan": "First top dressing at active tillering (Day 21): Apply 35% Nitrogen (Urea 35 kg/acre).",
                "pest_vigilance": "Scout for Yellow Stem Borer (dead hearts) and Leaf Folder. Spray Chlorantraniliprole 18.5% SC @ 0.3 ml/L if threshold reached.",
                "common_mistakes_to_avoid": "Deep transplanting (>4 cm) delays tiller production by 10-15 days."
            },
            {
                "stage_number": 3,
                "stage_name": "Panicle Initiation & Booting",
                "days_range": (30, 65),
                "duration_text": "Day 30 to Day 65",
                "key_activities": [
                    "Scout for panicle emergence inside flag leaf sheath.",
                    "Maintain clean bunds to prevent rat burrows."
                ],
                "irrigation_guidelines": "CRITICAL MOISTURE STAGE: Never let field dry during panicle initiation and booting; keep 5 cm standing water.",
                "fertilizer_plan": "Second top dressing at panicle initiation (Day 50-55): Remaining 35% Nitrogen (35 kg Urea) + remaining 50% Potash (20 kg MOP).",
                "pest_vigilance": "Scout for Sheath Blight and Brown Planthopper (BPH) at plant base. Apply Hexaconazole @ 2 ml/L if sheath lesions appear.",
                "common_mistakes_to_avoid": "Applying urea after panicle emergence increases grain discoloration and false smut."
            },
            {
                "stage_number": 4,
                "stage_name": "Flowering, Milking & Grain Filling",
                "days_range": (65, 95),
                "duration_text": "Day 65 to Day 95",
                "key_activities": [
                    "Observe uniform flowering.",
                    "Monitor grains transitioning from milk stage to soft dough."
                ],
                "irrigation_guidelines": "Maintain saturated soil (1-2 cm water); avoid complete drying during grain fill.",
                "fertilizer_plan": "Foliar spray of 0:0:50 (Potassium Sulphate) @ 1% at 50% flowering to maximize grain weight.",
                "pest_vigilance": "Scout for Gundhi Bug (sucks milk from grains causing empty chaffy grains). Spray Malathion 5% dust on bunds if needed.",
                "common_mistakes_to_avoid": "Draining water too early during milking stage produces shriveled, broken grains during milling."
            },
            {
                "stage_number": 5,
                "stage_name": "Harvesting & Threshing",
                "days_range": (95, 125),
                "duration_text": "Day 95 to Day 125",
                "key_activities": [
                    "Harvest when 80-85% grains in the panicle turn golden straw yellow and grain moisture drops to 20-22%.",
                    "Thresh using mechanical thresher or combine harvester.",
                    "Sun-dry grains on clean tarpaulin to reach 12-14% storage moisture."
                ],
                "irrigation_guidelines": "Drain all standing water from field 10 days before harvest to allow soil drying for machinery.",
                "fertilizer_plan": "None.",
                "pest_vigilance": "Store in hermetic bags (PICS bags) to prevent Rice Weevil (Sitophilus oryzae) infestation.",
                "common_mistakes_to_avoid": "Delaying harvest causes grain shattering losses in field and high cracking during milling."
            }
        ]
    }
}


# India has a single time zone (UTC+05:30, no daylight saving). Farm calendars use the farmer's
# local date, not the server's, so a server in another zone doesn't shift the current stage.
INDIA_TZ = timezone(timedelta(hours=5, minutes=30), "IST")


def today_in_india() -> date:
    """Today's calendar date in India."""
    return datetime.now(INDIA_TZ).date()


def get_growth_schedule(crop_key: str, sowing_date_str: str) -> dict:
    """
    Calculate stage-wise calendar dates and current active stage for a farm crop
    given its sowing/transplanting date.
    """
    crop_clean = crop_key.lower().strip()
    guide = CROP_GROWTH_GUIDES.get(crop_clean, CROP_GROWTH_GUIDES["tomato"])

    try:
        sowing_dt = datetime.fromisoformat(sowing_date_str.replace("Z", "+00:00")).date()
    except (ValueError, TypeError, AttributeError):
        sowing_dt = today_in_india()

    today = today_in_india()
    days_elapsed = (today - sowing_dt).days

    scheduled_stages = []
    current_stage = None

    for stage in guide["stages"]:
        start_offset, end_offset = stage["days_range"]
        # Handle negative offset (land prep before sowing)
        start_date = sowing_dt + timedelta(days=start_offset)
        end_date = sowing_dt + timedelta(days=end_offset)

        is_current = (days_elapsed >= start_offset and days_elapsed <= end_offset)
        is_completed = (days_elapsed > end_offset)

        stage_status = "active" if is_current else "completed" if is_completed else "upcoming"

        scheduled_stage = {
            **stage,
            "target_start_date": start_date.isoformat(),
            "target_end_date": end_date.isoformat(),
            "status": stage_status,
            "is_current": is_current
        }
        scheduled_stages.append(scheduled_stage)

        if is_current:
            current_stage = scheduled_stage

    # If past all stages, set current to final stage
    if current_stage is None:
        current_stage = scheduled_stages[-1] if days_elapsed > 0 else scheduled_stages[0]

    return {
        "crop_name": guide["crop_name"],
        "scientific_name": guide.get("scientific_name", ""),
        "category": guide["category"],
        "recommended_varieties": guide.get("recommended_varieties", []),
        "seed_rate": guide["seed_rate"],
        "spacing": guide["spacing"],
        "sowing_depth": guide["sowing_depth"],
        "seed_treatment": guide["seed_treatment"],
        "sowing_date": sowing_dt.isoformat(),
        "days_elapsed": days_elapsed,
        "current_stage": current_stage,
        "stages": scheduled_stages
    }
