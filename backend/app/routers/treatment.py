"""
AgriMind AI — Treatment & Pesticide Advisor API Router
Provides certified chemical and organic disease treatments, spray tank dosage calculators,
and banned chemical safety checks.
"""

import logging

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field, field_validator

from app.utils.auth import get_current_user
from app.ml.treatment_advisor import (
    treatment_advisor, APPROVED_PESTICIDES, ORGANIC_REMEDIES, BANNED_CHEMICALS
)
from app.ml.treatment_advisor import registry as pesticide_registry
from app.ml.soil_advisory import evaluate_soil_health
from app.ml.crop_recommendation import CROP_CATALOG
from app.ml.orchestrator.agent_tools import resolve_catalog_crop, standard_soil_values

logger = logging.getLogger(__name__)

# Every endpoint requires a signed-in user.
router = APIRouter(
    prefix="/treatment", tags=["Treatment & Pesticide Advisor"], dependencies=[Depends(get_current_user)]
)


class TreatmentRequest(BaseModel):
    crop: str = Field(..., min_length=2)
    disease_or_pest: str = Field(..., min_length=2)
    growth_stage: str = Field(default="Vegetative")
    tank_capacity_litres: float = Field(default=15.0, ge=1.0, le=500.0)


class SafetyCheckRequest(BaseModel):
    chemical_name: str = Field(..., min_length=2)


@router.post("/recommend")
def recommend_treatment(data: TreatmentRequest):
    """
    Recommend certified chemical pesticide, bio-organic alternative, tank dosage,
    and Pre-Harvest Interval (PHI) for a crop pathogen.
    """
    try:
        prescription = treatment_advisor.recommend_treatment(
            crop=data.crop,
            disease_or_pest=data.disease_or_pest,
            growth_stage=data.growth_stage,
            tank_capacity_litres=data.tank_capacity_litres
        )
        return prescription
    except Exception as e:
        logger.exception("Treatment recommendation failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Treatment recommendation failed. Please try again."
        ) from e


@router.post("/safety-check")
def check_pesticide_safety(data: SafetyCheckRequest):
    """
    Check if a pesticide is banned, restricted, or approved under Indian & global agricultural standards.
    """
    return treatment_advisor.check_chemical_safety(data.chemical_name)


@router.get("/pesticides")
def list_approved_pesticides(
    crop: Optional[str] = Query(None),
    disease: Optional[str] = Query(None)
):
    """List approved CIBRC registered pesticides with optional crop or disease filtering."""
    pesticides = APPROVED_PESTICIDES
    if crop:
        pesticides = [p for p in pesticides if any(crop.lower() in c.lower() for c in p["target_crops"])]
    if disease:
        pesticides = [p for p in pesticides if any(disease.lower() in d.lower() for d in p["target_diseases"])]

    return {
        "total": len(pesticides),
        "pesticides": pesticides
    }


@router.get("/organic")
def list_organic_remedies():
    """List certified organic and biological remedies."""
    return {
        "total": len(ORGANIC_REMEDIES),
        "remedies": ORGANIC_REMEDIES
    }


@router.get("/banned-list")
def list_banned_chemicals():
    """List banned and hazardous agricultural substances with toxicological explanations."""
    return {
        "total": len(BANNED_CHEMICALS),
        "banned_chemicals": list(BANNED_CHEMICALS.values())
    }


# ─── Registered Uses, Spray Plan & Tank Mix (CIB&RC Major Uses) ─────────────

def _clean_items(items: List[str], max_len: int) -> List[str]:
    out = []
    for item in items:
        text = " ".join(str(item).split())
        if not text:
            continue
        if len(text) < 2 or len(text) > max_len:
            raise ValueError(f"each entry must be 2-{max_len} characters")
        if text.lower() not in [o.lower() for o in out]:
            out.append(text)
    return out


class SprayPlanRequest(BaseModel):
    crop: str = Field(..., min_length=2, max_length=60)
    problems: List[str] = Field(..., min_length=1, max_length=3)
    area_acres: float = Field(default=1.0, ge=0.01, le=10000.0, allow_inf_nan=False)
    tank_litres: float = Field(default=15.0, ge=1.0, le=500.0, allow_inf_nan=False)
    soil_type: Optional[str] = Field(default=None, max_length=40)
    soil_ph: Optional[float] = Field(default=None, ge=3.0, le=10.0, allow_inf_nan=False)

    @field_validator("problems")
    @classmethod
    def _problems(cls, v: List[str]) -> List[str]:
        cleaned = _clean_items(v, 80)
        if not cleaned:
            raise ValueError("give at least one pest, disease or 'weeds'")
        return cleaned


class MixCheckRequest(BaseModel):
    products: List[str] = Field(..., min_length=2, max_length=5)
    crop: Optional[str] = Field(default=None, max_length=60)

    @field_validator("products")
    @classmethod
    def _products(cls, v: List[str]) -> List[str]:
        cleaned = _clean_items(v, 100)
        if len(cleaned) < 2:
            raise ValueError("give at least two different products")
        return cleaned


def _soil_context(crop: str, soil_type: Optional[str], soil_ph: Optional[float]) -> Optional[dict]:
    """pH rating (ICAR classes, soil engine) and the crop's recorded soil preference, when given."""
    if soil_ph is None and not soil_type:
        return None
    out: dict = {"soil_type_given": soil_type}
    if soil_ph is not None:
        std = standard_soil_values()
        report = evaluate_soil_health(std["n"], std["p"], std["k"], soil_ph, std["oc"])
        rating = (report.get("soil_properties") or {}).get("ph", {})
        out["ph"] = {"value": rating.get("value"), "status": rating.get("status"),
                     "advice": rating.get("recommendation"), "source": "AgriMind soil engine (ICAR pH classes)"}
    key = resolve_catalog_crop(crop)
    if key and CROP_CATALOG.get(key, {}).get("soil_pref"):
        out["crop_soil_preference"] = CROP_CATALOG[key]["soil_pref"]
    return out


@router.get("/registered-crops")
def registered_crops():
    """Crops covered by the official CIB&RC registered-use lists, with the source edition."""
    if not pesticide_registry.is_available():
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="The registered pesticide list is not installed on this server.")
    return {"crops": pesticide_registry.registered_crop_keys(), "source": pesticide_registry.source_info()}


@router.post("/spray-plan")
def spray_plan(data: SprayPlanRequest):
    """Registered products for a crop and up to three problems, with per-acre, per-area and per-tank amounts
    (only from cross-checked doses), waiting periods and registered ready-mixes covering several problems."""
    if not pesticide_registry.is_available():
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="The registered pesticide list is not installed on this server.")
    plan = pesticide_registry.spray_plan(data.crop, data.problems, area_acres=data.area_acres,
                                         tank_litres=data.tank_litres, max_options=8)
    if plan["status"] == "not_available":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail="This crop is not in the official registered-use list. Choose a listed crop.")
    plan["soil"] = _soil_context(data.crop, data.soil_type, data.soil_ph)
    return plan


@router.post("/mix-check")
def mix_check(data: MixCheckRequest):
    """Can these products go in one spray tank? Verdict with reasons, mixing order and the jar test."""
    if not pesticide_registry.is_available():
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="The registered pesticide list is not installed on this server.")
    result = pesticide_registry.check_tank_mix(data.products, data.crop)
    if result.get("status") != "ok":
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=result.get("message"))
    return result
