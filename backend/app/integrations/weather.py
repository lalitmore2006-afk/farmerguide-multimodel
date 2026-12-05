"""
AgriMind AI — Weather Forecast Client (Open-Meteo)
Current conditions and a daily forecast for a farm's coordinates, plus deterministic field advisories
(spray window, irrigation water balance, heat and frost) computed only from the returned numbers.

Open-Meteo is free for non-commercial use, needs no key, and its data is CC BY 4.0 (attribution is
returned with every result). Coordinates are rounded to 2 decimals (about 1 km) before they are sent
or cached. Never raises: failures come back as {"status": "unavailable" | "rate_limited", ...}.
"""

import logging
import math
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx

from app.config import (
    LIVE_DATA_TIMEOUT_SECONDS, OPEN_METEO_BASE_URL, WEATHER_CACHE_SECONDS, WEATHER_FORECAST_DAYS,
)
from app.integrations import bounded_get
from app.utils.ttl_cache import TTLCache

logger = logging.getLogger("agrimind.weather")

SOURCE = "Open-Meteo (open-meteo.com)"
ATTRIBUTION = "Weather data by Open-Meteo.com, CC BY 4.0"

CURRENT_VARS = ["temperature_2m", "relative_humidity_2m", "precipitation", "wind_speed_10m"]
DAILY_VARS = [
    "temperature_2m_max", "temperature_2m_min", "precipitation_sum", "precipitation_probability_max",
    "et0_fao_evapotranspiration", "wind_speed_10m_max",
]

# ─── Advisory thresholds (general field practice; product labels take precedence) ───
RAIN_PROBABILITY_SPRAY_PCT = 60     # rain likely: sprays may wash off
RAIN_AMOUNT_SPRAY_MM = 2.0
WIND_DRIFT_KMH = 15.0               # spray drift risk above this wind speed
HEAT_STRESS_C = 40.0
FROST_RISK_C = 4.0                  # 2 m air temperature; ground frost is possible below this
WATER_BALANCE_DAYS = 3

_cache = TTLCache(WEATHER_CACHE_SECONDS, max_items=1024)


def _http_get(url: str, params: Dict[str, Any]) -> httpx.Response:
    """The single network call (tests patch this)."""
    return bounded_get(url, params, LIVE_DATA_TIMEOUT_SECONDS)


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _num(value: Any) -> Optional[float]:
    """A finite float, or None for missing/invalid values (Open-Meteo returns null for gaps)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) else None


def valid_coordinates(lat: Any, lon: Any) -> bool:
    lat, lon = _num(lat), _num(lon)
    return lat is not None and lon is not None and -90 <= lat <= 90 and -180 <= lon <= 180


def _unavailable(message: str, status: str = "unavailable") -> Dict[str, Any]:
    return {"status": status, "source": SOURCE, "message": message}


# ─── Advisories ───────────────────────────────────────────────────────────────

def build_advisories(daily: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Deterministic advisories from the forecast numbers only. Each states its basis."""
    advisories: List[Dict[str, Any]] = []
    for day in daily[:2]:  # spraying: today and tomorrow
        prob, rain, wind = day.get("rain_probability_pct"), day.get("rain_mm"), day.get("wind_max_kmh")
        if (prob is not None and prob >= RAIN_PROBABILITY_SPRAY_PCT) or (rain is not None and rain >= RAIN_AMOUNT_SPRAY_MM):
            advisories.append({
                "type": "spray", "level": "caution", "date": day["date"],
                "message": (f"Rain likely on {day['date']} ({_fmt(prob, '%')} chance, {_fmt(rain, ' mm')}): avoid "
                            "spraying that day. Most products need a rain-free period after application; check the label."),
            })
        if wind is not None and wind > WIND_DRIFT_KMH:
            advisories.append({
                "type": "spray", "level": "caution", "date": day["date"],
                "message": (f"Wind up to {_fmt(wind, ' km/h')} on {day['date']}: spray drift risk. "
                            "Spray in the calm early-morning hours."),
            })

    window = daily[:WATER_BALANCE_DAYS]
    rains = [d.get("rain_mm") for d in window]
    et0s = [d.get("et0_mm") for d in window]
    if window and None not in rains and None not in et0s:
        rain_total, et0_total = round(sum(rains), 1), round(sum(et0s), 1)
        covered = rain_total >= et0_total
        advisories.append({
            "type": "irrigation", "level": "info", "date": window[0]["date"],
            "message": (
                f"Next {len(window)} days: expected rain {rain_total} mm vs. water lost to evaporation (reference ET₀) "
                f"{et0_total} mm. "
                + ("Rain should cover it, so irrigation can likely wait; check soil moisture first."
                   if covered else
                   "Rain will not cover it; plan irrigation for your crop stage and soil moisture.")
            ),
        })

    for day in daily:
        t_max, t_min = day.get("t_max_c"), day.get("t_min_c")
        if t_max is not None and t_max >= HEAT_STRESS_C:
            advisories.append({
                "type": "heat", "level": "warning", "date": day["date"],
                "message": (f"{_fmt(t_max, ' °C')} forecast on {day['date']}: heat stress risk. Irrigate in the early "
                            "morning or evening and avoid spraying in the afternoon heat."),
            })
            break
    for day in daily:
        t_min = day.get("t_min_c")
        if t_min is not None and t_min <= FROST_RISK_C:
            advisories.append({
                "type": "frost", "level": "warning", "date": day["date"],
                "message": (f"Minimum {_fmt(t_min, ' °C')} forecast on {day['date']}: frost risk for sensitive crops. "
                            "A light irrigation the evening before can reduce frost damage."),
            })
            break
    return advisories


