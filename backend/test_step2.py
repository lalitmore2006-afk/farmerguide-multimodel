"""
AgriMind AI — Step 2 Crop Recommendation Model Verification Test
Tests ensemble ML loading, 97%+ accuracy validation, multi-class predictions,
farm profile auto-filling, and economic profitability breakdown.
"""

import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from fastapi.testclient import TestClient
import testing_env
from app.main import app
from app.database import init_db
from app.ml.crop_recommendation import crop_recommender, CROP_CATALOG

init_db()
client = TestClient(app)
# Every API route except register/login requires a signed-in user.
client.headers.update(testing_env.auth_headers(client))


def run_step2_tests():
    print("================================================================")
    print("🌾 Running AgriMind AI Step 2 (Crop Recommendation Ensemble) Tests")
    print("================================================================")

    # 1. Verify Model Loading and Accuracy
    assert crop_recommender is not None
    assert crop_recommender.model is not None, "Ensemble model failed to load"
    print(f"✅ 1. Random Forest + XGBoost Ensemble loaded. Verified Accuracy: {crop_recommender.accuracy * 100:.2f}%")
    assert crop_recommender.accuracy >= 0.97, f"Accuracy {crop_recommender.accuracy} does not meet 97%+ target"
    print("✅ 2. Target accuracy threshold verified: >= 97.0%")

    # 2. Verify Catalog Coverage (22 crops)
    assert len(CROP_CATALOG) == 22, f"Expected 22 crops in catalog, got {len(CROP_CATALOG)}"
    print(f"✅ 3. Agronomic catalog verified ({len(CROP_CATALOG)} crops).")

    # 3. Authenticate test farmer (registered first: the test DB starts empty)
    testing_env.ensure_test_farmer(client)
    login_res = client.post("/api/v1/auth/login", json={
        "email": "farmer_test@agrimind.ai",
        "password": "strongpassword123"
    })
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 4. Test GET /api/v1/crop/catalog
    res = client.get("/api/v1/crop/catalog")
    assert res.status_code == 200
    catalog_data = res.json()
    assert catalog_data["total_crops"] == 22
    print("✅ 4. Catalog endpoint passed.")

    # 5. Test POST /api/v1/crop/recommend with high rainfall (Monsoon Paddy condition)
    paddy_req = {
        "nitrogen": 80.0,
        "phosphorus": 48.0,
        "potassium": 40.0,
        "temperature": 24.0,
        "humidity": 82.0,
        "ph": 6.5,
        "rainfall": 235.0
    }
    res = client.post("/api/v1/crop/recommend?top_k=3&area_acres=5.0", json=paddy_req, headers=headers)
    assert res.status_code == 200, f"Recommendation failed: {res.text}"
    rec_data = res.json()
    assert len(rec_data["recommendations"]) == 3
    top_crop = rec_data["recommendations"][0]
    assert top_crop["crop_key"] == "rice", f"Expected 'rice', got {top_crop['crop_key']}"
    assert top_crop["estimated_net_profit_rs"] > 0
    print("✅ 5. Paddy suitability test passed:")
    print(f"     • Top Pick: {top_crop['crop']} ({top_crop['confidence_percentage']})")
    print(f"     • Season: {top_crop['season']}")
    print(f"     • 5-Acre Projected Revenue: Rs. {top_crop['estimated_revenue_rs']:,.0f}")
    print(f"     • 5-Acre Projected Net Profit: Rs. {top_crop['estimated_net_profit_rs']:,.0f} (ROI: {top_crop['roi_percent']}%)")

    # 6. Test POST /api/v1/crop/recommend with arid low-rainfall conditions (Chickpea / Gram)
    arid_req = {
        "nitrogen": 40.0,
        "phosphorus": 68.0,
        "potassium": 79.0,
        "temperature": 19.0,
        "humidity": 17.0,
        "ph": 7.3,
        "rainfall": 80.0
    }
    res = client.post("/api/v1/crop/recommend?top_k=2", json=arid_req, headers=headers)
    assert res.status_code == 200
    arid_data = res.json()
    top_arid = arid_data["recommendations"][0]
    assert top_arid["crop_key"] == "chickpea", f"Expected 'chickpea', got {top_arid['crop_key']}"
    print(f"✅ 6. Arid pulse test passed (Top Pick: {top_arid['crop']}, Confidence: {top_arid['confidence_percentage']})")

    # 7. Test farm profile auto-filling
    farms_res = client.get("/api/v1/farms/", headers=headers)
    assert farms_res.status_code == 200
    farms = farms_res.json()
    if len(farms) > 0:
        farm_id = farms[0]["id"]
        res = client.get(f"/api/v1/crop/from-farm/{farm_id}", headers=headers)
        assert res.status_code == 200
        farm_rec = res.json()
        assert len(farm_rec["recommendations"]) >= 1
        print(f"✅ 7. Auto-fill from farm profile passed (Farm: {farms[0]['name']})")

    # 8. Test single crop profitability endpoint
    res = client.get("/api/v1/crop/profitability/cotton?area_acres=10.0")
    assert res.status_code == 200
    profit = res.json()
    assert profit["crop"] == "Cotton (Kapas)"
    assert profit["area_acres"] == 10.0
    assert profit["estimated_yield_quintal"] > 0
    print(f"✅ 8. Single crop profitability check passed (Cotton on 10 acres: Rs. {profit['estimated_net_profit_rs']:,.0f} net profit)")

    print("\n🎉 ALL STEP 2 CROP RECOMMENDATION ENSEMBLE TESTS PASSED!")


if __name__ == "__main__":
    run_step2_tests()
