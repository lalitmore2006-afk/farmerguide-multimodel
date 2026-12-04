"""
Step 5 Verification Test Suite: Soil & Fertilizer Advisory Engine
Verifies ICAR classification benchmarks, precision fertilizer dosage calculation,
split schedule generation, bio-fertilizer protocols, soil amendments, and API endpoints.
"""

import sys
import unittest
from fastapi.testclient import TestClient

# Ensure UTF-8 stdout encoding on Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

import testing_env  # must precede app imports: throwaway DB, no LLM keys
from app.main import app
from app.ml.soil_advisory.database import SOIL_BENCHMARKS
from app.ml.soil_advisory.engine import evaluate_soil_health, calculate_fertilizer_advisory

client = TestClient(app)
# Every API route except register/login requires a signed-in user.
client.headers.update(testing_env.auth_headers(client))


class TestStep5SoilAdvisory(unittest.TestCase):

    def test_01_icar_benchmarks_structure(self):
        """Verify standard ICAR benchmark data integrity."""
        self.assertIn("nitrogen", SOIL_BENCHMARKS)
        self.assertIn("phosphorus", SOIL_BENCHMARKS)
        self.assertIn("potassium", SOIL_BENCHMARKS)
        self.assertIn("organic_carbon", SOIL_BENCHMARKS)
        self.assertIn("ph", SOIL_BENCHMARKS)
        self.assertIn("electrical_conductivity", SOIL_BENCHMARKS)
        self.assertIn("zinc", SOIL_BENCHMARKS["micronutrients"])

    def test_02_soil_health_evaluation(self):
        """Test soil health card classification logic and scoring."""
        # Deficient soil scenario
        eval_low = evaluate_soil_health(
            n_kg_ha=180.0,    # Low (< 280)
            p_kg_ha=7.5,      # Low (< 10)
            k_kg_ha=95.0,     # Low (< 108)
            ph=5.2,           # Strongly Acidic (< 5.5)
            oc_pct=0.35,      # Low (< 0.50)
            ec_ds_m=0.4,      # Normal (< 1.0)
            micronutrients={"zinc": 0.40}  # Deficient (< 0.60)
        )
        self.assertEqual(eval_low["macronutrients"]["nitrogen"]["status"], "Low")
        self.assertEqual(eval_low["macronutrients"]["phosphorus"]["status"], "Low")
        self.assertEqual(eval_low["macronutrients"]["potassium"]["status"], "Low")
        self.assertEqual(eval_low["macronutrients"]["organic_carbon"]["status"], "Low")
        self.assertEqual(eval_low["soil_properties"]["ph"]["status"], "Strongly Acidic")
        self.assertEqual(eval_low["micronutrients"]["zinc"]["status"], "Deficient")
        self.assertLess(eval_low["health_score"], 65.0)

        # High fertility soil scenario
        eval_high = evaluate_soil_health(
            n_kg_ha=620.0,   # High (> 560)
            p_kg_ha=32.0,    # High (> 25)
            k_kg_ha=350.0,   # High (> 280)
            ph=7.0,          # Neutral (6.5 - 7.5)
            oc_pct=0.92,     # High (> 0.75)
            ec_ds_m=0.6
        )
        self.assertEqual(eval_high["macronutrients"]["nitrogen"]["status"], "High")
        self.assertEqual(eval_high["macronutrients"]["phosphorus"]["status"], "High")
        self.assertEqual(eval_high["macronutrients"]["potassium"]["status"], "High")
        self.assertEqual(eval_high["soil_properties"]["ph"]["status"], "Neutral / Ideal")
        self.assertGreaterEqual(eval_high["health_score"], 85.0)

    def test_03_fertilizer_advisory_calculation(self):
        """Test commercial fertilizer bag calculations (Urea, DAP, MOP) for Wheat."""
        eval_med = evaluate_soil_health(
            n_kg_ha=350.0,   # Medium
            p_kg_ha=18.0,    # Medium
            k_kg_ha=190.0,   # Medium
            ph=6.8,          # Neutral
            oc_pct=0.65      # Medium
        )
        advisory = calculate_fertilizer_advisory(
            crop_key="wheat",
            farm_area_acres=5.0,
            soil_evaluation=eval_med
        )
        self.assertEqual(advisory["crop_name"], "Wheat")
        self.assertEqual(advisory["farm_area_acres"], 5.0)
        
        plan_a = advisory["fertilizer_plans"]["plan_a_standard"]
        bags_dict = {b["fertilizer"]: b["bags"] for b in plan_a["bags"]}
        
        # Verify bags are positive integers
        for count in bags_dict.values():
            self.assertGreater(count, 0)
        
        # Verify split schedule has basal + top dressing splits
        self.assertGreaterEqual(len(advisory["split_schedule"]), 2)
        self.assertIn("Basal", advisory["split_schedule"][0]["stage"])
        
        # Verify biofertilizers and FYM
        self.assertGreater(advisory["bio_fertilizer_advisory"]["fym_tonnes_required"], 0)
        self.assertIn("Azotobacter", advisory["bio_fertilizer_advisory"]["recommended_strains"])

    def test_04_soil_amendments_trigger(self):
        """Test lime recommendation for acidic soil and gypsum for alkaline soil."""
        # Acidic soil
        eval_acidic = evaluate_soil_health(n_kg_ha=300, p_kg_ha=15, k_kg_ha=150, ph=5.0, oc_pct=0.6)
        adv_acidic = calculate_fertilizer_advisory("rice", 2.5, eval_acidic)
        amend_types = [a["type"] for a in adv_acidic["soil_amendments"]]
        self.assertIn("Acidic Neutralizer", amend_types)

        # Alkaline soil
        eval_alkaline = evaluate_soil_health(n_kg_ha=300, p_kg_ha=15, k_kg_ha=150, ph=8.9, oc_pct=0.6)
        adv_alkaline = calculate_fertilizer_advisory("rice", 2.5, eval_alkaline)
        amend_types_alk = [a["type"] for a in adv_alkaline["soil_amendments"]]
        self.assertIn("Alkaline / Sodic Soil Reclamation", amend_types_alk)

    def test_05_api_endpoints(self):
        """Test FastAPI router endpoints for Step 5."""
        # 1. Benchmarks
        res_bench = client.get("/api/v1/soil/benchmarks")
        self.assertEqual(res_bench.status_code, 200)
        self.assertTrue(res_bench.json()["success"])

        # 2. Crops
        res_crops = client.get("/api/v1/soil/crops")
        self.assertEqual(res_crops.status_code, 200)
        self.assertGreater(res_crops.json()["total"], 5)

        # 3. Fertilizers
        res_fert = client.get("/api/v1/soil/fertilizers")
        self.assertEqual(res_fert.status_code, 200)
        self.assertIn("urea", res_fert.json()["fertilizers"])

        # 4. Advisory Generation
        payload = {
            "crop_name": "cotton",
            "farm_area_acres": 4.0,
            "nitrogen": 210.0,
            "phosphorus": 8.0,
            "potassium": 140.0,
            "ph": 7.2,
            "organic_carbon": 0.42,
            "electrical_conductivity": 0.7,
            "micronutrients": {
                "zinc": 0.45,
                "iron": 5.1
            }
        }
        res_adv = client.post("/api/v1/soil/advisory", json=payload)
        self.assertEqual(res_adv.status_code, 200)
        data = res_adv.json()
        self.assertTrue(data["success"])
        self.assertEqual(data["fertilizer_advisory"]["crop_name"], "Cotton (Bt)")
        self.assertIn("health_score", data["soil_health"])


if __name__ == "__main__":
    unittest.main()
