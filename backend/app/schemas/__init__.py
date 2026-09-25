"""
AgriMind AI — Pydantic Schemas
Request/Response models for API validation and serialization.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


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

class FarmCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    address: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    area_acres: Optional[float] = None
    soil_type: Optional[str] = None
    soil_ph: Optional[float] = Field(None, ge=0, le=14)
    nitrogen: Optional[float] = None
    phosphorus: Optional[float] = None
    potassium: Optional[float] = None
    organic_carbon: Optional[float] = None
    water_source: Optional[str] = None
    irrigation_type: Optional[str] = None


class FarmUpdate(FarmCreate):
    name: Optional[str] = None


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
    crop_name: str
    variety: Optional[str] = None
    sowing_date: Optional[datetime] = None
    expected_harvest_date: Optional[datetime] = None
    growth_stage: Optional[str] = None
    area_acres: Optional[float] = None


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
    content: str = Field(..., min_length=1)
    message_type: str = Field(default="text", pattern=r"^(text|image|voice)$")
    image_url: Optional[str] = None
    session_id: Optional[str] = None  # None = create new session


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
