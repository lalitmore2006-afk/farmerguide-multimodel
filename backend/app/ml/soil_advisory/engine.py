"""
Soil Health Card Evaluation and Precision Fertilizer Advisory Engine
Calibrated against Indian Council of Agricultural Research (ICAR) benchmarks
and State Agricultural University (SAU) Package of Practices.
"""

import math
from typing import Dict, Any, List, Optional
from app.ml.soil_advisory.database import SOIL_BENCHMARKS, CROP_RDF, FERTILIZERS

HA_TO_ACRE = 2.47105
ACRE_TO_HA = 0.404686


def evaluate_soil_health(
    n_kg_ha: float,
    p_kg_ha: float,
    k_kg_ha: float,
    ph: float,
    oc_pct: float,
    ec_ds_m: float = 0.5,
    micronutrients: Optional[Dict[str, float]] = None
) -> Dict[str, Any]:
    """
    Evaluates raw soil laboratory test parameters against ICAR classification standards
    and calculates an overall Soil Health Index (0-100).
    """
    results = {}
    score_components = []

    # 1. Available Nitrogen (N)
    if n_kg_ha < SOIL_BENCHMARKS["nitrogen"]["low_max"]:
        n_status = "Low"
        n_color = "#f59e0b"
        n_score = min(70, (n_kg_ha / SOIL_BENCHMARKS["nitrogen"]["low_max"]) * 70)
        n_rec = "Deficient in nitrogen. Requires additional basal nitrogen and organic matter incorporation."
    elif n_kg_ha <= SOIL_BENCHMARKS["nitrogen"]["medium_max"]:
        n_status = "Medium"
        n_color = "#10b981"
        n_score = 70 + ((n_kg_ha - 280) / 280) * 30
        n_rec = "Optimum nitrogen availability. Maintain standard recommended doses."
    else:
        n_status = "High"
        n_color = "#3b82f6"
        n_score = 85
        n_rec = "High nitrogen reserve. Reduce synthetic nitrogen application by 25% to prevent lodging and pests."

    results["nitrogen"] = {
        "value": round(n_kg_ha, 1),
        "unit": "kg/ha",
        "status": n_status,
        "color": n_color,
        "recommendation": n_rec
    }
    score_components.append(n_score * 0.20)

    # 2. Available Phosphorus (P)
    if p_kg_ha < SOIL_BENCHMARKS["phosphorus"]["low_max"]:
        p_status = "Low"
        p_color = "#ef4444"
        p_score = min(60, (p_kg_ha / 10.0) * 60)
        p_rec = "Deficient phosphorus. Inoculate with Phosphate Solubilizing Bacteria (PSB) and apply basal DAP/SSP."
    elif p_kg_ha <= SOIL_BENCHMARKS["phosphorus"]["medium_max"]:
        p_status = "Medium"
        p_color = "#10b981"
        p_score = 70 + ((p_kg_ha - 10) / 15) * 30
        p_rec = "Adequate phosphorus level for steady root growth and tillering."
    else:
        p_status = "High"
        p_color = "#3b82f6"
        p_score = 90
        p_rec = "High phosphorus reserve. Can decrease phosphatic fertilizer application."

    results["phosphorus"] = {
        "value": round(p_kg_ha, 1),
        "unit": "kg/ha",
        "status": p_status,
        "color": p_color,
        "recommendation": p_rec
    }
    score_components.append(p_score * 0.20)

    # 3. Available Potassium (K)
    if k_kg_ha < SOIL_BENCHMARKS["potassium"]["low_max"]:
        k_status = "Low"
        k_color = "#f59e0b"
        k_score = min(65, (k_kg_ha / 108.0) * 65)
        k_rec = "Low potassium. Crucial to apply MOP to protect against moisture stress and fungal pathogens."
    elif k_kg_ha <= SOIL_BENCHMARKS["potassium"]["medium_max"]:
        k_status = "Medium"
        k_color = "#10b981"
        k_score = 70 + ((k_kg_ha - 108) / 172) * 30
        k_rec = "Sufficient potassium for enzyme activation and quality grain/fruit development."
    else:
        k_status = "High"
        k_color = "#3b82f6"
        k_score = 90
        k_rec = "Rich potassium status. Standard or reduced maintenance dose recommended."

    results["potassium"] = {
        "value": round(k_kg_ha, 1),
        "unit": "kg/ha",
        "status": k_status,
        "color": k_color,
        "recommendation": k_rec
    }
    score_components.append(k_score * 0.15)

    # 4. Organic Carbon (OC)
    if oc_pct < SOIL_BENCHMARKS["organic_carbon"]["low_max"]:
        oc_status = "Low"
        oc_color = "#ef4444"
        oc_score = min(50, (oc_pct / 0.50) * 50)
        oc_rec = "Critically low organic matter. Apply 4-5 tonnes/acre well-decomposed FYM or vermicompost."
    elif oc_pct <= SOIL_BENCHMARKS["organic_carbon"]["medium_max"]:
        oc_status = "Medium"
        oc_color = "#10b981"
        oc_score = 70 + ((oc_pct - 0.50) / 0.25) * 30
        oc_rec = "Moderate organic carbon. Integrate crop residue retention and green manuring (Dhaincha/Sunhemp)."
    else:
        oc_status = "High"
        oc_color = "#059669"
        oc_score = 95
        oc_rec = "Excellent biological activity and moisture retention capacity."

    results["organic_carbon"] = {
        "value": round(oc_pct, 2),
        "unit": "%",
        "status": oc_status,
        "color": oc_color,
        "recommendation": oc_rec
    }
    score_components.append(oc_score * 0.20)

    # 5. Soil Reaction (pH)
    if ph < 5.5:
        ph_status = "Strongly Acidic"
        ph_color = "#dc2626"
        ph_score = 45
        ph_rec = "Strong acidity locks up phosphorus and micronutrients. Agricultural lime application required."
    elif ph < 6.5:
        ph_status = "Moderately Acidic"
        ph_color = "#f59e0b"
        ph_score = 75
        ph_rec = "Mild acidity. Suitable for tea/potatoes, but light liming benefits cereal and legume yields."
    elif ph <= 7.5:
        ph_status = "Neutral / Ideal"
        ph_color = "#10b981"
        ph_score = 100
        ph_rec = "Optimal pH range (6.5 - 7.5) with maximum nutrient bioavailability for most crops."
    elif ph <= 8.5:
        ph_status = "Moderately Alkaline"
        ph_color = "#f59e0b"
        ph_score = 75
        ph_rec = "Slightly alkaline. Zinc and iron may become unavailable; foliar micronutrient sprays recommended."
    else:
        ph_status = "Strongly Alkaline / Sodic"
        ph_color = "#dc2626"
        ph_score = 40
        ph_rec = "Alkaline / sodic soil. Apply Agricultural Gypsum and incorporate green manure to reclaim."

    results["ph"] = {
        "value": round(ph, 1),
        "status": ph_status,
        "color": ph_color,
        "recommendation": ph_rec
    }
    score_components.append(ph_score * 0.15)

    # 6. Electrical Conductivity (EC)
    if ec_ds_m < 1.0:
        ec_status = "Normal / Non-saline"
        ec_color = "#10b981"
        ec_score = 100
        ec_rec = "Safe soluble salt concentration. No salinity hazard for seedlings."
    elif ec_ds_m <= 2.0:
        ec_status = "Critical / Moderate Salinity"
        ec_color = "#f59e0b"
        ec_score = 65
        ec_rec = "Moderate salinity. May retard seedling emergence in sensitive legumes and vegetables."
    else:
        ec_status = "Saline / High Hazard"
        ec_color = "#dc2626"
        ec_score = 35
        ec_rec = "High salt stress. Leaching with good quality irrigation water and drainage installation required."

    results["electrical_conductivity"] = {
        "value": round(ec_ds_m, 2),
        "unit": "dS/m",
        "status": ec_status,
        "color": ec_color,
        "recommendation": ec_rec
    }
    score_components.append(ec_score * 0.10)

    # 7. Micronutrients (if provided)
    micro_results = {}
    if micronutrients:
        for micro_key, micro_val in micronutrients.items():
            if micro_key in SOIL_BENCHMARKS["micronutrients"]:
                crit = SOIL_BENCHMARKS["micronutrients"][micro_key]["critical_level"]
                lbl = SOIL_BENCHMARKS["micronutrients"][micro_key]["label"]
                unit = SOIL_BENCHMARKS["micronutrients"][micro_key]["unit"]
                is_def = micro_val < crit
                micro_results[micro_key] = {
                    "label": lbl,
                    "value": round(micro_val, 2),
                    "unit": unit,
                    "critical_level": crit,
                    "status": "Deficient" if is_def else "Sufficient",
                    "color": "#ef4444" if is_def else "#10b981"
                }

    overall_score = round(sum(score_components), 1)
    if overall_score >= 85:
        health_category = "Excellent"
        summary_text = "Soil fertility status is optimal with strong biological activity and balanced nutrient reserves."
    elif overall_score >= 70:
        health_category = "Good / Normal"
        summary_text = "Soil is productive but will benefit from targeted maintenance fertilization and organic carbon boost."
    elif overall_score >= 50:
        health_category = "Moderate / Sub-optimal"
        summary_text = "Multiple nutrient limitations detected. Needs targeted corrective doses and soil conditioning."
    else:
        health_category = "Degraded / High Deficit"
        summary_text = "Severe soil health deterioration. Immediate soil reclamation (lime/gypsum) and organic restoration needed."

    return {
        "health_score": overall_score,
        "health_category": health_category,
        "summary": summary_text,
        "macronutrients": {
            "nitrogen": results["nitrogen"],
            "phosphorus": results["phosphorus"],
            "potassium": results["potassium"],
            "organic_carbon": results["organic_carbon"]
        },
        "soil_properties": {
            "ph": results["ph"],
            "electrical_conductivity": results["electrical_conductivity"]
        },
        "micronutrients": micro_results
    }


