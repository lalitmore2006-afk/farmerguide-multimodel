"""
AgriMind AI — API hardening regression tests (Phase 2)
Covers the fixes made while enabling ruff:
- 500 responses no longer echo internal exception text (crop, treatment, growth guide, disease).
- An unreadable upload is a 400 and nothing is written to the upload folder.
- The leaf-presence check fails closed.
- Growth schedules: strict ISO dates (422), no silent tomato substitution (404), India-local "today".

Run from backend/: python -m pytest test_api_hardening.py -v
"""

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest
import testing_env
from fastapi.testclient import TestClient
from PIL import Image

from app.config import UPLOAD_DIR
from app.main import app
from app.ml.disease_detection.model import check_foliar_presence
from app.ml.growth_guide import today_in_india

SECRET = "C:\\internal\\path\\secret-token-123"

CROP_REQUEST = {
    "nitrogen": 80.0, "phosphorus": 48.0, "potassium": 40.0,
    "temperature": 24.0, "humidity": 82.0, "ph": 6.5, "rainfall": 235.0,
}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def headers(client):
    testing_env.ensure_test_farmer(client)
    res = client.post("/api/v1/auth/login", json={
        "email": testing_env.TEST_FARMER["email"],
        "password": testing_env.TEST_FARMER["password"],
    })
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


# ─── 500s do not leak internals ───

def test_crop_recommend_500_does_not_leak_exception_text(client, headers):
    with patch("app.routers.crop.crop_recommender.recommend", side_effect=RuntimeError(SECRET)):
        res = client.post("/api/v1/crop/recommend", json=CROP_REQUEST, headers=headers)
    assert res.status_code == 500
    assert SECRET not in res.text
    assert res.json()["detail"] == "Crop recommendation failed. Please try again."


def test_treatment_500_does_not_leak_exception_text(client):
    with patch("app.routers.treatment.treatment_advisor.recommend_treatment", side_effect=RuntimeError(SECRET)):
        res = client.post("/api/v1/treatment/recommend", json={"crop": "tomato", "disease_or_pest": "early blight"})
    assert res.status_code == 500
    assert SECRET not in res.text


def test_growth_schedule_500_does_not_leak_exception_text(client):
    with patch("app.routers.growth_guide.get_growth_schedule", side_effect=RuntimeError(SECRET)):
        res = client.post("/api/v1/growth-guide/schedule", json={"crop": "tomato", "sowing_date": "2026-06-01"})
    assert res.status_code == 500
    assert SECRET not in res.text


def test_disease_inference_500_does_not_leak_and_saves_nothing(client, headers):
    before = set(UPLOAD_DIR.iterdir()) if UPLOAD_DIR.exists() else set()
    with patch("app.routers.disease.detector.predict", side_effect=RuntimeError(SECRET)):
        res = client.post("/api/v1/disease/detect", headers=headers,
                          files={"file": ("leaf.jpg", b"\xff\xd8 not really a jpeg", "image/jpeg")})
    assert res.status_code == 500
    assert SECRET not in res.text
    after = set(UPLOAD_DIR.iterdir()) if UPLOAD_DIR.exists() else set()
    assert after == before


# ─── Uploads ───

def test_unreadable_image_is_400_and_not_saved(client, headers):
    before = set(UPLOAD_DIR.iterdir()) if UPLOAD_DIR.exists() else set()
    res = client.post("/api/v1/disease/detect", headers=headers,
                      files={"file": ("leaf.png", b"this is plain text, not an image", "image/png")})
    assert res.status_code == 400, res.text
    assert "could not be read as an image" in res.json()["detail"]
    after = set(UPLOAD_DIR.iterdir()) if UPLOAD_DIR.exists() else set()
    assert after == before


def test_foliar_check_fails_closed_when_analysis_errors():
    image = Image.new("RGB", (8, 8), (40, 160, 40))
    with patch.object(Image.Image, "convert", side_effect=OSError("decoder broke")):
        assert check_foliar_presence(image) == (False, 0.0)


# ─── Growth schedule ───

def test_growth_schedule_rejects_invalid_date(client):
    res = client.post("/api/v1/growth-guide/schedule", json={"crop": "tomato", "sowing_date": "31/12/2026"})
    assert res.status_code == 422


def test_growth_schedule_unsupported_crop_is_404_not_tomato(client):
    res = client.post("/api/v1/growth-guide/schedule", json={"crop": "wheat", "sowing_date": "2026-06-01"})
    assert res.status_code == 404
    assert "wheat" in res.json()["detail"]
    assert "tomato" in res.json()["detail"]  # lists what is available


def test_growth_schedule_accepts_display_name(client):
    res = client.post("/api/v1/growth-guide/schedule", json={"crop": "Rice (Paddy)", "sowing_date": "2026-06-01"})
    assert res.status_code == 200, res.text
    assert res.json()["crop_name"] == "Rice (Paddy)"


def test_growth_schedule_default_date_is_today_in_india(client):
    res = client.post("/api/v1/growth-guide/schedule", json={"crop": "potato"})
    assert res.status_code == 200, res.text
    assert res.json()["days_elapsed"] == 0


def test_today_in_india_uses_utc_plus_0530():
    # 20:00 UTC is already the next day in India (01:30 IST).
    fake_now = datetime(2026, 12, 4, 20, 0, tzinfo=timezone.utc)

    class FakeDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return fake_now.astimezone(tz)

    with patch("app.ml.growth_guide.database.datetime", FakeDateTime):
        assert today_in_india() == (fake_now + timedelta(hours=5, minutes=30)).date()
        assert today_in_india().isoformat() == "2026-12-05"


# ─── Review follow-ups ───

@pytest.mark.parametrize("crop", ["sweet potato", "price"])
def test_growth_schedule_never_substitutes_by_substring(client, crop):
    res = client.post("/api/v1/growth-guide/schedule", json={"crop": crop, "sowing_date": "2026-06-01"})
    assert res.status_code == 404, res.text


def test_growth_schedule_accepts_alias_like_the_chat_agent(client):
    res = client.post("/api/v1/growth-guide/schedule", json={"crop": "paddy", "sowing_date": "2026-06-01"})
    assert res.status_code == 200, res.text
    assert res.json()["crop_name"] == "Rice (Paddy)"


def test_internal_value_error_in_inference_is_500_not_bad_photo(client, headers):
    with patch("app.routers.disease.detector.predict", side_effect=ValueError(SECRET)):
        res = client.post("/api/v1/disease/detect", headers=headers,
                          files={"file": ("leaf.jpg", b"\xff\xd8 bytes", "image/jpeg")})
    assert res.status_code == 500
    assert SECRET not in res.text
    assert "could not be read" not in res.text
