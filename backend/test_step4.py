"""
AgriMind AI — Step 4 Crop Growth Guide (Package of Practices) Verification Test
Tests Package of Practices retrieval, stage-by-stage agronomic actions,
timeline date calculation based on sowing date, and active stage detection.
"""

import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from datetime import timedelta
from fastapi.testclient import TestClient
import testing_env  # must precede app imports: throwaway DB, no LLM keys
from app.main import app
from app.database import init_db
from app.ml.growth_guide import CROP_GROWTH_GUIDES, today_in_india

init_db()
client = TestClient(app)
# Every API route except register/login requires a signed-in user.
client.headers.update(testing_env.auth_headers(client))


def run_step4_tests():
    print("==================================================================")
    print("🌱 Running AgriMind AI Step 4 (Crop Growth Guide / POP Engine) Tests")
    print("==================================================================")

    # 1. Verify Knowledge Base Integrity
    assert "tomato" in CROP_GROWTH_GUIDES
    assert "potato" in CROP_GROWTH_GUIDES
    assert "rice" in CROP_GROWTH_GUIDES
    print(f"✅ 1. POP knowledge base verified ({len(CROP_GROWTH_GUIDES)} core crops with full agronomic stages).")

    # 2. Test GET /api/v1/growth-guide/crops
    res = client.get("/api/v1/growth-guide/crops")
    assert res.status_code == 200
    data = res.json()
    assert data["total"] >= 3
    print(f"✅ 2. Available crops endpoint passed ({data['total']} crops listed).")

    # 3. Test GET /api/v1/growth-guide/{crop_name}
    res = client.get("/api/v1/growth-guide/tomato")
    assert res.status_code == 200
    tomato_guide = res.json()
    assert tomato_guide["crop_name"] == "Tomato"
    assert len(tomato_guide["stages"]) == 6
    assert "stages" in tomato_guide
    print("✅ 3. Full Package of Practices retrieval passed (Tomato: 6 stages).")

    # 4. Test Sowing Date Timeline Engine: Sowed 20 days ago -> Should be in Vegetative Stage
    sowing_date_20_days_ago = (today_in_india() - timedelta(days=20)).isoformat()
    res = client.post("/api/v1/growth-guide/schedule", json={
        "crop": "tomato",
        "sowing_date": sowing_date_20_days_ago
    })
    assert res.status_code == 200, f"Schedule generation failed: {res.text}"
    sched = res.json()
    assert sched["days_elapsed"] == 20
    assert sched["current_stage"] is not None
    assert sched["current_stage"]["stage_number"] == 3
    assert "Vegetative" in sched["current_stage"]["stage_name"]
    print("✅ 4. Stage tracking engine passed:")
    print(f"     • Sowing Date: {sched['sowing_date']} (Day {sched['days_elapsed']})")
    print(f"     • Current Active Stage: Stage {sched['current_stage']['stage_number']} — {sched['current_stage']['stage_name']}")
    print(f"     • Key Irrigation Task: {sched['current_stage']['irrigation_guidelines']}")
    print(f"     • Fertilizer Protocol: {sched['current_stage']['fertilizer_plan']}")

    # 5. Test Potato Timeline Engine: Sowed 40 days ago -> Should be in Tuber Initiation Stage (Stage 3)
    sowing_date_40_days_ago = (today_in_india() - timedelta(days=40)).isoformat()
    res = client.post("/api/v1/growth-guide/schedule", json={
        "crop": "potato",
        "sowing_date": sowing_date_40_days_ago
    })
    assert res.status_code == 200
    potato_sched = res.json()
    assert potato_sched["current_stage"]["stage_number"] == 3
    assert "Tuber Initiation" in potato_sched["current_stage"]["stage_name"]
    print(f"✅ 5. Potato stage tracker passed (Active Stage: {potato_sched['current_stage']['stage_name']}).")

    # 6. Test Rice Timeline Engine
    res = client.post("/api/v1/growth-guide/schedule", json={
        "crop": "rice",
        "sowing_date": today_in_india().isoformat()
    })
    assert res.status_code == 200
    rice_sched = res.json()
    assert rice_sched["crop_name"] == "Rice (Paddy)"
    print("✅ 6. Rice growth calendar passed.")

    print("\n🎉 ALL STEP 4 CROP GROWTH GUIDE TESTS PASSED!")


if __name__ == "__main__":
    run_step4_tests()
