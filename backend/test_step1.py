"""
AgriMind AI — Step 1 Disease Detection Model Verification Test
Tests PyTorch CNN loading, 38-class coverage, image diagnosis inference,
database logging, history retrieval, and feedback loop.
"""

import io
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from PIL import Image
from fastapi.testclient import TestClient
import testing_env
from app.main import app
from app.database import init_db
from app.ml.disease_detection import detector, DISEASE_CLASSES, DISEASE_METADATA

init_db()
client = TestClient(app)
# Every API route except register/login requires a signed-in user.
client.headers.update(testing_env.auth_headers(client))


def create_test_leaf_image() -> bytes:
    """Generate an in-memory sample RGB test leaf image."""
    img = Image.new("RGB", (224, 224), color=(34, 139, 34))  # Forest green
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def run_step1_tests():
    print("==================================================")
    print("🔬 Running AgriMind AI Step 1 (Disease CNN) Tests")
    print("==================================================")

    # 1. Verify 38 classes metadata
    assert len(DISEASE_CLASSES) == 38, f"Expected 38 classes, got {len(DISEASE_CLASSES)}"
    assert len(DISEASE_METADATA) == 38, f"Expected 38 metadata records, got {len(DISEASE_METADATA)}"
    print(f"✅ 1. Disease knowledge base verified: {len(DISEASE_CLASSES)} classes across 14 crops.")

    # 2. Verify detector initialization
    assert detector is not None
    assert detector.model is not None
    print("✅ 2. PyTorch MobileNetV3 CNN model initialized and loaded.")

    # 3. Test GET /api/v1/disease/classes
    res = client.get("/api/v1/disease/classes")
    assert res.status_code == 200, f"Classes endpoint failed: {res.text}"
    classes_data = res.json()
    assert classes_data["total_classes"] == 38
    assert classes_data["total_crops"] >= 14
    print(f"✅ 3. Classes API passed ({classes_data['total_crops']} crops registered).")

    # 4. Authenticate a test farmer for image upload (registered first: the test DB starts empty)
    testing_env.ensure_test_farmer(client)
    login_res = client.post("/api/v1/auth/login", json={
        "email": "farmer_test@agrimind.ai",
        "password": "strongpassword123"
    })
    assert login_res.status_code == 200, "Auth failed"
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 5. Test POST /api/v1/disease/detect with synthetic leaf image
    test_image_bytes = create_test_leaf_image()
    files = {"file": ("test_leaf.jpg", test_image_bytes, "image/jpeg")}

    res = client.post("/api/v1/disease/detect", files=files, headers=headers)
    assert res.status_code == 200, f"Detection failed: {res.text}"
    diag = res.json()

    # Check required fields
    assert "crop" in diag
    assert "disease" in diag
    assert "confidence" in diag
    assert "treatment" in diag
    assert "pesticide" in diag
    assert "dosage" in diag
    assert "safety_interval_days" in diag
    assert "scan_id" in diag
    assert "image_url" in diag
    scan_id = diag["scan_id"]
    print("✅ 4. Leaf diagnosis inference passed:")
    print(f"     • Crop: {diag['crop']}")
    print(f"     • Diagnosis: {diag['disease']}")
    print(f"     • Confidence: {diag['confidence_percentage']}")
    print(f"     • Recommended Pesticide: {diag['pesticide']}")
    print(f"     • Dosage: {diag['dosage']}")

    # 6. Test GET /api/v1/disease/history
    res = client.get("/api/v1/disease/history", headers=headers)
    assert res.status_code == 200
    history = res.json()
    assert len(history) >= 1
    assert any(h["id"] == scan_id for h in history)
    print(f"✅ 5. Diagnosis history verified ({len(history)} recorded scan(s)).")

    # 7. Test POST /api/v1/disease/{scan_id}/feedback
    res = client.post(f"/api/v1/disease/{scan_id}/feedback?helpful=true", headers=headers)
    assert res.status_code == 200
    assert res.json()["success"] is True
    print("✅ 6. Farmer feedback loop verified (helpful=true recorded).")

    print("\n🎉 ALL STEP 1 DISEASE DETECTION MODEL TESTS PASSED!")


if __name__ == "__main__":
    run_step1_tests()
