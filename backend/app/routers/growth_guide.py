"""
AgriMind AI — Crop Growth Guide API Router
Provides stage-wise agronomic timelines, irrigation management, fertilizer splits,
and personalized farm activity schedules.
"""

import logging
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.ml.growth_guide import CROP_GROWTH_GUIDES, get_growth_schedule, today_in_india
from app.ml.orchestrator.agent_tools import resolve_guide_crop
from app.utils.auth import get_current_user

logger = logging.getLogger(__name__)

# Every endpoint requires a signed-in user.
router = APIRouter(
    prefix="/growth-guide", tags=["Crop Growth Guide (POP)"], dependencies=[Depends(get_current_user)]
)


class ScheduleRequest(BaseModel):
    crop: str = Field(..., min_length=2, max_length=50)
    # An ISO date (YYYY-MM-DD); anything else is a 422 instead of silently becoming today.
    sowing_date: date = Field(default_factory=today_in_india)


@router.post("/schedule")
def generate_crop_schedule(data: ScheduleRequest):
    """
    Generate personalized stage-wise agronomic calendar based on crop sowing date.
    Calculates current active stage, target dates, and upcoming field actions.
    """
    # Same resolver as the chat agent: the guide key, its display name or a known alias
    # ("Rice (Paddy)", "paddy" -> rice). Another crop's calendar is never substituted, so
    # "sweet potato" is not potato.
    crop_key = resolve_guide_crop(data.crop)
    if crop_key is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No growth guide for '{data.crop}'. Available crops: {', '.join(CROP_GROWTH_GUIDES)}",
        )

    try:
        return get_growth_schedule(crop_key, data.sowing_date.isoformat())
    except Exception as e:
        logger.exception("Growth schedule generation failed for crop=%s", crop_key)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate the growth schedule. Please try again.",
        ) from e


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
