"""
AgriMind AI — Security regression tests (Phase 3)
Auth on every route, no admin self-registration, private scan images, farm ownership, 422 bodies
without echoed input, profile update validation, rate limiting and the SECRET_KEY policy.

Run from backend/: python -m pytest test_security.py -v
"""

import io
import json
import os
import subprocess
import sys
import uuid
from pathlib import Path
from unittest.mock import patch

import jwt
import pytest
import testing_env
from fastapi import HTTPException
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from app.utils import rate_limit
from app.utils.rate_limit import SlidingWindowLimiter, enforce

BACKEND_DIR = Path(__file__).resolve().parent
PUBLIC_PATHS = {"/", "/health", "/api/v1/auth/register", "/api/v1/auth/login"}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def headers(client):
    return testing_env.auth_headers(client)


def _register(client, **overrides):
    body = {"email": f"user-{uuid.uuid4().hex[:10]}@example.com", "password": "another-pass-123",
            "full_name": "Second Farmer", **overrides}
    res = client.post("/api/v1/auth/register", json=body)
    return res


def _other_user_headers(client):
    res = _register(client)
    assert res.status_code == 201, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def _leaf_jpeg() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), (50, 150, 50)).save(buf, format="JPEG")
    return buf.getvalue()


# ─── Authentication on every route ───

def _api_routes():
    """Every (method, path) in the app's OpenAPI schema (public API, the list /docs shows). Newer FastAPI
    keeps included routers nested in app.routes, so walking app.routes found only '/' and '/health' and
    this test silently ran on nothing. No route sets include_in_schema=False (checked by the guard below)."""
    for path, ops in app.openapi()["paths"].items():
        if path not in PUBLIC_PATHS:
            for method in ops:
                if method.upper() not in {"HEAD", "OPTIONS"}:
                    yield method.upper(), path


def test_route_walk_covers_the_whole_api():
    """Guard: the parametrised auth test below must never again collect an empty or partial route list."""
    import re as _re
    routes = set(_api_routes())
    assert len(routes) >= 30, routes
    for must in [("POST", "/api/v1/chat/message"), ("POST", "/api/v1/disease/detect"), ("GET", "/api/v1/farms/"),
                 ("GET", "/api/v1/market/prices"), ("GET", "/api/v1/weather/forecast")]:
        assert must in routes, must
    hidden = [f for f in Path("app").rglob("*.py") if _re.search(r"include_in_schema\s*=\s*False", f.read_text("utf-8"))]
    assert not hidden, f"routes hidden from OpenAPI are not covered by the auth test: {hidden}"


@pytest.mark.parametrize(("method", "path"), sorted(_api_routes()))
def test_every_non_public_route_requires_a_token(client, method, path):
    concrete = path.replace("{", "").replace("}", "")  # placeholder values; auth runs before lookup
    res = client.request(method, concrete)
    assert res.status_code == 401, f"{method} {path} -> {res.status_code}"
    assert res.headers.get("www-authenticate") == "Bearer"


def test_public_static_uploads_mount_is_gone(client):
    res = client.get("/uploads/anything.jpg")
    assert res.status_code == 404


def test_token_signed_with_the_old_public_default_key_is_rejected(client):
    forged = jwt.encode({"sub": "someone"}, "agrimind-ai-dev-secret-key-change-in-production", algorithm="HS256")
    res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {forged}"})
    assert res.status_code == 401


# ─── Registration and profile ───

def test_admin_cannot_self_register(client):
    res = _register(client, role="admin")
    assert res.status_code == 422


@pytest.mark.parametrize("bad", [
    {"password": "short1"},                 # under 8 characters
    {"password": "é" * 40},                 # 80 bytes: over bcrypt's 72
    {"language_pref": "xx"},
    {"phone": "call me maybe"},
    {"full_name": "   "},
])
def test_register_rejects_invalid_fields(client, bad):
    assert _register(client, **bad).status_code == 422


def test_validation_errors_do_not_echo_submitted_values(client):
    secret_password = "Sup3rSecret!"
    res = client.post("/api/v1/auth/register", json={
        "email": "not-an-email", "password": secret_password, "full_name": "X", "role": "admin",
    })
    assert res.status_code == 422
    assert secret_password not in res.text
    assert all("input" not in err for err in res.json()["detail"])


def test_profile_update_rejects_null_name_and_duplicate_phone(client, headers):
    assert client.patch("/api/v1/auth/me", json={"full_name": None}, headers=headers).status_code == 422
    phone = "+91 98" + str(uuid.uuid4().int)[:8]
    first = _register(client, phone=phone)
    assert first.status_code == 201, first.text
    res = client.patch("/api/v1/auth/me", json={"phone": phone}, headers=headers)
    assert res.status_code == 409


# ─── Private scan images and farm ownership ───

def test_scan_image_is_served_only_to_its_owner(client, headers):
    res = client.post("/api/v1/disease/detect", headers=headers,
                      files={"file": ("leaf.jpg", _leaf_jpeg(), "image/jpeg")})
    assert res.status_code == 200, res.text
    name = res.json()["image_url"].removeprefix("/uploads/")

    own = client.get(f"/api/v1/disease/images/{name}", headers=headers)
    assert own.status_code == 200
    assert own.content[:2] == b"\xff\xd8"  # JPEG
    assert "private" in own.headers.get("cache-control", "")

    other = client.get(f"/api/v1/disease/images/{name}", headers=_other_user_headers(client))
    assert other.status_code == 404


