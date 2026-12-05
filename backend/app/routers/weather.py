"""
AgriMind AI — Weather API Router
Live forecast and field advisories for one of the caller's farms (Open-Meteo, free, no key).
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.database import get_db
from app.integrations import weather
from app.models import Farm, User
from app.utils.auth import get_current_user
from app.utils.rate_limit import enforce, live_data_limiter

router = APIRouter(prefix="/weather", tags=["Weather & Irrigation"])

_STATUS_CODES = {"rate_limited": status.HTTP_503_SERVICE_UNAVAILABLE, "unavailable": status.HTTP_503_SERVICE_UNAVAILABLE}


@router.get("/forecast")
async def get_farm_forecast(
    farm_id: Optional[str] = Query(None, max_length=36),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Forecast for the given farm (default: the caller's first farm with a recorded location)."""
    enforce(live_data_limiter, current_user.id, "Too many weather requests. Please wait a minute.")
    query = db.query(Farm).filter(Farm.owner_id == current_user.id)
    if farm_id:
        farm = query.filter(Farm.id == farm_id).first()
        if not farm:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farm not found")
    else:
        farm = query.filter(Farm.location_lat.isnot(None), Farm.location_lng.isnot(None)).first() or query.first()
        if not farm:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Add a farm first to see its weather.")
    if not weather.valid_coordinates(farm.location_lat, farm.location_lng):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This farm has no location yet. Set its location to see the forecast.",
        )
    farm_name, lat, lng = farm.name, farm.location_lat, farm.location_lng
    result = await run_in_threadpool(weather.get_forecast, lat, lng)  # blocking HTTP off the event loop
    if result["status"] != "ok":
        raise HTTPException(status_code=_STATUS_CODES.get(result["status"], status.HTTP_502_BAD_GATEWAY),
                            detail=result["message"])
    return {"farm_id": farm.id, "farm_name": farm_name, **result}
