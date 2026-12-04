"""
AgriMind AI — Step 0 Scaffolding Verification Test
Tests end-to-end API workflows: registration, auth, farm management, and chat routing shell.
"""

import sys
sys.stdout.reconfigure(encoding='utf-8')

from fastapi.testclient import TestClient
import testing_env  # noqa: F401  (must precede app imports: throwaway DB, no LLM keys)
from app.main import app
from app.database import init_db

# Initialize database schema
init_db()

client = TestClient(app)

def run_tests():
    print("========================================")
    print("🌱 Running AgriMind AI Step 0 Test Suite")
    print("========================================")

    # 1. Health Check
    res = client.get("/health")
    assert res.status_code == 200, f"Health check failed: {res.text}"
    assert res.json()["status"] == "healthy"
    print("✅ 1. Health check passed")

    # 2. Register New Farmer
    test_email = "farmer_test@agrimind.ai"
    reg_payload = {
        "email": test_email,
        "password": "strongpassword123",
        "full_name": "Ramesh Kumar Patil",
        "phone": "+919876543210",
        "role": "farmer",
        "language_pref": "mr"
    }
    res = client.post("/api/v1/auth/register", json=reg_payload)
    if res.status_code == 409:
        # If already exists from earlier test, login instead
        print("ℹ️ User already registered, testing login directly")
        login_res = client.post("/api/v1/auth/login", json={"email": test_email, "password": "strongpassword123"})
        assert login_res.status_code == 200
        token = login_res.json()["access_token"]
    else:
        assert res.status_code == 201, f"Registration failed: {res.text}"
        token = res.json()["access_token"]
        print("✅ 2. User registration passed")

    headers = {"Authorization": f"Bearer {token}"}

    # 3. Get Authenticated Profile
    res = client.get("/api/v1/auth/me", headers=headers)
    assert res.status_code == 200
    user_data = res.json()
    assert user_data["email"] == test_email
    assert user_data["full_name"] == "Ramesh Kumar Patil"
    print("✅ 3. Authenticated profile check passed")

    # 4. Create Farm Profile
    farm_payload = {
        "name": "Patil Krishi Farm #1",
        "area_acres": 6.5,
        "district": "Nashik",
        "state": "Maharashtra",
        "soil_type": "Black Soil",
        "soil_ph": 7.2,
        "nitrogen": 135.0,
        "phosphorus": 45.0,
        "potassium": 190.0,
        "organic_carbon": 0.72,
        "water_source": "Borewell",
        "irrigation_type": "Drip"
    }
    res = client.post("/api/v1/farms/", json=farm_payload, headers=headers)
    assert res.status_code == 201, f"Create farm failed: {res.text}"
    farm_id = res.json()["id"]
    assert res.json()["name"] == farm_payload["name"]
    print(f"✅ 4. Farm profile creation passed (Farm ID: {farm_id[:8]}...)")

    # 5. List Farms
    res = client.get("/api/v1/farms/", headers=headers)
    assert res.status_code == 200
    farms = res.json()
    assert len(farms) >= 1
    print(f"✅ 5. Farm listing passed ({len(farms)} farm(s) found)")

    # 6. Chat Interaction
    chat_payload = {
        "content": "My tomato leaves have brown spots with yellow margins. What is this?",
        "message_type": "text"
    }
    res = client.post("/api/v1/chat/message", json=chat_payload, headers=headers)
    assert res.status_code == 200, f"Chat message failed: {res.text}"
    chat_resp = res.json()
    assert chat_resp["role"] == "assistant"
    assert "disease" in chat_resp["content"].lower() or "diagnos" in chat_resp["content"].lower()
    session_id = chat_resp["session_id"]
    print(f"✅ 6. Chat message routing shell passed (Session: {session_id[:8]}...)")

    # 7. List Chat Sessions
    res = client.get("/api/v1/chat/sessions", headers=headers)
    assert res.status_code == 200
    sessions = res.json()
    assert len(sessions) >= 1
    print(f"✅ 7. Chat session listing passed ({len(sessions)} session(s))")

    print("\n🎉 ALL STEP 0 BACKEND AND API TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    run_tests()
