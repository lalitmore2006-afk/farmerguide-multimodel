"""
AgriMind AI — Main Application Entry Point
FastAPI application with CORS, routers, and startup initialization.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import (
    API_V1_PREFIX, PROJECT_NAME, PROJECT_VERSION,
    PROJECT_DESCRIPTION, CORS_ORIGINS, UPLOAD_DIR
)
from app.database import init_db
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
