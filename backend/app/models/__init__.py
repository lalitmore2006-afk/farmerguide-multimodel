"""
AgriMind AI — SQLAlchemy ORM Models
Core database models for users, farms, crops, and related entities.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column, String, Integer, Float, Boolean, Text, DateTime,
    ForeignKey, Enum as SQLEnum, JSON
)
from sqlalchemy.orm import relationship

from app.database import Base


def generate_uuid():
    return str(uuid.uuid4())


def utcnow():
    return datetime.now(timezone.utc)


# ─── User ─────────────────────────────────────────────────────────────────────
class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=generate_uuid)
    email = Column(String(255), unique=True, nullable=False, index=True)
    phone = Column(String(20), unique=True, nullable=True, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="farmer")  # farmer, shop_owner, admin
    language_pref = Column(String(10), default="en")  # en, hi, mr, etc.
    avatar_url = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    # Relationships
    farms = relationship("Farm", back_populates="owner", cascade="all, delete-orphan")
    chat_sessions = relationship("ChatSession", back_populates="user", cascade="all, delete-orphan")
    disease_scans = relationship("DiseaseScan", back_populates="user", cascade="all, delete-orphan")


# ─── Farm ─────────────────────────────────────────────────────────────────────
class Farm(Base):
    __tablename__ = "farms"

    id = Column(String, primary_key=True, default=generate_uuid)
    owner_id = Column(String, ForeignKey("users.id"), nullable=False)
    name = Column(String(255), nullable=False)
    location_lat = Column(Float, nullable=True)
    location_lng = Column(Float, nullable=True)
    address = Column(Text, nullable=True)
    district = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    area_acres = Column(Float, nullable=True)
    soil_type = Column(String(50), nullable=True)
    soil_ph = Column(Float, nullable=True)
    nitrogen = Column(Float, nullable=True)      # N value
    phosphorus = Column(Float, nullable=True)     # P value
    potassium = Column(Float, nullable=True)      # K value
    organic_carbon = Column(Float, nullable=True)
    water_source = Column(String(50), nullable=True)  # well, borewell, canal, rainfed
    irrigation_type = Column(String(50), nullable=True)  # drip, sprinkler, flood, rainfed
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    # Relationships
    owner = relationship("User", back_populates="farms")
    crops = relationship("FarmCrop", back_populates="farm", cascade="all, delete-orphan")


# ─── Farm Crop (current/historical crops on a farm) ──────────────────────────
class FarmCrop(Base):
    __tablename__ = "farm_crops"

    id = Column(String, primary_key=True, default=generate_uuid)
    farm_id = Column(String, ForeignKey("farms.id"), nullable=False)
    crop_name = Column(String(100), nullable=False)
    variety = Column(String(100), nullable=True)
    sowing_date = Column(DateTime, nullable=True)
    expected_harvest_date = Column(DateTime, nullable=True)
    actual_harvest_date = Column(DateTime, nullable=True)
    growth_stage = Column(String(50), nullable=True)  # seedling, vegetative, flowering, fruiting, harvest
    area_acres = Column(Float, nullable=True)
    status = Column(String(20), default="active")  # active, harvested, failed
    yield_quintal = Column(Float, nullable=True)
    created_at = Column(DateTime, default=utcnow)

    # Relationships
    farm = relationship("Farm", back_populates="crops")


# ─── Disease Scan ─────────────────────────────────────────────────────────────
class DiseaseScan(Base):
    __tablename__ = "disease_scans"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    farm_id = Column(String, ForeignKey("farms.id"), nullable=True)
    image_path = Column(String(500), nullable=False)
    crop_detected = Column(String(100), nullable=True)
    disease_detected = Column(String(200), nullable=True)
    confidence = Column(Float, nullable=True)
    is_healthy = Column(Boolean, nullable=True)
    treatment_recommended = Column(Text, nullable=True)
    pesticide_recommended = Column(String(200), nullable=True)
    dosage = Column(String(200), nullable=True)
    feedback_helpful = Column(Boolean, nullable=True)  # farmer feedback
    created_at = Column(DateTime, default=utcnow)

    # Relationships
    user = relationship("User", back_populates="disease_scans")


# ─── Chat Session ─────────────────────────────────────────────────────────────
class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    title = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    # Relationships
    user = relationship("User", back_populates="chat_sessions")
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")


# ─── Chat Message ─────────────────────────────────────────────────────────────
class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(String, primary_key=True, default=generate_uuid)
    session_id = Column(String, ForeignKey("chat_sessions.id"), nullable=False)
    role = Column(String(20), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    message_type = Column(String(20), default="text")  # text, image, voice
    image_url = Column(String(500), nullable=True)
    intent_detected = Column(String(100), nullable=True)
    models_used = Column(JSON, nullable=True)  # list of models called
    confidence = Column(Float, nullable=True)
    created_at = Column(DateTime, default=utcnow)

    # Relationships
    session = relationship("ChatSession", back_populates="messages")


# ─── Crop Knowledge Base ─────────────────────────────────────────────────────
class CropInfo(Base):
    __tablename__ = "crop_info"

    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String(100), unique=True, nullable=False, index=True)
    category = Column(String(50), nullable=True)  # cereal, pulse, vegetable, fruit, oilseed, etc.
    season = Column(String(50), nullable=True)  # kharif, rabi, zaid
    description = Column(Text, nullable=True)
    ideal_soil_type = Column(String(100), nullable=True)
    ideal_ph_min = Column(Float, nullable=True)
    ideal_ph_max = Column(Float, nullable=True)
    ideal_temp_min = Column(Float, nullable=True)
    ideal_temp_max = Column(Float, nullable=True)
    water_requirement = Column(String(50), nullable=True)  # low, medium, high
    growth_duration_days = Column(Integer, nullable=True)
    growth_stages = Column(JSON, nullable=True)  # [{stage, duration, description, precautions}]
    image_url = Column(String(500), nullable=True)


# ─── Pesticide/Treatment Knowledge Base ──────────────────────────────────────
class PesticideInfo(Base):
    __tablename__ = "pesticide_info"

    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String(200), nullable=False, index=True)
    active_ingredient = Column(String(200), nullable=True)
    type = Column(String(50), nullable=True)  # fungicide, insecticide, herbicide
    target_diseases = Column(JSON, nullable=True)  # list of disease names
    target_crops = Column(JSON, nullable=True)  # list of crop names
    dosage = Column(String(200), nullable=True)
    application_method = Column(Text, nullable=True)
    safety_interval_days = Column(Integer, nullable=True)
    precautions = Column(Text, nullable=True)
    is_banned = Column(Boolean, default=False)
    government_approved = Column(Boolean, default=True)


# ─── Market Price Record ─────────────────────────────────────────────────────
class MarketPrice(Base):
    __tablename__ = "market_prices"

    id = Column(String, primary_key=True, default=generate_uuid)
    market_name = Column(String(200), nullable=False, index=True)
    district = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    commodity = Column(String(100), nullable=False, index=True)
    variety = Column(String(100), nullable=True)
    min_price = Column(Float, nullable=True)  # Rs per quintal
    max_price = Column(Float, nullable=True)
    modal_price = Column(Float, nullable=True)  # most common price
    price_date = Column(DateTime, nullable=False, index=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    created_at = Column(DateTime, default=utcnow)