def _fmt(value: Optional[float], unit: str) -> str:
    if value is None:
        return "unknown"
    text = f"{value:.1f}".rstrip("0").rstrip(".")
    return f"{text}{unit}"


# ─── Parsing ──────────────────────────────────────────────────────────────────

def _parse(data: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(data, dict):
        return None
    daily_raw, current_raw = data.get("daily"), data.get("current") or {}
    if not isinstance(daily_raw, dict) or not isinstance(daily_raw.get("time"), list) or not isinstance(current_raw, dict):
        return None
    dates = daily_raw["time"]
    columns = {}
    for var in DAILY_VARS:
        values = daily_raw.get(var)
        if not isinstance(values, list) or len(values) != len(dates):
            return None
        columns[var] = values
    daily = []
    for i, date in enumerate(dates):
        if not isinstance(date, str):
            return None
        daily.append({
            "date": date,
            "t_max_c": _num(columns["temperature_2m_max"][i]),
            "t_min_c": _num(columns["temperature_2m_min"][i]),
            "rain_mm": _num(columns["precipitation_sum"][i]),
            "rain_probability_pct": _num(columns["precipitation_probability_max"][i]),
            "et0_mm": _num(columns["et0_fao_evapotranspiration"][i]),
            "wind_max_kmh": _num(columns["wind_speed_10m_max"][i]),
        })
    current = {
        "time": current_raw.get("time") if isinstance(current_raw.get("time"), str) else None,
        "temperature_c": _num(current_raw.get("temperature_2m")),
        "humidity_pct": _num(current_raw.get("relative_humidity_2m")),
        "rain_mm": _num(current_raw.get("precipitation")),
        "wind_kmh": _num(current_raw.get("wind_speed_10m")),
    }
    return {"current": current, "daily": daily}


# ─── Public API ───────────────────────────────────────────────────────────────

def get_forecast(lat: Any, lon: Any) -> Dict[str, Any]:
    """Forecast for the coordinates. Results (including failures) are never invented."""
    if not valid_coordinates(lat, lon):
        return _unavailable("The farm location is missing or invalid.", status="invalid_input")
    lat_r, lon_r = round(float(lat), 2), round(float(lon), 2)
    key = (lat_r, lon_r)
    cached = _cache.get(key)
    if cached is not None:
        return {**cached, "cached": True}

    params = {
        "latitude": lat_r, "longitude": lon_r,
        "current": ",".join(CURRENT_VARS), "daily": ",".join(DAILY_VARS),
        "timezone": "Asia/Kolkata", "forecast_days": WEATHER_FORECAST_DAYS,
    }
    try:
        resp = _http_get(OPEN_METEO_BASE_URL, params=params)
    except httpx.HTTPError as exc:
        logger.warning("Open-Meteo request failed: %s", type(exc).__name__)
        return _unavailable("The weather service could not be reached. Please try again later.")

    if resp.status_code == 429:
        return _unavailable("The free weather service is busy (rate limit). Please try again later.", "rate_limited")
    if resp.status_code != 200:
        logger.warning("Open-Meteo returned HTTP %s", resp.status_code)
        return _unavailable("The weather service returned an error. Please try again later.")
    try:
        parsed = _parse(resp.json())
    except ValueError:
        parsed = None
    if parsed is None or not parsed["daily"]:
        logger.warning("Open-Meteo response had an unexpected shape")
        return _unavailable("The weather service returned data in an unexpected format.")

    result = {
        "status": "ok",
        "source": SOURCE,
        "attribution": ATTRIBUTION,
        "location": {"lat": lat_r, "lon": lon_r},
        "timezone": "Asia/Kolkata",
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "current": parsed["current"],
        "daily": parsed["daily"],
        "advisories": build_advisories(parsed["daily"]),
        "notes": ["Forecasts are model estimates and can change; recheck before spraying or irrigating."],
        "cached": False,
    }
    _cache.set(key, result)
    return result
