"""Phase 7: the chat uses the farm selected in the UI (optional `farm_id`), scoped to its owner. No network, no LLM."""
import testing_env  # must precede any app import

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from app.ml.orchestrator.thinking_engine import orchestrator
from app.models import ChatSession

client = TestClient(app)


def _user(email):
    testing_env.auth_headers(client)  # creates the tables
    res = client.post("/api/v1/auth/register", json={"email": email, "password": "password-123", "full_name": "Farm Test"})
    assert res.status_code == 201, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def _farm(h, **fields):
    res = client.post("/api/v1/farms/", json={"name": "Farm", **fields}, headers=h)
    assert res.status_code in (200, 201), res.text
    return res.json()["id"]


def _send(h, **body):
    seen = {}
    real = orchestrator.process_query

    def spy(*args, **kwargs):
        seen.update(kwargs)
        return real(*args, **kwargs)

    with patch("app.routers.chat.orchestrator.process_query", side_effect=spy):
        res = client.post("/api/v1/chat/message", json={"content": "Which crop for black soil?", **body}, headers=h)
    return res, seen


def test_selected_farm_is_used_for_context_and_location():
    h = _user("farm-select@example.com")
    _farm(h, soil_type="Red", area_acres=1.0, location_lat=18.52, location_lng=73.86, state="Maharashtra")
    second = _farm(h, soil_type="Black", area_acres=7.5, location_lat=21.15, location_lng=79.09, state="Maharashtra",
                   district="Nagpur")
    res, seen = _send(h, farm_id=second)
    assert res.status_code == 200, res.text
    assert seen["user_farm"]["soil_type"] == "Black" and seen["user_farm"]["area_acres"] == 7.5
    assert seen["farm_location"] == {"lat": 21.15, "lng": 79.09, "state": "Maharashtra", "district": "Nagpur"}


def test_selected_farm_without_location_never_borrows_another_farms_coordinates():
    h = _user("farm-noloc@example.com")
    _farm(h, location_lat=18.52, location_lng=73.86, state="Maharashtra")
    bare = _farm(h, state="Gujarat")
    res, seen = _send(h, farm_id=bare)
    assert res.status_code == 200, res.text
    assert seen["farm_location"] == {"state": "Gujarat"}


def test_another_users_farm_is_404_and_nothing_is_saved():
    owner = _user("farm-owner@example.com")
    foreign = _farm(owner, soil_type="Black")
    h = _user("farm-intruder@example.com")
    with SessionLocal() as db:
        before = db.query(ChatSession).count()
    res, seen = _send(h, farm_id=foreign)
    assert res.status_code == 404 and res.json()["detail"] == "Farm not found"
    assert seen == {}
    with SessionLocal() as db:
        assert db.query(ChatSession).count() == before


@pytest.mark.parametrize("farm_id", ["x" * 37])
def test_farm_id_is_bounded(farm_id):
    h = _user(f"farm-bound-{len(farm_id)}@example.com")
    res, _ = _send(h, farm_id=farm_id)
    assert res.status_code == 422


def test_without_farm_id_the_first_farm_is_used_as_before():
    h = _user("farm-default@example.com")
    _farm(h, soil_type="Red")
    _farm(h, soil_type="Black")
    res, seen = _send(h)
    assert res.status_code == 200, res.text
    assert seen["user_farm"]["soil_type"] == "Red"
