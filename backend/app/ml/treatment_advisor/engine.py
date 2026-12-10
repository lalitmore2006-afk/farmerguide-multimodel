"""
AgriMind AI — Hybrid Pesticide & Treatment Recommendation Engine
Matches crop pathogens with CIBRC-registered remedies, calculates sprayer tank dosages,
evaluates growth-stage restrictions, and enforces banned chemical guardrails.
"""

import re
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from app.ml.treatment_advisor.database import (
    APPROVED_PESTICIDES, ORGANIC_REMEDIES, BANNED_CHEMICALS
)
from app.ml.treatment_advisor.banned_matcher import find_banned_chemicals


def crop_on_label(crop: str, target_crops: list) -> bool:
    """True if `crop` is one of the product's listed crops: the whole name or a bracketed alias must be equal
    ('Corn (Maize)' accepts 'corn' and 'maize'; a plural 's'/'es' is allowed). 'pea' is not 'Peach',
    'sweet potato' is not 'Potato' and 'pepper' is not 'Bell Pepper'."""
    raw = " ".join(str(crop or "").lower().replace("_", " ").split())
    if not raw:
        return False
    forms = {raw, re.sub(r"es$", "", raw), re.sub(r"s$", "", raw)} - {""}
    for target in target_crops or []:
        t = str(target).lower()
        names = {t} | {part.strip() for part in re.split(r"[()/,]", t) if part.strip()}
        if forms & names:
            return True
    return False


def _singular(word: str) -> str:
    if len(word) > 3 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def _tokens(text: str) -> tuple:
    return tuple(_singular(w) for w in re.findall(r"[a-z0-9]+", str(text or "").lower()))


def _contains(hay: tuple, needle: tuple) -> bool:
    n = len(needle)
    return n > 0 and any(hay[i:i + n] == needle for i in range(len(hay) - n + 1))


def disease_match_strength(query: str, target: str) -> int:
    """2 if the target's whole name (or its name without a bracketed note) appears as whole words in the
    query, singular/plural alike: 'early blight of tomato' -> 'Early Blight'. 1 if a query of two or more
    words is part of a longer name: 'early blight' -> 'Early Blight Prophylaxis'. Otherwise 0, so a vague
    'blight' or a fragment like 'ab' never picks a product."""
    q = _tokens(query)
    names = {_tokens(target), _tokens(re.sub(r"\(.*?\)", " ", str(target)))} - {()}
    if any(_contains(q, n) for n in names):
        return 2
    if len(q) >= 2 and any(_contains(n, q) for n in names):
        return 1
    return 0


