"""
AgriMind AI — Mandi Price API Router
Latest Agmarknet wholesale prices via data.gov.in (free key). Nothing is shown when the source has
no data: there are no fallback or estimated prices.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.concurrency import run_in_threadpool

from app.integrations import mandi
from app.models import User
from app.utils.auth import get_current_user
from app.utils.rate_limit import enforce, live_data_limiter

router = APIRouter(prefix="/market", tags=["Mandi Prices"])

_STATUS_CODES = {
    "not_configured": status.HTTP_503_SERVICE_UNAVAILABLE,
    "unavailable": status.HTTP_503_SERVICE_UNAVAILABLE,
    "rate_limited": status.HTTP_503_SERVICE_UNAVAILABLE,
    "invalid_input": status.HTTP_422_UNPROCESSABLE_CONTENT,
}


@router.get("/status")
def market_status(current_user: User = Depends(get_current_user)):
    """Whether live mandi prices are configured (no network call)."""
    return {"configured": mandi.is_configured(), "source": mandi.SOURCE}


@router.get("/prices")
async def get_mandi_prices(
    commodity: str = Query(..., min_length=2, max_length=60),
    state: Optional[str] = Query(None, max_length=60),
    district: Optional[str] = Query(None, max_length=60),
    market: Optional[str] = Query(None, max_length=60),
    current_user: User = Depends(get_current_user),
):
    """Latest reported prices for a commodity. 'no_data' is a 200 with an empty result, not an error."""
    enforce(live_data_limiter, current_user.id, "Too many price requests. Please wait a minute.")
    result = await run_in_threadpool(mandi.get_prices, commodity, state, district, market)
    if result["status"] in _STATUS_CODES:
        raise HTTPException(status_code=_STATUS_CODES[result["status"]], detail=result["message"])
    return result
