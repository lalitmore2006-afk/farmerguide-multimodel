"""
AgriMind AI — Mandi Price Client (Agmarknet via data.gov.in)
Daily wholesale prices (min / max / modal, ₹ per quintal) reported by APMC markets to Agmarknet,
served by India's Open Government Data platform (api.data.gov.in, free key, GODL-India licence).

The dataset's field ids differ between data.gov.in resources ("state" vs "State", "Min_x0020_Price"),
so they are read from the API's own `field` list and matched by normalised name instead of being
hard-coded. Never raises and never invents a price: failures come back with a status
(not_configured, invalid_input, no_data, rate_limited, unavailable). The API key is never logged.
"""

import logging
import math
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx

from app.config import (
    DATA_GOV_IN_API_KEY, DATA_GOV_IN_BASE_URL, MANDI_CACHE_SECONDS, MANDI_RESOURCE_ID, MANDI_TIMEOUT_SECONDS,
)
from app.integrations import bounded_get
from app.utils.ttl_cache import TTLCache

logger = logging.getLogger("agrimind.mandi")

SOURCE = "Agmarknet daily mandi prices via data.gov.in (Open Government Data, GODL-India)"
UNIT = "₹ per quintal (100 kg)"
LOGICAL_FIELDS = ["state", "district", "market", "commodity", "variety", "grade", "arrival_date",
                  "min_price", "max_price", "modal_price"]
FILTERABLE = ("state", "district", "market", "commodity")
MAX_RECORDS = 500
_RESOURCE_ID_PATTERN = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
_TEXT_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9 .,&()/'-]{1,59}$")
_UNSAFE_CHARS = re.compile(r"[^A-Za-z0-9 .,&()/'-]")
_DATE_FORMATS = ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d", "%d-%b-%Y")

# Agmarknet commodity names for common local/English names (best effort; exact names otherwise).
COMMODITY_ALIASES = {
    "rice": "Paddy(Dhan)(Common)", "paddy": "Paddy(Dhan)(Common)", "dhan": "Paddy(Dhan)(Common)",
    "soybean": "Soyabean", "gehu": "Wheat", "gehun": "Wheat", "pyaz": "Onion", "kanda": "Onion",
    "tamatar": "Tomato", "aloo": "Potato", "batata": "Potato", "kapas": "Cotton", "makka": "Maize",
    "corn": "Maize", "chana": "Bengal Gram(Gram)(Whole)", "gram": "Bengal Gram(Gram)(Whole)",
    "tur": "Arhar (Tur/Red Gram)(Whole)", "arhar": "Arhar (Tur/Red Gram)(Whole)",
}

_PLACEHOLDER = re.compile(r"^(your[_-]|<|x{6,}|changeme|replace)", re.IGNORECASE)

_result_cache = TTLCache(MANDI_CACHE_SECONDS, max_items=512)
_schema_cache = TTLCache(24 * 3600, max_items=4)


def _http_get(url: str, params: Dict[str, Any]) -> httpx.Response:
    """The single network call (tests patch this)."""
    return bounded_get(url, params, MANDI_TIMEOUT_SECONDS)


# ─── Configuration ────────────────────────────────────────────────────────────

def is_configured() -> bool:
    key = DATA_GOV_IN_API_KEY
    return bool(key) and len(key) >= 20 and not _PLACEHOLDER.match(key) and bool(_RESOURCE_ID_PATTERN.match(MANDI_RESOURCE_ID))


def _status(status: str, message: str) -> Dict[str, Any]:
    return {"status": status, "source": SOURCE, "message": message}


# ─── Normalisation ────────────────────────────────────────────────────────────

def _norm_name(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(text).lower().replace("_x0020_", ""))


def map_fields(fields: Any) -> Dict[str, str]:
    """{logical name: field id} from the API's `field` list, matching id or display name."""
    mapping: Dict[str, str] = {}
    if not isinstance(fields, list):
        return mapping
    wanted = {_norm_name(name): name for name in LOGICAL_FIELDS}
    for field in fields:
        if not isinstance(field, dict) or not isinstance(field.get("id"), str):
            continue
        for candidate in (field.get("id"), field.get("name")):
            logical = wanted.get(_norm_name(candidate or ""))
            if logical and logical not in mapping:
                mapping[logical] = field["id"]
    return mapping