@pytest.mark.parametrize("name", ["..%2F..%2Fagrimind.db", "not-a-uuid.jpg", f"{uuid.uuid4()}.exe"])
def test_scan_image_rejects_non_upload_names(client, headers, name):
    assert client.get(f"/api/v1/disease/images/{name}", headers=headers).status_code == 404


def test_detect_rejects_another_users_farm(client, headers):
    other = _other_user_headers(client)
    farm = client.post("/api/v1/farms/", json={"name": "Other farm"}, headers=other)
    assert farm.status_code in (200, 201), farm.text
    res = client.post(f"/api/v1/disease/detect?farm_id={farm.json()['id']}", headers=headers,
                      files={"file": ("leaf.jpg", _leaf_jpeg(), "image/jpeg")})
    assert res.status_code == 404


# ─── Rate limiting ───

def test_sliding_window_limiter_blocks_then_recovers():
    now = [1000.0]
    limiter = SlidingWindowLimiter(2, 60, clock=lambda: now[0])
    assert limiter.hit("k") == 0 and limiter.hit("k") == 0
    wait = limiter.hit("k")
    assert 59 < wait <= 60
    assert limiter.hit("other") == 0  # keys are independent
    now[0] += 60.01
    assert limiter.hit("k") == 0


def test_enforce_raises_429_with_retry_after():
    limiter = SlidingWindowLimiter(1, 30)
    enforce(limiter, "ip", "slow down")
    with pytest.raises(HTTPException) as caught:
        enforce(limiter, "ip", "slow down")
    assert caught.value.status_code == 429
    assert 1 <= int(caught.value.headers["Retry-After"]) <= 30


def test_login_is_rate_limited(client):
    with patch.object(rate_limit, "login_limiter", SlidingWindowLimiter(3, 300)), \
         patch("app.routers.auth.login_limiter", rate_limit.login_limiter):
        bodies = {"email": "nobody@example.com", "password": "wrong-password"}
        codes = [client.post("/api/v1/auth/login", json=bodies).status_code for _ in range(4)]
    assert codes == [401, 401, 401, 429]


def test_chat_is_rate_limited_per_user(client, headers):
    with patch("app.routers.chat.chat_limiter", SlidingWindowLimiter(1, 60)):
        first = client.post("/api/v1/chat/message", json={"content": "Which crop for black soil?"}, headers=headers)
        second = client.post("/api/v1/chat/message", json={"content": "And for red soil?"}, headers=headers)
    assert first.status_code == 200, first.text
    assert second.status_code == 429
    assert "Retry-After" in second.headers


# ─── SECRET_KEY policy ───

def _config_in_subprocess(secret):
    env = {k: v for k, v in os.environ.items() if k != "SECRET_KEY"}
    if secret is not None:
        env["SECRET_KEY"] = secret
    code = ("import json; from app import config as c; "
            "print(json.dumps([c.SECRET_KEY_IS_EPHEMERAL, len(c.SECRET_KEY), c.SECRET_KEY == %r]))" % (secret or ""))
    done = subprocess.run([sys.executable, "-c", code], cwd=BACKEND_DIR, env=env,
                          capture_output=True, text=True, timeout=120, check=False)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


@pytest.mark.parametrize("secret", [None, "", "agrimind-ai-dev-secret-key-change-in-production", "short-key",
                                    "your_secret_key_here_please_change_me_now"])
def test_weak_or_missing_secret_key_is_replaced_by_a_random_one(secret):
    ephemeral, length, same = _config_in_subprocess(secret)
    assert ephemeral is True
    assert length >= 48 and not same


def test_strong_secret_key_is_used_as_is():
    strong = "k" * 20 + uuid.uuid4().hex  # 52 characters
    ephemeral, _, same = _config_in_subprocess(strong)
    assert ephemeral is False and same is True


# ─── Review follow-ups ───

def test_register_without_phone_works_for_several_users(client):
    # The form sends "" for the optional phone; it must count as no phone (and not collide).
    for _ in range(2):
        res = _register(client, phone="")
        assert res.status_code == 201, res.text
        assert res.json()["user"]["phone"] is None


def test_emails_are_case_insensitive(client):
    email = f"Mixed.{uuid.uuid4().hex[:8]}@Example.COM"
    assert _register(client, email=email).status_code == 201
    assert _register(client, email=email.lower()).status_code == 409
    res = client.post("/api/v1/auth/login", json={"email": email.upper(), "password": "another-pass-123"})
    assert res.status_code == 200, res.text
    assert res.json()["user"]["email"] == email.lower()


def test_profile_update_blank_phone_clears_it(client, headers):
    res = client.patch("/api/v1/auth/me", json={"phone": ""}, headers=headers)
    assert res.status_code == 200, res.text
    assert res.json()["phone"] is None


def test_token_of_deleted_account_is_401(client):
    token = jwt.encode({"sub": str(uuid.uuid4())}, __import__("app.config", fromlist=["x"]).SECRET_KEY, algorithm="HS256")
    res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 401


def test_concurrent_duplicate_registration_is_409_not_500(client):
    from sqlalchemy.exc import IntegrityError
    with patch("app.routers.auth.Session.commit", side_effect=IntegrityError("INSERT", {}, Exception("UNIQUE"))):
        res = _register(client)
    assert res.status_code == 409


def test_limiter_memory_is_hard_bounded():
    limiter = SlidingWindowLimiter(5, 3600)
    limiter.MAX_KEYS = 100
    for i in range(1000):  # all keys stay active within the window
        limiter.hit(f"ip-{i}")
    assert len(limiter._hits) <= 100
