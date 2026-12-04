"""
AgriMind AI — Crop Recommendation API Router
Provides multi-model crop suitability ranking, farm-profile auto-filling, and economic profitability analysis.
"""

import logging

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Farm
from app.utils.auth import get_current_user
from app.schemas import CropRecommendationRequest
from app.ml.crop_recommendation import crop_recommender, CROP_CATALOG, calculate_profitability

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/crop", tags=["Crop Recommendation (Ensemble ML)"])


@router.post("/recommend")
def recommend_crops(
    data: CropRecommendationRequest,
    top_k: int = Query(4, ge=1, le=10),
    area_acres: float = Query(1.0, ge=0.1, le=1000.0),
    farm_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Recommend top ranked crops based on soil NPK chemistry and ambient weather.
    Includes economic net return and risk estimation per crop.
    """
    # If farm_id is provided, verify ownership
    if farm_id:
        farm = db.query(Farm).filter(Farm.id == farm_id, Farm.owner_id == current_user.id).first()
        if farm and farm.area_acres:
            area_acres = farm.area_acres

    try:
        results = crop_recommender.recommend(
            nitrogen=data.nitrogen,
            phosphorus=data.phosphorus,
            potassium=data.potassium,
            temperature=data.temperature,
            humidity=data.humidity,
            ph=data.ph,
            rainfall=data.rainfall,
            top_k=top_k,
            area_acres=area_acres
        )
        return results
    except Exception as e:
        logger.exception("Crop recommendation failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Crop recommendation failed. Please try again."
        ) from e


@router.get("/from-farm/{farm_id}")
def recommend_from_farm(
    farm_id: str,
    temperature: float = Query(25.0),
    humidity: float = Query(75.0),
    rainfall: float = Query(150.0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Auto-fill soil N-P-K and pH from a farmer's registered farm profile and generate recommendations.
    """
    farm = db.query(Farm).filter(Farm.id == farm_id, Farm.owner_id == current_user.id).first()
    if not farm:
        raise HTTPException(status_code=404, detail="Farm profile not found.")

    nitrogen = farm.nitrogen if farm.nitrogen is not None else 80.0
    phosphorus = farm.phosphorus if farm.phosphorus is not None else 45.0
    potassium = farm.potassium if farm.potassium is not None else 45.0
    ph = farm.soil_ph if farm.soil_ph is not None else 6.5
    area = farm.area_acres if farm.area_acres is not None else 1.0

    return crop_recommender.recommend(
        nitrogen=nitrogen,
        phosphorus=phosphorus,
        potassium=potassium,
        temperature=temperature,
        humidity=humidity,
        ph=ph,
        rainfall=rainfall,
        top_k=4,
        area_acres=area
    )


@router.get("/catalog", dependencies=[Depends(get_current_user)])
def get_crop_catalog():
    """Retrieve all 22 agronomic crops supported by the recommendation system."""
    return {
        "total_crops": len(CROP_CATALOG),
        "crops": CROP_CATALOG
    }


@router.get("/profitability/{crop_key}", dependencies=[Depends(get_current_user)])
def get_crop_profitability(
    crop_key: str,
    area_acres: float = Query(1.0, ge=0.1, le=1000.0)
):
    """Calculate economic cost, revenue, and net return breakdown for a specific crop."""
    profit = calculate_profitability(crop_key, area_acres=area_acres)
    if not profit:
        raise HTTPException(status_code=404, detail=f"Crop '{crop_key}' not found in catalog.")
    return profit