def normalise_text(value: Optional[str], *, commodity: bool = False) -> Optional[str]:
    """Trimmed, validated filter text in Agmarknet's title case; None if empty. Raises ValueError."""
    if value is None or not str(value).strip():
        return None
    text = re.sub(r"\s+", " ", str(value).strip())
    if commodity and text.lower() in COMMODITY_ALIASES:
        return COMMODITY_ALIASES[text.lower()]
    if not _TEXT_PATTERN.match(text):
        raise ValueError("Names may use English letters, digits, spaces and . , & ( ) / ' - only (2-60 characters).")
    return text if any(c.isupper() for c in text[1:]) or "(" in text else text.title()


def _clean_text(value: Any) -> Optional[str]:
    """Upstream text reduced to a safe character set (no Markdown/table syntax, no newlines), 60 chars."""
    if value is None:
        return None
    text = re.sub(r"\s+", " ", _UNSAFE_CHARS.sub(" ", str(value))).strip()[:60].strip()
    return text or None


OUTLIER_FACTOR = 10


def _median(sorted_values: List[float]) -> float:
    n = len(sorted_values)
    mid = n // 2
    return sorted_values[mid] if n % 2 else round((sorted_values[mid - 1] + sorted_values[mid]) / 2, 2)


def usable_state(value: Any) -> Optional[str]:
    """A recorded farm state as a filter, or None if it is not a valid Agmarknet name."""
    try:
        return normalise_text(value)
    except ValueError:
        return None


def _price(value: Any) -> Optional[float]:
    try:
        number = float(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) and number > 0 else None


def _date(value: Any) -> Optional[str]:
    text = str(value or "").strip()
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date().isoformat()  # noqa: DTZ007 — a calendar date, no time
        except ValueError:
            continue
    return None


def _record(raw: Dict[str, Any], mapping: Dict[str, str]) -> Optional[Dict[str, Any]]:
    get = lambda name: raw.get(mapping[name]) if name in mapping else None  # noqa: E731
    modal = _price(get("modal_price"))
    if modal is None:
        return None
    return {
        "state": _clean_text(get("state")), "district": _clean_text(get("district")),
        "market": _clean_text(get("market")), "commodity": _clean_text(get("commodity")),
        "variety": _clean_text(get("variety")), "grade": _clean_text(get("grade")),
        "arrival_date": _date(get("arrival_date")),
        "min_price": _price(get("min_price")), "max_price": _price(get("max_price")), "modal_price": modal,
    }


# ─── HTTP ─────────────────────────────────────────────────────────────────────

def _fetch(params: Dict[str, Any]) -> Any:
    """GET the resource; returns parsed JSON or a status dict. The key is in params only (never logged)."""
    url = f"{DATA_GOV_IN_BASE_URL}/{MANDI_RESOURCE_ID}"
    query = {"api-key": DATA_GOV_IN_API_KEY, "format": "json", **params}
    try:
        resp = _http_get(url, params=query)
    except httpx.TimeoutException:
        logger.warning("data.gov.in did not answer within %s s (MANDI_TIMEOUT_SECONDS)", MANDI_TIMEOUT_SECONDS)
        return _status("unavailable", "data.gov.in (the government price service) is responding too slowly right "
                                      "now. Please try again in a few minutes.")
    except httpx.HTTPError as exc:
        logger.warning("data.gov.in request failed: %s", type(exc).__name__)
        return _status("unavailable", "The mandi price service could not be reached. Please try again later.")
    if resp.status_code == 429:
        return _status("rate_limited", "The mandi price service is busy (rate limit). Please try again later.")
    if resp.status_code in (401, 403):
        logger.warning("data.gov.in rejected the API key or resource (HTTP %s)", resp.status_code)
        return _status("unavailable", "The mandi price service rejected AgriMind's API key or dataset id.")
    if resp.status_code != 200:
        logger.warning("data.gov.in returned HTTP %s", resp.status_code)
        return _status("unavailable", "The mandi price service returned an error. Please try again later.")
    try:
        data = resp.json()
    except ValueError:
        data = None
    if not isinstance(data, dict) or str(data.get("status", "ok")).lower() == "error" \
            or not isinstance(data.get("records"), list):
        logger.warning("data.gov.in response had an unexpected shape or an error status")
        return _status("unavailable", "The mandi price service returned data in an unexpected format.")
    return data


