"""
AgriMind AI — Database Engine & Session Management
Uses SQLAlchemy with async-ready pattern. SQLite for dev, PostgreSQL for prod.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from app.config import DATABASE_URL


# ─── Engine ───────────────────────────────────────────────────────────────────
# For SQLite, we need check_same_thread=False
connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args["check_same_thread"] = False

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    echo=False,  # Set True for SQL debugging
    pool_pre_ping=True,
)

# ─── Session Factory ─────────────────────────────────────────────────────────
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# ─── Base Model Class ────────────────────────────────────────────────────────
class Base(DeclarativeBase):
    pass


# ─── Dependency: get DB session ──────────────────────────────────────────────
def get_db():
    """FastAPI dependency that provides a database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create all tables. Called on application startup."""
    Base.metadata.create_all(bind=engine)
