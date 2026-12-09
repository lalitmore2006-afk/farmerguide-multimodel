"""
AgriMind AI — Ensemble Crop Recommendation Inference Engine
Loads the Random Forest + XGBoost soft-voting ensemble (98.64 % on the held-out test split of its
training dataset, 97.5 % 5-fold CV; not validated on real farm outcomes),
computes class probability rankings, and enriches predictions with economic profitability.
"""

import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import pickle
import numpy as np

from app.config import CROP_MODEL_PATH
from app.ml.crop_recommendation.metadata import calculate_profitability


class CropRecommender:
    """Inference engine for crop suitability and economic decision support."""
    def __init__(self):
        self.model = None
        self.label_encoder = None
        self.class_names = []
        self.accuracy = None  # measured test accuracy, read from the trained artifact only
        self.load_model()

    def load_model(self):
        """Load trained ensemble model artifact from disk."""
        model_file = CROP_MODEL_PATH / "crop_model.pkl"
        if model_file.exists():
            try:
                with open(model_file, "rb") as f:
                    artifacts = pickle.load(f)
                self.model = artifacts["model"]
                self.label_encoder = artifacts["label_encoder"]
                self.class_names = artifacts["class_names"]
                self.accuracy = artifacts.get("accuracy")
                print("✅ Crop recommendation ensemble model loaded"
                      + (f" (test-split accuracy on its training dataset: {self.accuracy * 100:.2f}%)"
                         if self.accuracy is not None else ""))
            except Exception as e:  # noqa: BLE001 — a bad model file must not stop the API; reported and model disabled
                print(f"⚠️ Error loading crop recommendation model: {e}")
                self.model = None
        else:
            print(f"ℹ️ Model file not found at {model_file}. Run train_crop_model.py first.")

    def recommend(
        self,
        nitrogen: float,
        phosphorus: float,
        potassium: float,
        temperature: float,
        humidity: float,
        ph: float,
        rainfall: float,
        top_k: int = 4,
        area_acres: float = 1.0
    ) -> dict:
        """
        Rank top-k suitable crops for given soil & climate variables and calculate economic returns.
        """
        features = np.array([[nitrogen, phosphorus, potassium, temperature, humidity, ph, rainfall]])

        recommendations = []

        if self.model is not None:
            probabilities = self.model.predict_proba(features)[0]
            top_indices = np.argsort(probabilities)[::-1][:top_k]

            for rank, idx in enumerate(top_indices, 1):
                crop_key = self.class_names[idx]
                prob = float(probabilities[idx])
                # Suitability score out of 100
                suitability_score = round(prob * 100, 1)

                profit_data = calculate_profitability(crop_key, area_acres=area_acres)
                recommendations.append({
                    "rank": rank,
                    "crop_key": crop_key,
                    "confidence": round(prob, 4),
                    "confidence_percentage": f"{suitability_score}%",
                    "suitability_score": suitability_score,
                    **profit_data
                })
        else:
            # Fallback rule of thumb if the model is not loaded. It has no probability, so none is shown.
            crop_key = "rice" if rainfall > 180 else "cotton" if nitrogen > 90 else "chickpea"
            profit_data = calculate_profitability(crop_key, area_acres=area_acres)
            recommendations.append({
                "rank": 1,
                "crop_key": crop_key,
                "confidence": None,
                "confidence_percentage": "not scored (model unavailable)",
                "suitability_score": None,
                **profit_data
            })

        # Summary of input soil health
        soil_summary = {
            "nitrogen_status": "High" if nitrogen > 100 else "Medium" if nitrogen >= 50 else "Low",
            "phosphorus_status": "High" if phosphorus > 60 else "Medium" if phosphorus >= 30 else "Low",
            "potassium_status": "High" if potassium > 100 else "Medium" if potassium >= 40 else "Low",
            "ph_reaction": "Alkaline" if ph > 7.5 else "Acidic" if ph < 6.0 else "Optimal Neutral",
            "rainfall_regime": "Heavy Rainfall (>200mm)" if rainfall > 200 else "Moderate (70-200mm)" if rainfall >= 70 else "Arid / Low (<70mm)"
        }

        return {
            "model_name": "AgriMind Ensemble Recommender (RF + XGBoost)",
            "model_accuracy": (f"{self.accuracy * 100:.2f}% on the training dataset's test split"
                               if self.model is not None and self.accuracy is not None else None),
            "input_parameters": {
                "nitrogen": nitrogen,
                "phosphorus": phosphorus,
                "potassium": potassium,
                "temperature": temperature,
                "humidity": humidity,
                "ph": ph,
                "rainfall": rainfall,
                "area_acres": area_acres
            },
            "soil_summary": soil_summary,
            "recommendations": recommendations
        }


# Singleton instance
crop_recommender = CropRecommender()