def _schema() -> Any:
    cached = _schema_cache.get(MANDI_RESOURCE_ID)
    if cached is not None:
        return cached
    data = _fetch({"limit": 1})
    if "records" not in data:
        return data  # status dict
    mapping = map_fields(data.get("field"))
    missing = [name for name in ("commodity", "modal_price") if name not in mapping]
    if missing:
        logger.warning("data.gov.in dataset lacks expected fields: %s", missing)
        return _status("unavailable", "The configured data.gov.in dataset is not a mandi price dataset.")
    _schema_cache.set(MANDI_RESOURCE_ID, mapping)
    return mapping


# ─── Public API ───────────────────────────────────────────────────────────────

def get_prices(commodity: str, state: Optional[str] = None, district: Optional[str] = None,
               market: Optional[str] = None) -> Dict[str, Any]:
    """Latest reported prices for a commodity, optionally narrowed to a state, district or market."""
    if not is_configured():
        return _status("not_configured", "Live mandi prices are not set up (no data.gov.in API key). "
                                         "See agmarknet.gov.in or enam.gov.in for today's prices.")
    try:
        filters = {"commodity": normalise_text(commodity, commodity=True), "state": normalise_text(state),
                   "district": normalise_text(district), "market": normalise_text(market)}
    except ValueError as exc:
        return _status("invalid_input", str(exc))
    if not filters["commodity"]:
        return _status("invalid_input", "A commodity name is required, e.g. Onion or Wheat.")

    key = tuple(filters[name] or "" for name in FILTERABLE)
    cached = _result_cache.get(key)
    if cached is not None:
        return {**cached, "cached": True}

    mapping = _schema()
    if "status" in mapping:
        return mapping
    params: Dict[str, Any] = {"limit": MAX_RECORDS}
    for name in FILTERABLE:
        if filters[name]:
            if name not in mapping:
                return _status("unavailable", f"The configured dataset cannot be filtered by {name}.")
            params[f"filters[{mapping[name]}]"] = filters[name]
    data = _fetch(params)
    if "records" not in data:
        return data

    truncated = len(data["records"]) >= MAX_RECORDS
    records = [r for r in (_record(raw, mapping) for raw in data["records"] if isinstance(raw, dict)) if r]
    if not records:
        where = ", ".join(v for v in (filters["market"], filters["district"], filters["state"]) if v)
        return {
            **_status("no_data", f"No recent prices were reported for {filters['commodity']}"
                                 f"{' in ' + where if where else ''}. Try a nearby district or the exact "
                                 "Agmarknet name (e.g. 'Paddy(Dhan)(Common)')."),
            "filters": filters,
        }
    records.sort(key=lambda r: (r["arrival_date"] or "", r["modal_price"]), reverse=True)
    latest = records[0]["arrival_date"]
    latest_records = [r for r in records if r["arrival_date"] == latest] if latest else records
    all_modal = sorted(r["modal_price"] for r in latest_records)
    median = _median(all_modal)
    # Agmarknet contains data-entry errors (live example: onion reported at ₹7/quintal in Maharashtra).
    # With 3+ reports, a modal price more than OUTLIER_FACTOR below or above the median is kept in the list
    # but flagged and left out of the headline range, and a note says so.
    suspect = []
    if len(all_modal) >= 3 and median > 0:
        for r in records:
            if r["arrival_date"] == latest and not (median / OUTLIER_FACTOR <= r["modal_price"] <= median * OUTLIER_FACTOR):
                r["suspect"] = True
                suspect.append(r)
    modal_prices = sorted(r["modal_price"] for r in latest_records if not r.get("suspect")) or all_modal
    result = {
        "status": "ok",
        "source": SOURCE,
        "unit": UNIT,
        "filters": filters,
        "latest_arrival_date": latest,
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "summary": {
            "markets_reporting": len({(r["market"], r["district"]) for r in latest_records}),
            "lowest_modal_price": modal_prices[0],
            "highest_modal_price": modal_prices[-1],
            "median_modal_price": median,
            "reports_left_out": len(suspect),
        },
        "records": records[:50],
        "notes": ["Prices are as reported by APMC markets to Agmarknet and can lag by a day or more."]
        + ([f"Only the first {MAX_RECORDS} reports were read; narrow by state or district for a complete "
            "picture."] if truncated else [])
        + ([f"{len(suspect)} report(s) look like data-entry errors (more than {OUTLIER_FACTOR}x away from the "
            f"median, e.g. ₹{suspect[0]['modal_price']:,.0f} at {suspect[0]['market']}) and are left out of the "
            "price range; they are still listed and marked."] if suspect else []),
        "cached": False,
    }
    _result_cache.set(key, result)
    return result
