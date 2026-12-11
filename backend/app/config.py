"""
AgriMind AI — Application Configuration
Centralized settings using environment variables with sensible defaults.
"""

import os
import secrets
from pathlib import Path

# ─── Base Paths ───────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent
DATA_DIR = BASE_DIR / "data"
TRAINED_MODELS_DIR = BASE_DIR / "trained_models"
# UPLOAD_DIR can be overridden (the test suite points it at a throwaway folder).
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR") or (BASE_DIR / "uploads")).resolve()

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
# The JWT signing key. The old hardcoded development default is public (it was in this file), so it is
# never used: a missing, known-default or short key is replaced by a random per-process key. Tokens then
# stop working when the server restarts (users sign in again), and startup prints a warning.
_KNOWN_DEFAULT_SECRET_KEYS = {"agrimind-ai-dev-secret-key-change-in-production", "change-me", "changeme", "secret"}
MIN_SECRET_KEY_LENGTH = 32
_configured_secret = (os.getenv("SECRET_KEY") or "").strip()
SECRET_KEY_IS_EPHEMERAL = (
    len(_configured_secret) < MIN_SECRET_KEY_LENGTH
    or _configured_secret.lower() in _KNOWN_DEFAULT_SECRET_KEYS
    or _configured_secret.lower().startswith(("your_", "your-", "<"))
)
SECRET_KEY = secrets.token_urlsafe(48) if SECRET_KEY_IS_EPHEMERAL else _configured_secret
del _configured_secret
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))  # 24 hours

# ─── Rate Limits (per process, in memory) ────────────────────────────────────
# "<count>/<seconds>". Keys: client IP for sign-in/registration, user id for the expensive endpoints.
def _rate(name: str, default: str) -> tuple[int, int]:
    raw = os.getenv(name, default)
    try:
        count, seconds = (int(part) for part in raw.split("/", 1))
        if count > 0 and seconds > 0:
            return count, seconds
    except ValueError:
        pass
    print(f"⚠️ Invalid {name}={raw!r} (expected <count>/<seconds>); using {default}")
    count, seconds = (int(part) for part in default.split("/", 1))
    return count, seconds


RATE_LIMIT_LOGIN = _rate("RATE_LIMIT_LOGIN", "10/300")          # per IP + email
RATE_LIMIT_LOGIN_IP = _rate("RATE_LIMIT_LOGIN_IP", "50/300")     # per IP, any email
RATE_LIMIT_REGISTER = _rate("RATE_LIMIT_REGISTER", "10/3600")    # per IP
RATE_LIMIT_CHAT = _rate("RATE_LIMIT_CHAT", "20/60")              # per user (LLM quota)
RATE_LIMIT_DISEASE = _rate("RATE_LIMIT_DISEASE", "30/60")        # per user (ViT inference)
RATE_LIMIT_LIVE_DATA = _rate("RATE_LIMIT_LIVE_DATA", "30/60")    # per user (weather, mandi prices)
RATE_LIMIT_TRANSLATE = _rate("RATE_LIMIT_TRANSLATE", "30/60")    # per user (page text translation, LLM quota)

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

# ─── Live Data: Weather (Open-Meteo) & Mandi Prices (data.gov.in) ────────────
def _https_url(name: str, default: str) -> str:
    value = (os.getenv(name) or default).strip().rstrip("/")
    if not value.startswith("https://"):
        print(f"⚠️ {name} must be an https:// URL; using {default}")
        return default
    return value


# Open-Meteo: free for non-commercial use, no key, CC BY 4.0 (attribution shown in the UI).
OPEN_METEO_BASE_URL = _https_url("OPEN_METEO_BASE_URL", "https://api.open-meteo.com/v1/forecast")
WEATHER_FORECAST_DAYS = min(max(int(os.getenv("WEATHER_FORECAST_DAYS", "7")), 1), 16)
WEATHER_CACHE_SECONDS = int(os.getenv("WEATHER_CACHE_SECONDS", "1800"))

# Agmarknet daily mandi prices through India's Open Government Data platform (free key from
# data.gov.in, GODL-India licence). The resource id is the dataset's id on its data.gov.in API page.
DATA_GOV_IN_API_KEY = (os.getenv("DATA_GOV_IN_API_KEY") or "").strip()
DATA_GOV_IN_BASE_URL = _https_url("DATA_GOV_IN_BASE_URL", "https://api.data.gov.in/resource")
MANDI_RESOURCE_ID = (os.getenv("MANDI_RESOURCE_ID") or "9ef84268-d588-465a-a308-a864a43d0070").strip()
MANDI_CACHE_SECONDS = int(os.getenv("MANDI_CACHE_SECONDS", "1800"))

LIVE_DATA_TIMEOUT_SECONDS = min(max(float(os.getenv("LIVE_DATA_TIMEOUT_SECONDS", "10")), 1.0), 30.0)
# data.gov.in has its own, more generous limit: large filtered queries on a government service can be
# slow. (The first timeouts seen on 2026-12-09 were really its firewall holding httpx's default user
# agent; see USER_AGENT in app/integrations/__init__.py.)
MANDI_TIMEOUT_SECONDS = min(max(float(os.getenv("MANDI_TIMEOUT_SECONDS", "30")), 1.0), 60.0)

