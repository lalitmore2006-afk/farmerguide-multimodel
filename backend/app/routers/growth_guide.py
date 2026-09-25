"""
AgriMind AI — Crop Growth Guide API Router
Provides stage-wise agronomic timelines, irrigation management, fertilizer splits,
and personalized farm activity schedules.
"""

from datetime import date
from typing import Optional
from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.ml.growth_guide import CROP_GROWTH_GUIDES, get_growth_schedule

router = APIRouter(prefix="/growth-guide", tags=["Crop Growth Guide (POP)"])


class ScheduleRequest(BaseModel):
    crop: str = Field(..., min_length=2)
    sowing_date: str = Field(default_factory=lambda: date.today().isoformat())


@router.post("/schedule")
def generate_crop_schedule(data: ScheduleRequest):
    """
    Generate personalized stage-wise agronomic calendar based on crop sowing date.
    Calculates current active stage, target dates, and upcoming field actions.
    """
    crop_clean = data.crop.lower().strip()
    if crop_clean not in CROP_GROWTH_GUIDES and "tomato" not in crop_clean and "potato" not in crop_clean and "rice" not in crop_clean:
        # Fallback to tomato if crop not explicitly modeled yet
        crop_clean = "tomato"

    try:
        schedule = get_growth_schedule(crop_clean, data.sowing_date)
        return schedule
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate growth schedule: {str(e)}"
        )


@router.get("/crops")
def list_available_guides():
    """List all crops with verified Package of Practices guides."""
    crops_summary = []
    for key, guide in CROP_GROWTH_GUIDES.items():
        crops_summary.append({
            "key": key,
            "crop_name": guide["crop_name"],
            "category": guide["category"],
            "seed_rate": guide["seed_rate"],
            "total_stages": len(guide["stages"])
        })
    return {
        "total": len(crops_summary),
        "crops": crops_summary
    }


@router.get("/{crop_name}")
def get_crop_guide(crop_name: str):
    """Retrieve full stage-wise agronomic Package of Practices for a specific crop."""
    crop_clean = crop_name.lower().strip()
    if crop_clean not in CROP_GROWTH_GUIDES:
        raise HTTPException(
            status_code=404,
            detail=f"Growth guide for '{crop_name}' not found. Available crops: {', '.join(CROP_GROWTH_GUIDES.keys())}"
        )
    return CROP_GROWTH_GUIDES[crop_clean]
