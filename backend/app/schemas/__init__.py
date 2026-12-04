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

class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=255)
    phone: Optional[str] = None
    role: str = Field(default="farmer", pattern=r"^(farmer|shop_owner|admin)$")
    language_pref: str = Field(default="en")


class UserLogin(BaseModel):
    email: EmailStr
    password: str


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
    full_name: Optional[str] = None
    phone: Optional[str] = None
    language_pref: Optional[str] = None
    avatar_url: Optional[str] = None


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
