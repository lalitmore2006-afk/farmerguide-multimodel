"""
AgriMind AI — Treatment & Pesticide Advisor API Router
Provides certified chemical and organic disease treatments, spray tank dosage calculators,
and banned chemical safety checks.
"""

import logging

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.utils.auth import get_current_user
from app.ml.treatment_advisor import (
    treatment_advisor, APPROVED_PESTICIDES, ORGANIC_REMEDIES, BANNED_CHEMICALS
)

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