class TreatmentAdvisor:
    """Hybrid rule-based agronomic treatment engine with safety guardrails."""

    def __init__(self):
        self.pesticides = APPROVED_PESTICIDES
        self.organic = ORGANIC_REMEDIES
        self.banned = BANNED_CHEMICALS

    def check_chemical_safety(self, chemical_name: str) -> dict:
        """Evaluate whether a chemical is banned or restricted under national regulations.
        Uses the shared banned-name matcher (spelling variants, trade names, Hindi/Marathi names),
        then the original partial-name check. AgriMind's banned list is not exhaustive."""
        chem_clean = chemical_name.lower().strip()

        matches = find_banned_chemicals(chemical_name, assume_pesticide_context=True)
        # Fallback for a partly typed name ("monocroto"): a prefix of a single-word key, at least 5 letters, so a
        # generic word ("copper", "calcium") never matches a multi-word entry ("copper acetoarsenite"). A key inside
        # a longer word is not a match ("meptyldinocap" is a registered fungicide, not dinocap); the matcher above
        # already finds whole names.
        banned_key = matches[0]["key"] if matches else next(
            (key for key in self.banned
             if " " not in key and len(chem_clean) >= 5 and key.startswith(chem_clean)),
            None,
        )
        if banned_key is not None:
            info = self.banned[banned_key]
            return {
                "is_banned": True,
                "chemical": info["chemical"],
                "status": info["status"],
                "reason": info["reason"],
                "hazard_category": info["hazard_category"],
                "warning_message": (
                    f"🚨 BANNED SUBSTANCE ALERT: {info['chemical']} is {info['status']}. "
                    f"Hazard: {info['reason']}. AgriMind AI strictly prohibits its use. "
                    "Please choose a recommended certified bio-friendly alternative."
                )
            }

        # Check if chemical is among registered approved substances
        matched_approved = [
            p for p in self.pesticides
            if chem_clean in p["name"].lower() or chem_clean in p["active_ingredient"].lower()
        ]
        if matched_approved:
            p = matched_approved[0]
            return {
                "is_banned": False,
                "chemical": p["name"],
                "status": "Approved by CIBRC",
                "type": p["type"],
                "approved": True
            }

        # Not on either list. The banned list is not exhaustive, so this is not a clearance.
        return {
            "is_banned": False,
            "chemical": chemical_name,
            "status": ("Not in AgriMind's banned/restricted or approved lists (the lists are not exhaustive): "
                       "check the CIB&RC registration on the product label"),
            "approved": False
        }

    def recommend_treatment(
        self,
        crop: str,
        disease_or_pest: str,
        growth_stage: str = "Vegetative",
        tank_capacity_litres: float = 15.0
    ) -> dict:
        """
        Generate comprehensive, verified chemical and organic prescription for a crop disease.
        """
        crop_clean = crop.lower().strip()
        disease_clean = disease_or_pest.lower().strip()
        stage_clean = growth_stage.lower().strip()

        # 1. Match Chemical Pesticide
        matched_pesticides = []
        for p in self.pesticides:
            # Check crop match
            crop_match = crop_on_label(crop_clean, p["target_crops"])
            # Check disease match (whole names, see disease_match_strength)
            strength = max((disease_match_strength(disease_clean, d) for d in p["target_diseases"]), default=0)
            if strength:
                matched_pesticides.append(((int(crop_match), strength), p))

        # Crop on the label first, then the closer disease match (stable for ties)
        matched_pesticides.sort(key=lambda x: x[0], reverse=True)
        primary_chemical = matched_pesticides[0][1] if matched_pesticides else self.pesticides[0]

        # 2. Match Organic Alternative
        scored_organic = []
        for org in self.organic:
            strength = max((disease_match_strength(disease_clean, d) for d in org["target_diseases"]), default=0)
            if strength:
                scored_organic.append((strength, org))
        scored_organic.sort(key=lambda x: x[0], reverse=True)
        matched_organic = [org for _, org in scored_organic]

        primary_organic = matched_organic[0] if matched_organic else self.organic[0]

        # 3. Dosage Calculations for Farmer's Tank Size
        unit = "ml" if "SC" in primary_chemical["name"] or "EC" in primary_chemical["name"] or "SL" in primary_chemical["name"] else "grams"
        tank_dosage = round(primary_chemical["dosage_per_litre_gm"] * tank_capacity_litres, 1)

        # 4. Stage-specific Agronomic Guardrails
        safety_alerts = []
        phi_days = primary_chemical["pre_harvest_interval_days"]

        if "flower" in stage_clean:
            safety_alerts.append(
                "🐝 FLOWERING STAGE WARNING: Active pollinators and bees present. "
                "Do not spray during morning/daylight hours. Apply strictly after sunset or switch to organic bio-control."
            )
        if "harvest" in stage_clean or "mature" in stage_clean:
            if phi_days > 5:
                safety_alerts.append(
                    f"⚠️ PRE-HARVEST ALERT: Crop is near harvest. This chemical carries a {phi_days}-day Pre-Harvest Interval (PHI). "
                    "Do NOT harvest produce before this waiting period expires to ensure zero toxic chemical residue."
                )

        return {
            # Additive flags: False means the chemical/organic entries below are the
            # list defaults, not a match for this disease or pest.
            "match_found": bool(matched_pesticides),
            "organic_match_found": bool(matched_organic),
            # Additive: whether AgriMind's record for the chosen product lists this crop. False means
            # off-label for this crop as far as AgriMind knows: use only if the product label lists it.
            "crop_listed": bool(matched_pesticides) and crop_on_label(crop_clean, primary_chemical["target_crops"]),
            "crop": crop,
            "disease": disease_or_pest,
            "growth_stage": growth_stage,
            "tank_capacity_litres": tank_capacity_litres,
            "chemical_remedy": {
                "name": primary_chemical["name"],
                "active_ingredient": primary_chemical["active_ingredient"],
                "type": primary_chemical["type"],
                "frac_code": primary_chemical["frac_code"],
                "dosage_per_litre": f"{primary_chemical['dosage_per_litre_gm']} {unit}/litre",
                "dosage_per_acre": f"{primary_chemical['dosage_per_acre_gm']} {unit}/acre",
                "tank_dosage_amount": tank_dosage,
                "tank_dosage_unit": unit,
                "tank_dosage_text": f"{tank_dosage} {unit} for a {tank_capacity_litres}-litre spray tank",
                "pre_harvest_interval_days": phi_days,
                "bee_toxicity": primary_chemical["bee_toxicity"],
                "precautions": primary_chemical["precautions"],
                "government_approved": True
            },
            "organic_remedy": {
                "name": primary_organic["name"],
                "type": primary_organic["type"],
                "dosage": primary_organic["dosage_per_litre"],
                "safety_category": primary_organic["safety_category"],
                "benefits": primary_organic["benefits"],
                "pre_harvest_interval_days": primary_organic["safety_interval_days"]
            },
            "safety_alerts": safety_alerts,
            "general_ppe": [
                "Wear protective eye goggles, face mask, and rubber gloves during chemical dilution.",
                "Spray along the direction of the wind — never spray against wind drift.",
                "Triple-rinse and puncture empty pesticide containers before safe disposal."
            ]
        }


# Singleton instance
treatment_advisor = TreatmentAdvisor()
