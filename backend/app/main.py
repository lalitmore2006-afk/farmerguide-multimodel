"""
AgriMind AI — Main Application Entry Point
FastAPI application with CORS, routers, and startup initialization.
"""

import math
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import (
    API_V1_PREFIX, PROJECT_NAME, PROJECT_VERSION,
    PROJECT_DESCRIPTION, CORS_ORIGINS, UPLOAD_DIR
)
from app.database import init_db
from app.ml.llm_provider import llm_service
from app.routers import (
    auth_router, farm_router, chat_router,
    disease_router, crop_router, treatment_router, growth_guide_router,
    soil_advisory_router
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    # ─── Startup ──────────────────────────────────────────────────────────
    print(f"\n🌱 {PROJECT_NAME} v{PROJECT_VERSION} starting up...")
    init_db()
    print("✅ Database initialized")
    llm_status = llm_service.get_status()  # names, models and key state only; never keys
    print(f"🤖 LLM provider order: {', '.join(llm_status['order']) or 'none'}")
    key_text = {"ok": "yes", "missing": "no (no key)", "placeholder": "no (placeholder value)"}
    for position, p in enumerate(llm_status["providers"], start=1):
        tier = "PAID API" if p["paid"] else "free tier"
        print(f"   {position}. {p['display_name']} ({p['model']}, {tier}) — configured: "
              f"{key_text.get(p['key_state'], 'no')}")
    if llm_status["unknown_names"]:
        print(f"⚠️ LLM_PROVIDER_ORDER: unknown provider name(s) ignored: {', '.join(llm_status['unknown_names'])} "
              f"(known: {', '.join(llm_status['known_names'])})")
    if llm_status["ignored_legacy_settings"]:
        print(f"ℹ️ {' and '.join(llm_status['ignored_legacy_settings'])} no longer used; "
              "LLM_PROVIDER_ORDER sets the providers (default: groq,gemini)")
    if not any(p["configured"] for p in llm_status["providers"]):
        print("⚠️ No LLM API key configured: the chatbot will use fixed specialist answers. "
              "Start uvicorn with --env-file .env")
    print(f"📡 API docs at: http://localhost:8000/docs")
    print(f"🚀 Server ready!\n")
    yield
    # ─── Shutdown ─────────────────────────────────────────────────────────
    print(f"\n🛑 {PROJECT_NAME} shutting down...\n")


# ─── Create Application ──────────────────────────────────────────────────────
app = FastAPI(
    title=PROJECT_NAME,
    version=PROJECT_VERSION,
    description=PROJECT_DESCRIPTION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ─── CORS Middleware ──────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Validation Errors (422) ─────────────────────────────────────────────────
def _json_safe(value):
    """Non-finite floats as the JSON words a client sends ("Infinity", "-Infinity", "NaN"), recursively."""
    if isinstance(value, float) and not math.isfinite(value):
        return "NaN" if math.isnan(value) else ("Infinity" if value > 0 else "-Infinity")
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    return value


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """
    FastAPI's standard 422 body, {"detail": [{type, loc, msg, input, ctx}]}, with non-finite numbers in
    the echoed input/ctx turned into strings. The JSON parser accepts Infinity and NaN, but a JSON
    response cannot contain them, so FastAPI's default handler failed with a 500 instead of the 422.
    """
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": _json_safe(jsonable_encoder(exc.errors()))},
    )


# ─── Static Files (uploaded images) ──────────────────────────────────────────
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

# ─── Register Routers ────────────────────────────────────────────────────────
app.include_router(auth_router, prefix=API_V1_PREFIX)
app.include_router(farm_router, prefix=API_V1_PREFIX)
app.include_router(chat_router, prefix=API_V1_PREFIX)
app.include_router(disease_router, prefix=API_V1_PREFIX)
app.include_router(crop_router, prefix=API_V1_PREFIX)
app.include_router(treatment_router, prefix=API_V1_PREFIX)
app.include_router(growth_guide_router, prefix=API_V1_PREFIX)
app.include_router(soil_advisory_router, prefix=API_V1_PREFIX)


# ─── Health Check ─────────────────────────────────────────────────────────────
@app.get("/", tags=["Health"])
def root():
    return {
        "name": PROJECT_NAME,
        "version": PROJECT_VERSION,
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy"}
