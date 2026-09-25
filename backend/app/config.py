"""
AgriMind AI — Application Configuration
Centralized settings using environment variables with sensible defaults.
"""

import os
from pathlib import Path

# ─── Base Paths ───────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent
DATA_DIR = BASE_DIR / "data"
TRAINED_MODELS_DIR = BASE_DIR / "trained_models"
UPLOAD_DIR = BASE_DIR / "uploads"

# Create directories if they don't exist
for d in [DATA_DIR, TRAINED_MODELS_DIR, UPLOAD_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# ─── Database ─────────────────────────────────────────────────────────────────
# SQLite for local dev; swap to PostgreSQL connection string for production
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{BASE_DIR / 'agrimind.db'}"
)

# ─── JWT Authentication ──────────────────────────────────────────────────────
SECRET_KEY = os.getenv("SECRET_KEY", "agrimind-ai-dev-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))  # 24 hours

# ─── API Settings ─────────────────────────────────────────────────────────────
API_V1_PREFIX = "/api/v1"
PROJECT_NAME = "AgriMind AI"
PROJECT_VERSION = "1.0.0"
PROJECT_DESCRIPTION = (
    "A Unified Multi-Model AI Advisory Platform for Farmers — "
    "combining disease detection, crop & pesticide intelligence, "
    "market price tracking, and a conversational orchestrator."
)

# ─── CORS (Frontend URLs) ────────────────────────────────────────────────────
CORS_ORIGINS = [
    "http://localhost:5173",  # Vite dev server
    "http://localhost:3000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:3000",
]

# ─── ML Model Settings ───────────────────────────────────────────────────────
DISEASE_MODEL_PATH = TRAINED_MODELS_DIR / "disease_detection"
CROP_MODEL_PATH = TRAINED_MODELS_DIR / "crop_recommendation"
FERTILIZER_MODEL_PATH = TRAINED_MODELS_DIR / "fertilizer_advisory"
YIELD_MODEL_PATH = TRAINED_MODELS_DIR / "yield_prediction"
PRICE_MODEL_PATH = TRAINED_MODELS_DIR / "price_forecasting"

# Confidence threshold — below this, escalate to human expert
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.70"))

# ─── Weather API ──────────────────────────────────────────────────────────────
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY", "")
WEATHER_API_BASE_URL = "https://api.openweathermap.org/data/2.5"

# ─── Upload Limits ────────────────────────────────────────────────────────────
MAX_UPLOAD_SIZE_MB = 10
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
