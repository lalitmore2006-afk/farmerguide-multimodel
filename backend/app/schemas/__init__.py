"""
AgriMind AI — Pydantic Schemas
Request/Response models for API validation and serialization.
"""

import re
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.config import ALLOWED_IMAGE_EXTENSIONS

# The only image URL chat accepts: the exact one POST /disease/detect returns, "/uploads/<uuid><ext>"
# (server-generated UUID, extension lower-cased by the upload check against ALLOWED_IMAGE_EXTENSIONS).
UPLOADED_IMAGE_URL_PATTERN = (
    r"^/uploads/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.("
    + "|".join(sorted(re.escape(ext.lstrip(".")) for ext in ALLOWED_IMAGE_EXTENSIONS))
    + r")$"
)


# ─── Auth Schemas ─────────────────────────────────────────────────────────────

# Interface languages offered by the app.
LANGUAGE_PATTERN = r"^(en|hi|mr)$"
# Digits with an optional leading +, spaces or dashes (fits users.phone, String(20)).
PHONE_PATTERN = r"^\+?[0-9][0-9 \-]{5,18}$"
# bcrypt only uses the first 72 bytes of a password; longer ones would silently be truncated.
BCRYPT_MAX_BYTES = 72


def _check_password_bytes(value: str) -> str:
    if len(value.encode("utf-8")) > BCRYPT_MAX_BYTES:
        raise ValueError(f"Password must be at most {BCRYPT_MAX_BYTES} bytes")
    return value


def _blank_to_none(value):
    """Forms send "" for an empty optional field; treat it as not given."""
    if isinstance(value, str) and not value.strip():
        return None
    return value


def _lower_email(value):
    """Emails are case-insensitive in practice; store and look them up in lowercase."""
    return value.strip().lower() if isinstance(value, str) else value


def _check_name(value: str) -> str:
    value = value.strip()
    if len(value) < 2:
        raise ValueError("Name must be at least 2 characters")
    return value


class UserRegister(BaseModel):
    email: EmailStr = Field(..., max_length=255)
    password: str = Field(..., min_length=8, max_length=BCRYPT_MAX_BYTES)
    full_name: str = Field(..., min_length=2, max_length=255)
    phone: Optional[str] = Field(default=None, pattern=PHONE_PATTERN)
    # Admin accounts are never self-registered; an administrator must be created out of band.
    role: str = Field(default="farmer", pattern=r"^(farmer|shop_owner)$")
    language_pref: str = Field(default="en", pattern=LANGUAGE_PATTERN)

    _password_bytes = field_validator("password")(_check_password_bytes)
    _name = field_validator("full_name")(_check_name)
    _phone_blank = field_validator("phone", mode="before")(_blank_to_none)
    _email_lower = field_validator("email", mode="before")(_lower_email)


class UserLogin(BaseModel):
    email: EmailStr = Field(..., max_length=255)
    # Not re-validated for strength (old accounts may predate the rules), only bounded.
    password: str = Field(..., min_length=1, max_length=1024)

    _email_lower = field_validator("email", mode="before")(_lower_email)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserResponse"


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    phone: Optional[str] = None
    role: str
    language_pref: str
    avatar_url: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserUpdate(BaseModel):
    """Partial update: omitted fields stay unchanged. `null` clears phone/avatar_url only."""
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    phone: Optional[str] = Field(default=None, pattern=PHONE_PATTERN)
    language_pref: Optional[str] = Field(default=None, pattern=LANGUAGE_PATTERN)
    avatar_url: Optional[str] = Field(default=None, max_length=500, pattern=r"^https://")

    # An emptied phone/avatar field clears the value instead of failing the pattern.
    _blank_optional = field_validator("phone", "avatar_url", mode="before")(_blank_to_none)

    @field_validator("full_name", "language_pref")
    @classmethod
    def _not_null(cls, value, info):
        # Required columns: an explicit null would fail at the database (a 500) instead of here.
        if value is None:
            raise ValueError(f"{info.field_name} cannot be null")
        return _check_name(value) if info.field_name == "full_name" else value


# ─── Farm Schemas ─────────────────────────────────────────────────────────────
# Text limits match the String(n) column sizes in app/models (SQLite does not enforce them);
# address is a Text column, capped here. Numbers must be finite: an Infinity (accepted by the
# JSON parser) would be stored and then break every response that returns the farm.

class FarmCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    location_lat: Optional[float] = Field(None, ge=-90, le=90)
    location_lng: Optional[float] = Field(None, ge=-180, le=180)
    address: Optional[str] = Field(None, max_length=500)
    district: Optional[str] = Field(None, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    area_acres: Optional[float] = Field(None, ge=0, allow_inf_nan=False)
    soil_type: Optional[str] = Field(None, max_length=50)
    soil_ph: Optional[float] = Field(None, ge=0, le=14)
    nitrogen: Optional[float] = Field(None, ge=0, allow_inf_nan=False)
    phosphorus: Optional[float] = Field(None, ge=0, allow_inf_nan=False)
    potassium: Optional[float] = Field(None, ge=0, allow_inf_nan=False)
    organic_carbon: Optional[float] = Field(None, ge=0, allow_inf_nan=False)
    water_source: Optional[str] = Field(None, max_length=50)
    irrigation_type: Optional[str] = Field(None, max_length=50)


class FarmUpdate(FarmCreate):
    # Partial update: the router applies only the fields sent (exclude_unset), so null clears a
    # nullable field. name is a required column, so an explicit null is a 422 here rather than a
    # NOT NULL failure (500) at commit; leave name out to keep it.
    name: Optional[str] = Field(None, min_length=1, max_length=255)

    @field_validator("name")
    @classmethod
    def _name_not_null(cls, value: Optional[str]) -> str:
        if value is None:
            raise ValueError("name cannot be null; leave it out to keep the current name")
        return value


class FarmResponse(BaseModel):
    id: str
    owner_id: str
    name: str
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    address: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    area_acres: Optional[float] = None
    soil_type: Optional[str] = None
    soil_ph: Optional[float] = None
    nitrogen: Optional[float] = None
    phosphorus: Optional[float] = None
    potassium: Optional[float] = None
    organic_carbon: Optional[float] = None
    water_source: Optional[str] = None
    irrigation_type: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ─── Farm Crop Schemas ────────────────────────────────────────────────────────

class FarmCropCreate(BaseModel):
    crop_name: str = Field(..., min_length=1, max_length=100)
    variety: Optional[str] = Field(None, max_length=100)
    sowing_date: Optional[datetime] = None
    expected_harvest_date: Optional[datetime] = None
    growth_stage: Optional[str] = Field(None, max_length=50)
    area_acres: Optional[float] = Field(None, ge=0, allow_inf_nan=False)


class FarmCropResponse(BaseModel):
    id: str
    farm_id: str
    crop_name: str
    variety: Optional[str] = None
    sowing_date: Optional[datetime] = None
    expected_harvest_date: Optional[datetime] = None
    growth_stage: Optional[str] = None
    area_acres: Optional[float] = None
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Disease Detection Schemas ────────────────────────────────────────────────

class DiseaseDetectionResponse(BaseModel):
    crop: str
    disease: str
    confidence: float
    is_healthy: bool
    description: str
    treatment: Optional[str] = None
    pesticide: Optional[str] = None
    dosage: Optional[str] = None
    precautions: Optional[str] = None
    needs_expert_review: bool = False


class DiseaseScanResponse(BaseModel):
    id: str
    user_id: str
    image_path: str
    crop_detected: Optional[str] = None
    disease_detected: Optional[str] = None
    confidence: Optional[float] = None
    is_healthy: Optional[bool] = None
    treatment_recommended: Optional[str] = None
    feedback_helpful: Optional[bool] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ─── Crop Recommendation Schemas ─────────────────────────────────────────────

class CropRecommendationRequest(BaseModel):
    nitrogen: float = Field(..., ge=0, le=200)
    phosphorus: float = Field(..., ge=0, le=200)
    potassium: float = Field(..., ge=0, le=200)
    temperature: float = Field(..., ge=-10, le=60)
    humidity: float = Field(..., ge=0, le=100)
    ph: float = Field(..., ge=0, le=14)
    rainfall: float = Field(..., ge=0, le=5000)


class CropRecommendationItem(BaseModel):
    crop: str
    confidence: float
    suitability_score: float
    season: Optional[str] = None


class CropRecommendationResponse(BaseModel):
    recommendations: list[CropRecommendationItem]
    input_summary: dict


# ─── Chat Schemas ─────────────────────────────────────────────────────────────

class ChatMessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=4000)
    message_type: str = Field(default="text", pattern=r"^(text|image|voice)$")
    # Stored verbatim, matched against DiseaseScan.image_path and rendered as <img src>, so only the
    # exact URL /disease/detect returned is accepted (500 = the chat_messages.image_url column).
    image_url: Optional[str] = Field(None, max_length=500, pattern=UPLOADED_IMAGE_URL_PATTERN)
    session_id: Optional[str] = Field(None, max_length=36)  # a 36-char UUID; None = create new session
    # The farm selected in the UI (must belong to the caller); None = the user's first farm.
    farm_id: Optional[str] = Field(None, max_length=36)


class ChatMessageResponse(BaseModel):
    id: str
    session_id: str
    role: str
    content: str
    message_type: str
    image_url: Optional[str] = None
    intent_detected: Optional[str] = None
    models_used: Optional[list] = None
    confidence: Optional[float] = None
    thought_process: Optional[list] = None
    suggested_actions: Optional[list] = None
    latency_ms: Optional[float] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatSessionResponse(BaseModel):
    id: str
    title: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    message_count: int = 0

    model_config = {"from_attributes": True}


# ─── Generic Schemas ──────────────────────────────────────────────────────────

class MessageResponse(BaseModel):
    message: str
    success: bool = True


class PaginatedResponse(BaseModel):
    items: list
    total: int
    page: int
    per_page: int
    total_pages: int


# Resolve forward references
Token.model_rebuild()