def calculate_fertilizer_advisory(
    crop_key: str,
    farm_area_acres: float,
    soil_evaluation: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Computes scientific, field-tailored fertilizer dosages, split application schedule,
    commercial bag counts (Urea, DAP, SSP, MOP), and organic bio-fertilizer protocols.
    """
    crop_key_clean = crop_key.lower().strip()
    crop_data = CROP_RDF.get(crop_key_clean, CROP_RDF["wheat"])

    # Standard Recommended Dose of Fertilizer (kg/ha)
    rdf = crop_data["standard_rdf"]
    base_n = rdf["N"]
    base_p = rdf["P"]
    base_k = rdf["K"]

    # Soil test factor adjustment:
    # Low -> +25% RDF (Replenishment)
    # Medium -> 100% RDF (Maintenance)
    # High -> -25% RDF (Conservation)
    n_stat = soil_evaluation["macronutrients"]["nitrogen"]["status"]
    p_stat = soil_evaluation["macronutrients"]["phosphorus"]["status"]
    k_stat = soil_evaluation["macronutrients"]["potassium"]["status"]

    n_factor = 1.25 if n_stat == "Low" else (0.75 if n_stat == "High" else 1.0)
    p_factor = 1.25 if p_stat == "Low" else (0.75 if p_stat == "High" else 1.0)
    k_factor = 1.25 if k_stat == "Low" else (0.75 if k_stat == "High" else 1.0)

    # Adjusted RDF per hectare (kg/ha)
    adj_n_ha = base_n * n_factor
    adj_p_ha = base_p * p_factor
    adj_k_ha = base_k * k_factor

    # Convert to total nutrient requirement for the farmer's acreage
    farm_area_ha = farm_area_acres * ACRE_TO_HA
    total_n_kg = round(adj_n_ha * farm_area_ha, 1)
    total_p_kg = round(adj_p_ha * farm_area_ha, 1)
    total_k_kg = round(adj_k_ha * farm_area_ha, 1)

    # Plan A: Traditional Combination (Urea + DAP + MOP)
    # 1 bag DAP (50kg) contains 18% N (9kg) and 46% P2O5 (23kg)
    dap_needed_kg = total_p_kg / 0.46
    dap_bags = math.ceil(dap_needed_kg / 50.0)
    dap_provided_n = (dap_bags * 50.0) * 0.18

    # Remaining N supplied by Urea (45kg bag contains 46% N = 20.7kg N)
    rem_n_kg = max(0.0, total_n_kg - dap_provided_n)
    urea_needed_kg = rem_n_kg / 0.46
    urea_bags = math.ceil(urea_needed_kg / 45.0)

    # K supplied by MOP (50kg bag contains 60% K2O = 30kg K2O)
    mop_needed_kg = total_k_kg / 0.60
    mop_bags = math.ceil(mop_needed_kg / 50.0)

    # Approx cost for Plan A
    cost_plan_a = (
        urea_bags * FERTILIZERS["urea"]["approx_bag_price_inr"] +
        dap_bags * FERTILIZERS["dap"]["approx_bag_price_inr"] +
        mop_bags * FERTILIZERS["mop"]["approx_bag_price_inr"]
    )

    # Plan B: Alternative Sulphur-Rich Combination (Urea + SSP + MOP)
    # 1 bag SSP (50kg) contains 16% P2O5 (8kg) + 11% S + 19% Ca
    ssp_needed_kg = total_p_kg / 0.16
    ssp_bags = math.ceil(ssp_needed_kg / 50.0)
    urea_bags_b = math.ceil(total_n_kg / (45.0 * 0.46))
    mop_bags_b = mop_bags

    cost_plan_b = (
        urea_bags_b * FERTILIZERS["urea"]["approx_bag_price_inr"] +
        ssp_bags * FERTILIZERS["ssp"]["approx_bag_price_inr"] +
        mop_bags_b * FERTILIZERS["mop"]["approx_bag_price_inr"]
    )

    # Split Application Schedule
    split_info = crop_data.get("split_ratio", {"basal": 0.5, "top_dress_1": 0.25, "top_dress_2": 0.25})
    splits = []
    if "basal" in split_info:
        splits.append({
            "stage": "Basal Dose (At Sowing / Transplanting)",
            "timing": "Day 0 (during final field preparation)",
            "fertilizers": [
                f"{dap_bags} bags DAP (100% of Phosphorus requirement)",
                f"{math.ceil(mop_bags * 0.5)} bags MOP (50% of Potassium requirement)",
                f"{max(1, math.ceil(urea_bags * split_info.get('basal', 0.5)))} bags Urea (Starter Nitrogen)"
            ],
            "notes": "Incorporate 5-8 cm below seed level to avoid direct seedling contact."
        })

    keys = [k for k in split_info.keys() if k != "basal"]
    for idx, key in enumerate(keys):
        stage_name = key.replace("_", " ").title()
        ratio = split_info[key]
        if ratio > 0:
            assigned_urea = math.ceil(urea_bags * ratio)
            assigned_mop = math.floor(mop_bags * 0.5) if idx == 0 and mop_bags > 1 else 0
            items = [f"{assigned_urea} bags Urea (Top dressing)"]
            if assigned_mop > 0:
                items.append(f"{assigned_mop} bags MOP (Remaining Potassium)")
            splits.append({
                "stage": f"Top Dressing {idx + 1} ({stage_name})",
                "timing": f"Stage-specific ({stage_name})",
                "fertilizers": items,
                "notes": "Broadcast evenly under moist soil condition. Avoid application when leaves are wet to prevent scorch."
            })

    # Organic & Bio-Fertilizer Alternatives
    fym_tonnes = round(crop_data["fym_tonnes_per_acre"] * farm_area_acres, 1)
    bio_fert_list = crop_data["recommended_biofertilizers"]
    chemical_savings_pct = 25
    savings_inr = round(cost_plan_a * 0.22)

    # Soil Amendments (pH & Salinity Correction)
    amendments = []
    ph_val = soil_evaluation["soil_properties"]["ph"]["value"]
    if ph_val < 6.0:
        lime_kg = round(farm_area_acres * 400)
        lime_bags = math.ceil(lime_kg / 50.0)
        amendments.append({
            "type": "Acidic Neutralizer",
            "material": "Agricultural Dolomitic Lime (CaCO3)",
            "dosage": f"{lime_kg} kg ({lime_bags} bags of 50kg)",
            "reason": f"Current pH {ph_val} reduces phosphorus and molybdenum availability.",
            "application": "Broadcast 3-4 weeks before sowing and plow into top 15 cm soil."
        })
    elif ph_val > 8.5:
        gypsum_kg = round(farm_area_acres * 600)
        gypsum_bags = math.ceil(gypsum_kg / 50.0)
        amendments.append({
            "type": "Alkaline / Sodic Soil Reclamation",
            "material": "Agricultural Grade Gypsum (CaSO4·2H2O)",
            "dosage": f"{gypsum_kg} kg ({gypsum_bags} bags of 50kg)",
            "reason": f"Current pH {ph_val} indicates high exchangeable sodium and micronutrient lockup.",
            "application": "Apply uniformly followed by heavy irrigation and drainage to leach displaced sodium salts."
        })

    # Micronutrient (Zinc) check
    micro = soil_evaluation.get("micronutrients", {})
    if "zinc" in micro and micro["zinc"]["status"] == "Deficient":
        zn_kg = round(crop_data["zinc_requirement_kg_per_acre"] * farm_area_acres, 1)
        amendments.append({
            "type": "Micronutrient Correction",
            "material": "Zinc Sulphate Heptahydrate (21% Zn)",
            "dosage": f"{zn_kg} kg for {farm_area_acres} acres",
            "reason": "Zinc deficiency causes Khaira disease in rice, little leaf, and stunting.",
            "application": "Broadcast during basal land prep. Do NOT mix directly with DAP/SSP in the same hopper."
        })

    return {
        "crop_name": crop_data["crop_name"],
        "farm_area_acres": farm_area_acres,
        "nutrient_requirements_total_kg": {
            "N": total_n_kg,
            "P2O5": total_p_kg,
            "K2O": total_k_kg
        },
        "fertilizer_plans": {
            "plan_a_standard": {
                "name": "Standard Recommended (Urea + DAP + MOP)",
                "description": "Most widely available combination across Indian PACS and retail cooperatives.",
                "total_cost_inr": round(cost_plan_a),
                "bags": [
                    {"fertilizer": "Neem Coated Urea (45 kg)", "bags": urea_bags, "unit_price": 266.5, "total_cost": round(urea_bags * 266.5)},
                    {"fertilizer": "Di-Ammonium Phosphate DAP (50 kg)", "bags": dap_bags, "unit_price": 1350.0, "total_cost": round(dap_bags * 1350.0)},
                    {"fertilizer": "Muriate of Potash MOP (50 kg)", "bags": mop_bags, "unit_price": 1650.0, "total_cost": round(mop_bags * 1650.0)}
                ]
            },
            "plan_b_sulphur_rich": {
                "name": "Sulphur-Enriched Alternative (Urea + SSP + MOP)",
                "description": "Recommended for oilseeds, pulses, and sulphur-deficient soils for higher oil content.",
                "total_cost_inr": round(cost_plan_b),
                "bags": [
                    {"fertilizer": "Neem Coated Urea (45 kg)", "bags": urea_bags_b, "unit_price": 266.5, "total_cost": round(urea_bags_b * 266.5)},
                    {"fertilizer": "Single Super Phosphate SSP (50 kg)", "bags": ssp_bags, "unit_price": 500.0, "total_cost": round(ssp_bags * 500.0)},
                    {"fertilizer": "Muriate of Potash MOP (50 kg)", "bags": mop_bags_b, "unit_price": 1650.0, "total_cost": round(mop_bags_b * 1650.0)}
                ]
            }
        },
        "split_schedule": splits,
        "bio_fertilizer_advisory": {
            "fym_tonnes_required": fym_tonnes,
            "recommended_strains": bio_fert_list,
            "potential_savings_pct": chemical_savings_pct,
            "estimated_savings_inr": savings_inr,
            "application_instructions": (
                "Treat seeds with Rhizobium/Azotobacter bio-culture (200g per 10kg seed) or apply "
                "2 kg/acre mixed with 50 kg well-decomposed FYM at sowing to fix 20-30 kg atmospheric N/ha."
            )
        },
        "soil_amendments": amendments
    }