# ─── Document Library (RAG) ──────────────────────────────────────────────────
# Documents and their provenance (sources.json) live in KNOWLEDGE_DOCS_DIR; ml_training/build_knowledge_index.py
# writes the index to KNOWLEDGE_INDEX_DIR. The embedding model must be an E5-family model (it uses the
# "query: "/"passage: " prefixes); an index built with a different model is refused, never mixed.
KNOWLEDGE_DOCS_DIR = Path(os.getenv("KNOWLEDGE_DOCS_DIR") or (DATA_DIR / "knowledge")).resolve()
KNOWLEDGE_INDEX_DIR = Path(os.getenv("KNOWLEDGE_INDEX_DIR") or (DATA_DIR / "knowledge_index")).resolve()
RAG_EMBEDDING_MODEL = (os.getenv("RAG_EMBEDDING_MODEL") or "intfloat/multilingual-e5-small").strip()
RAG_TOP_K = min(max(int(os.getenv("RAG_TOP_K") or "5"), 1), 10)
# Passages whose cosine similarity to the question is below this are never returned (E5 cosines are
# compressed). Measured 2026-12-10 on the 15-document, 5,051-passage library (project_status.md §10):
# relevant English and agent-style questions 0.856+, 32 off-topic probes up to 0.858 (2 of them 0.85 or
# more). The threshold is a filter, not a relevance guarantee. Re-tune with ml_training/eval_knowledge_base.py
# whenever the library changes: a larger library raises the best off-topic score.
RAG_MIN_SCORE = min(max(float(os.getenv("RAG_MIN_SCORE") or "0.85"), 0.0), 1.0)

# ─── Upload Limits ────────────────────────────────────────────────────────────
MAX_UPLOAD_SIZE_MB = 10
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

# ─── LLM Orchestration & Fallback Settings ────────────────────────────────────
# Nothing calls load_dotenv: start uvicorn with `--env-file .env` to supply these.
# LLM_PROVIDER_ORDER: providers tried in turn for each chat answer (comma-separated; empty = default).
# Only providers with a usable API key (not empty, not a template value like "your_api_key") are used.
# groq and gemini are free tiers; openai is a PAID API and is used only when it is listed here.
# Unknown names are ignored (reported at startup). Known names: groq, gemini, openai.
_DEFAULT_LLM_PROVIDER_ORDER = "groq,gemini"
LLM_PROVIDER_ORDER = list(dict.fromkeys(
    name.strip().lower()
    for name in (os.getenv("LLM_PROVIDER_ORDER") or _DEFAULT_LLM_PROVIDER_ORDER).split(",")
    if name.strip()
))
# LLM_PROVIDER and LLM_FALLBACK_ENABLED (the settings before LLM_PROVIDER_ORDER) are no longer read:
# honouring the old template values (gemini only, no fallback) would silently leave Groq unused.
# Their names are kept only so startup can say they are ignored.
LEGACY_LLM_SETTINGS_PRESENT = [name for name in ("LLM_PROVIDER", "LLM_FALLBACK_ENABLED") if os.getenv(name)]

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL") or "openai/gpt-oss-120b"
_groq_base_url = (os.getenv("GROQ_BASE_URL") or "").strip().rstrip("/")
# The key is sent to this URL, so only an https URL is accepted.
GROQ_BASE_URL = _groq_base_url if _groq_base_url.startswith("https://") else "https://api.groq.com/openai/v1"
# reasoning_effort for Groq reasoning models (gpt-oss): low | medium | high. "none" sends no reasoning
# fields at all (for Groq models without reasoning support). Empty or unknown values mean low.
_groq_effort = (os.getenv("GROQ_REASONING_EFFORT") or "low").strip().lower()
GROQ_REASONING_EFFORT = "" if _groq_effort == "none" else (
    _groq_effort if _groq_effort in ("low", "medium", "high") else "low")
# Output cap for Groq (the free plan allows 8K tokens per minute across all requests); the smaller of
# this and LLM_MAX_OUTPUT_TOKENS is sent as max_completion_tokens.
GROQ_MAX_COMPLETION_TOKENS = max(256, int(os.getenv("GROQ_MAX_COMPLETION_TOKENS") or "1024"))

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL") or "gemini-3.8-flash"
# Thinking level sent to gemini-3 models: minimal | low | medium | high. The API default (high) makes every
# agent round slow; the tools supply the facts, so low keeps answers accurate and fast. "none" sends nothing.
_gemini_thinking = (os.getenv("GEMINI_THINKING_LEVEL") or "low").strip().lower()
GEMINI_THINKING_LEVEL = "" if _gemini_thinking == "none" else (
    _gemini_thinking if _gemini_thinking in ("minimal", "low", "medium", "high") else "low")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL") or "gpt-6-luna"
LLM_TIMEOUT_SECONDS = float(os.getenv("LLM_TIMEOUT_SECONDS", "25.0"))
LLM_MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "2"))

# Chat agent limits: tool-calling rounds per provider, total time budget per answer,
# and the output token cap sent to both providers. Clamped to sane minimums.
LLM_AGENT_MAX_TOOL_ROUNDS = max(1, int(os.getenv("LLM_AGENT_MAX_TOOL_ROUNDS", "4")))
LLM_AGENT_TIME_BUDGET_SECONDS = max(1.0, float(os.getenv("LLM_AGENT_TIME_BUDGET_SECONDS", "60")))
LLM_MAX_OUTPUT_TOKENS = max(256, int(os.getenv("LLM_MAX_OUTPUT_TOKENS", "4096")))

