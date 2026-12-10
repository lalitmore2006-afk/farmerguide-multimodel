"""
AgriMind AI — Step 3 Pesticide & Treatment Advisor Verification Test
Tests CIBRC approved chemicals, organic alternatives, banned chemical safety checks,
sprayer tank dosage calculations, and stage-specific safety alerts.
"""

import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from fastapi.testclient import TestClient
import testing_env  # must precede app imports: throwaway DB, no LLM keys
from app.main import app
from app.database import init_db
from app.ml.treatment_advisor import (
    APPROVED_PESTICIDES, ORGANIC_REMEDIES, BANNED_CHEMICALS
)

init_db()
client = TestClient(app)
# Every API route except register/login requires a signed-in user.
client.headers.update(testing_env.auth_headers(client))


def run_step3_tests():
    print("================================================================")
    print("💊 Running AgriMind AI Step 3 (Pesticide & Treatment Engine) Tests")
    print("================================================================")

    # 1. Database Integrity Checks
    assert len(APPROVED_PESTICIDES) >= 10, f"Expected >= 10 approved pesticides, got {len(APPROVED_PESTICIDES)}"
    assert len(ORGANIC_REMEDIES) >= 5, f"Expected >= 5 organic remedies, got {len(ORGANIC_REMEDIES)}"
    assert len(BANNED_CHEMICALS) >= 8, f"Expected >= 8 banned chemicals, got {len(BANNED_CHEMICALS)}"
    print(f"✅ 1. Database catalogs verified ({len(APPROVED_PESTICIDES)} approved, {len(ORGANIC_REMEDIES)} organic, {len(BANNED_CHEMICALS)} banned chemicals).")

    # 2. Test GET /api/v1/treatment/pesticides
    res = client.get("/api/v1/treatment/pesticides")
    assert res.status_code == 200
    assert res.json()["total"] >= 10
    print("✅ 2. Approved pesticides catalog endpoint passed.")

    # 3. Test Banned Chemical Safety Guardrail
    banned_check = client.post("/api/v1/treatment/safety-check", json={"chemical_name": "Endosulfan"})
    assert banned_check.status_code == 200
    data = banned_check.json()
    assert data["is_banned"] is True
    assert data["status"] == "Banned for manufacture, import and use in India"
    assert "warning_message" in data
    print(f"✅ 3. Banned chemical check passed (Flagged: {data['chemical']} as {data['status']}).")

    # 4. Test Approved Chemical Safety Check
    approved_check = client.post("/api/v1/treatment/safety-check", json={"chemical_name": "Mancozeb"})
    assert approved_check.status_code == 200
    data = approved_check.json()
    assert data["is_banned"] is False
    assert data["approved"] is True
    print("✅ 4. Approved chemical check passed (Mancozeb recognized as CIBRC Approved).")

    # 5. Test Treatment Recommendation with Tank Dosage Calculation
    req_payload = {
        "crop": "Tomato",
        "disease_or_pest": "Early Blight",
        "growth_stage": "Vegetative",
        "tank_capacity_litres": 15.0
    }
    res = client.post("/api/v1/treatment/recommend", json=req_payload)
    assert res.status_code == 200, f"Treatment recommend failed: {res.text}"
    rec = res.json()
    assert "chemical_remedy" in rec
    assert "organic_remedy" in rec
    chem = rec["chemical_remedy"]
    assert "tank_dosage_amount" in chem
    assert chem["tank_dosage_amount"] > 0
    # For 15L tank with 2.0g/L dosage = 30.0g
    assert chem["tank_dosage_amount"] == 30.0
    print("✅ 5. Treatment prescription and dosage calculation passed:")
    print(f"     • Prescribed: {chem['name']}")
    print(f"     • 15L Knapsack Tank Dosage: {chem['tank_dosage_text']}")
    print(f"     • Pre-Harvest Interval (PHI): {chem['pre_harvest_interval_days']} Days")
    print(f"     • Bio-Organic Alternative: {rec['organic_remedy']['name']}")

    # 6. Test Flowering Stage Pollinator Alert
    flower_payload = {
        "crop": "Tomato",
        "disease_or_pest": "Whiteflies",
        "growth_stage": "Flowering",
        "tank_capacity_litres": 15.0
    }
    res = client.post("/api/v1/treatment/recommend", json=flower_payload)
    assert res.status_code == 200
    rec_flower = res.json()
    assert len(rec_flower["safety_alerts"]) >= 1
    assert any("pollinator" in a.lower() or "bee" in a.lower() for a in rec_flower["safety_alerts"])
    print("✅ 6. Flowering stage pollinator/bee safety alert triggered successfully.")

    # 7. Test Near Harvest PHI Residue Alert
    harvest_payload = {
        "crop": "Tomato",
        "disease_or_pest": "Early Blight",
        "growth_stage": "Near Harvest",
        "tank_capacity_litres": 15.0
    }
    res = client.post("/api/v1/treatment/recommend", json=harvest_payload)
    assert res.status_code == 200
    rec_harvest = res.json()
    assert len(rec_harvest["safety_alerts"]) >= 1
    assert any("pre-harvest" in a.lower() or "phi" in a.lower() for a in rec_harvest["safety_alerts"])
    print("✅ 7. Near-harvest PHI residue alert triggered successfully.")

    print("\n🎉 ALL STEP 3 PESTICIDE & TREATMENT ENGINE TESTS PASSED!")


if __name__ == "__main__":
    run_step3_tests()
