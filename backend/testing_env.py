"""
AgriMind AI — Test Environment Isolation
Import this module in every test file BEFORE any `app.*` import:

    import testing_env  # noqa: F401  (must precede app imports)

It redirects the app to throwaway storage under backend/.test_runtime/ so that tests never
write to the real backend/agrimind.db or backend/uploads/, and it blanks the LLM API keys so
no test can make a live (possibly billed) provider call. pytest also imports it through
conftest.py, which additionally verifies the isolation before any test runs.

Each test process gets its own folder (backend/.test_runtime/run-<pid>/), so every run starts
from an empty database (tests register the users they need) and parallel runs don't collide.
Folders older than 12 hours are removed at the start of a later run.
"""

import os
import shutil
import sys
import time
from pathlib import Path

# ─── Paths ────────────────────────────────────────────────────────────────────
BACKEND_DIR = Path(__file__).resolve().parent
RUNTIME_ROOT = BACKEND_DIR / ".test_runtime"
# One folder per test process, so parallel test runs never share or wipe each other's DB.
RUNTIME_DIR = RUNTIME_ROOT / f"run-{os.getpid()}"
TEST_DB_PATH = RUNTIME_DIR / "test_agrimind.db"
TEST_UPLOAD_DIR = RUNTIME_DIR / "uploads"
PROTECTED_DB_PATH = (BACKEND_DIR / "agrimind.db").resolve()
PROTECTED_UPLOAD_DIR = (BACKEND_DIR / "uploads").resolve()
TEST_DATABASE_URL = f"sqlite:///{TEST_DB_PATH.as_posix()}"

# ─── Guard: must run before the app reads its configuration ──────────────────
if "app.config" in sys.modules:
    raise RuntimeError(
        "testing_env was imported after app.config: the app has already bound to the real "
        "database. Move `import testing_env` above every `app` import in the test file."
    )

# ─── Fresh throwaway storage for this process ────────────────────────────────
# Remove folders left by earlier runs, but only once they are clearly stale. A parallel run's
# folder must never be touched: its SQLite file is locked, but its uploads/ folder is not, and
# deleting it breaks that run's disease-upload tests.
STALE_AFTER_SECONDS = 12 * 3600
if RUNTIME_ROOT.exists():
    now = time.time()
    for stale in RUNTIME_ROOT.iterdir():
        if stale == RUNTIME_DIR:
            continue
        try:
            if now - stale.stat().st_mtime < STALE_AFTER_SECONDS:
                continue
        except OSError:
            continue
        if stale.is_dir():
            shutil.rmtree(stale, ignore_errors=True)
        else:
            try:
                stale.unlink()
            except OSError:
                pass
if RUNTIME_DIR.exists():  # only if this PID was reused after an earlier run
    shutil.rmtree(RUNTIME_DIR)
TEST_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# ─── Environment overrides read by app/config.py ─────────────────────────────
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["UPLOAD_DIR"] = str(TEST_UPLOAD_DIR)
os.environ["GROQ_API_KEY"] = ""
os.environ["GEMINI_API_KEY"] = ""
os.environ["OPENAI_API_KEY"] = ""
# Live data: no mandi key, and an unresolvable weather host, so an unmocked call fails fast instead of
# reaching a real service.
os.environ["DATA_GOV_IN_API_KEY"] = ""
os.environ["OPEN_METEO_BASE_URL"] = "https://open-meteo.invalid/v1/forecast"
# Document library: an empty throwaway folder, so tests never depend on (or see) the user's real index.
# Tests that need a library build their own in tmp_path with a fake embedder.
os.environ["KNOWLEDGE_DOCS_DIR"] = str(RUNTIME_DIR / "knowledge")
os.environ["KNOWLEDGE_INDEX_DIR"] = str(RUNTIME_DIR / "knowledge_index")
# The whole suite signs in from one TestClient address, so the production limits would trip. The
# limiter itself is tested with low limits in test_security.py.
for _limit in ("RATE_LIMIT_LOGIN", "RATE_LIMIT_LOGIN_IP", "RATE_LIMIT_REGISTER", "RATE_LIMIT_CHAT", "RATE_LIMIT_DISEASE",
               "RATE_LIMIT_LIVE_DATA", "RATE_LIMIT_TRANSLATE"):
    os.environ[_limit] = "100000/60"


TEST_FARMER = {
    "email": "farmer_test@agrimind.ai",
    "password": "strongpassword123",
    "full_name": "Ramesh Kumar Patil",
    "phone": "+919876543210",
    "role": "farmer",
    "language_pref": "mr",
}


def ensure_test_farmer(client) -> None:
    """Register the shared test farmer in the throwaway DB (201), or accept that it exists (409)."""
    res = client.post("/api/v1/auth/register", json=TEST_FARMER)
    if res.status_code not in (201, 409):
        raise RuntimeError(f"Could not register the test farmer: {res.status_code} {res.text}")


def verify_isolation() -> None:
    """Raise if the imported app is bound to the real database or upload folder."""
    from app import config
    from app.database import engine

    db_file = engine.url.database
    if not db_file or Path(db_file).resolve() == PROTECTED_DB_PATH:
        raise RuntimeError(f"Tests are bound to the real database ({db_file}); refusing to run.")
    if Path(config.UPLOAD_DIR).resolve() == PROTECTED_UPLOAD_DIR:
        raise RuntimeError("Tests are bound to the real uploads/ folder; refusing to run.")
    if config.GROQ_API_KEY or config.GEMINI_API_KEY or config.OPENAI_API_KEY:
        raise RuntimeError("An LLM API key is set inside the test process; refusing to run.")
    if config.DATA_GOV_IN_API_KEY or not config.OPEN_METEO_BASE_URL.startswith("https://open-meteo.invalid"):
        raise RuntimeError("Live weather/mandi services are reachable from the test process; refusing to run.")
    if Path(config.KNOWLEDGE_INDEX_DIR).resolve() == (BACKEND_DIR / "data" / "knowledge_index").resolve():
        raise RuntimeError("Tests are bound to the real knowledge index; refusing to run.")


def auth_headers(client) -> dict:
    """Sign in as the shared test farmer (registering it if needed) and return Bearer headers."""
    from app.database import init_db  # imported here: this module must load before any app module

    init_db()  # idempotent; a TestClient used without `with` never runs the startup that creates tables
    ensure_test_farmer(client)
    res = client.post("/api/v1/auth/login", json={"email": TEST_FARMER["email"], "password": TEST_FARMER["password"]})
    if res.status_code != 200:
        raise RuntimeError(f"Could not sign in the test farmer: {res.status_code} {res.text}")
    return {"Authorization": f"Bearer {res.json()['access_token']}"}
