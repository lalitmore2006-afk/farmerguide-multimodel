"""
AgriMind AI — Deep Learning Disease Detection Model (Vision Transformer - ViT)
Pre-trained and fine-tuned on the benchmark PlantVillage dataset (54,306 images across 38 classes).
The model author reports 99.79 % accuracy on a held-out PlantVillage split (lab photos of detached leaves;
possibly optimistic, field accuracy not measured: see the model card). Adds CIBRC remedies,
Pre-Harvest Intervals (PHI), and expert escalation guardrails.
"""

import io
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import torch
import numpy as np
from PIL import Image
from transformers import AutoModelForImageClassification, ViTImageProcessor

from pathlib import Path
from app.ml.disease_detection.classes import DISEASE_CLASSES, DISEASE_METADATA

MODEL_CHECKPOINT = "kimcomehome/plantvillage-vit-leaf-disease"
# From the model card (Evaluation and Limits sections); not measured by AgriMind.
MODEL_BENCHMARK_NOTE = (
    "99.79% reported by the model author on PlantVillage lab images (possibly optimistic); accuracy on field photos not measured and expected to be lower"
)
LOCAL_WEIGHTS_DIR = Path(__file__).resolve().parent / "weights" / "plantvillage_vit"

# Disease label returned when the OOD guardrail rejects a photo (not a crop leaf).
# The chat orchestrator checks for it so a rejected scan is never diagnosed or treated.
REJECTED_LEAF_LABEL = "No Crop Leaf Detected"


class InvalidImageError(ValueError):
    """The uploaded bytes could not be decoded as an image (a client error, not a server fault)."""


def check_foliar_presence(image: Image.Image) -> tuple[bool, float]:
    """
    Evaluates whether the image contains genuine agricultural plant foliage
    using chromatic spectrum distribution in HSV space.
    Prevents scanning of text notes, documents, furniture, vehicles, or non-plants.
    """
    try:
        hsv_img = image.convert("HSV")
        arr = np.array(hsv_img)
        h, s, v = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]

        # Foliar range in PIL HSV (0-255 scale):
        # Green healthy leaf: H ~ 25 to 95, S >= 30, V >= 25
        green_mask = (h >= 25) & (h <= 95) & (s >= 30) & (v >= 25)
        # Chlorotic / yellowing leaf: H ~ 18 to 25, S >= 40, V >= 35
        yellow_mask = (h >= 18) & (h < 25) & (s >= 40) & (v >= 35)
        # Necrotic lesion / brown leaf spots: H ~ 8 to 18, S >= 25, V >= 20
        brown_mask = (h >= 8) & (h < 18) & (s >= 25) & (v >= 20)

        foliar_mask = green_mask | yellow_mask | brown_mask
        foliar_ratio = float(np.mean(foliar_mask))

        # At least 10% foliar pixel coverage required
        return (foliar_ratio >= 0.10, foliar_ratio)
    except Exception:  # noqa: BLE001 — fail closed: an image that can't be analysed is not accepted as a leaf
        return (False, 0.0)


class DiseaseDetector:
    """
    Inference manager for a Vision Transformer (ViT)
    model fine-tuned on PlantVillage across 38 distinct crop-disease conditions.
    Equipped with an Out-Of-Distribution (OOD) rejection guardrail ensuring only
    genuine crop leaves are diagnosed.
    """
    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = None
        self.processor = None
        self.classes = DISEASE_CLASSES
        self.load_model()

    def load_model(self):
        """Initialize the fine-tuned Vision Transformer architecture and weights."""
        model_source = str(LOCAL_WEIGHTS_DIR) if LOCAL_WEIGHTS_DIR.exists() and (LOCAL_WEIGHTS_DIR / "model.safetensors").exists() else MODEL_CHECKPOINT
        try:
            print(f"🌱 Loading PlantVillage ViT Disease Classifier ({model_source})...")
            self.processor = ViTImageProcessor.from_pretrained(model_source)
            self.model = AutoModelForImageClassification.from_pretrained(model_source)
            self.model.to(self.device)
            self.model.eval()
            self.has_trained_weights = True
            print("✅ PlantVillage ViT disease model loaded.")
        except Exception as e:  # noqa: BLE001 — try the Hub fallback, else run without the model
            if model_source != MODEL_CHECKPOINT:
                print(f"⚠️ Local weights failed to load ({e}), attempting fallback to HF hub...")
                try:
                    self.processor = ViTImageProcessor.from_pretrained(MODEL_CHECKPOINT)
                    self.model = AutoModelForImageClassification.from_pretrained(MODEL_CHECKPOINT)
                    self.model.to(self.device)
                    self.model.eval()
                    self.has_trained_weights = True
                    print("✅ PlantVillage ViT disease model loaded from the Hugging Face Hub.")
                    return
                except Exception as ex:  # noqa: BLE001 — reported; the detector then runs without a model
                    print(f"⚠️ Error loading fallback ViT model from hub: {ex}")
            print(f"⚠️ Error loading primary ViT model: {e}")
            self.model = None
            self.processor = None
            self.has_trained_weights = False

    def predict(self, image_bytes: bytes) -> dict:
        """
        Run deep vision inference on uploaded leaf image bytes.
        Returns:
            - top diagnosis with scientific pathogen name
            - exact confidence percentage from softmax probabilities
            - top 3 alternative candidate classes
            - CIBRC approved pesticide & dosage
            - Pre-Harvest Interval (PHI)
            - Organic biocontrol alternatives
            - Human-expert escalation flag (< 70% confidence)
            - Out-Of-Distribution rejection if non-leaf photo is uploaded
        """
        try:
            image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        except Exception as e:
            raise InvalidImageError(f"Invalid image format: {e}") from e

        if self.model is None or self.processor is None:
            raise RuntimeError("Disease detection model is not initialized.")

        # 1. Biological Foliar Pre-Check
        has_foliar_pixels, foliar_ratio = check_foliar_presence(image)

        # 2. Real Vision Transformer Inference
        inputs = self.processor(image, return_tensors="pt").to(self.device)
        with torch.no_grad():
            outputs = self.model(**inputs)
            probabilities = torch.softmax(outputs.logits, dim=-1)[0]
            top_probs, top_indices = torch.topk(probabilities, 3)

        top_idx = top_indices[0].item()
        confidence = float(top_probs[0].item())
        top_class = self.model.config.id2label.get(top_idx, self.classes[top_idx % len(self.classes)])

        # Calculate normalized Shannon Entropy across 38 classes (max = ln(38) ≈ 3.637)
        entropy = float(-torch.sum(probabilities * torch.log(probabilities + 1e-9)).item() / np.log(38))

        # 3. Industrial Out-Of-Distribution (OOD) Guardrail
        # If confidence is lower than 35%, OR entropy > 0.65, OR foliar pixels < 10%:
        # The image is strictly rejected as Non-Leaf / Out-of-Distribution!
        is_valid_leaf = (confidence >= 0.35) and (entropy <= 0.65) and has_foliar_pixels

        if not is_valid_leaf:
            return {
                "is_valid_leaf": False,
                "raw_class": "Out_Of_Distribution",
                "crop": "Unrecognized",
                "disease": REJECTED_LEAF_LABEL,
                "scientific_name": "Non-Biological / Out-of-Distribution",
                "confidence": round(confidence, 4),
                "confidence_percentage": f"{round(confidence * 100, 1)}%",
                "is_healthy": False,
                "description": (
                    "AgriMind AI could not identify a valid crop leaf in this photograph. "
                    "The image appears to be a non-plant object, document, or non-foliar surface. "
                    "Our vision model strictly diagnoses agricultural crop leaves (e.g. Tomato, Potato, Corn, Apple, Grape, Pepper, Soybean, Peach, Strawberry)."
                ),
                "treatment": "Please upload a clear, focused, and well-lit close-up photograph of an agricultural crop leaf.",
                "pesticide": "No application recommended (non-plant image)",
                "dosage": "N/A",
                "precautions": "Do not spray agricultural chemicals on unidentified surfaces or non-crop objects.",
                "safety_interval_days": 0,
                "needs_expert_review": True,
                "top_candidates": [],
                "model_architecture": "Vision Transformer (ViT-Base / PlantVillage 38-Class)",
                "model_accuracy_benchmark": MODEL_BENCHMARK_NOTE,
                "escalation_message": (
                    "⚠️ Non-Plant Image Detected: No agricultural crop leaf was identified. "
                    "Please upload a clear photograph of an agricultural crop leaf."
                )
            }

        # Map top 3 candidates for transparency
        top_candidates = []
        for p, i in zip(top_probs, top_indices, strict=True):
            c_name = self.model.config.id2label.get(i.item(), "Unknown")
            c_meta = DISEASE_METADATA.get(c_name, {})
            top_candidates.append({
                "class_name": c_name,
                "crop": c_meta.get("crop", c_name.split("___")[0].replace("_", " ")),
                "disease": c_meta.get("disease", c_name.split("___")[-1].replace("_", " ")),
                "confidence": round(float(p.item()), 4),
                "confidence_percentage": f"{round(float(p.item()) * 100, 1)}%"
            })

        # Confidence Thresholding & Expert Escalation Guardrail
        needs_expert_review = confidence < 0.70

        meta = DISEASE_METADATA.get(top_class, {
            "crop": top_class.split("___")[0].replace("_", " "),
            "disease": top_class.split("___")[1].replace("_", " "),
            "scientific_name": "Agricultural Pathogen",
            "is_healthy": "healthy" in top_class.lower(),
            "description": "Foliar pathology detected requiring agronomic intervention.",
            "treatment": "Inspect leaf underside and consult local Krishi Vigyan Kendra.",
            "pesticide": "Broad-spectrum bio-fungicide (Trichoderma / Mancozeb)",
            "dosage": "2 g per litre of water",
            "precautions": "Follow standard safety gear when applying chemical sprays.",
            "safety_interval_days": 7
        })

        return {
            "is_valid_leaf": True,
            "raw_class": top_class,
            "crop": meta["crop"],
            "disease": meta["disease"],
            "scientific_name": meta.get("scientific_name", ""),
            "confidence": round(confidence, 4),
            "confidence_percentage": f"{round(confidence * 100, 1)}%",
            "is_healthy": meta["is_healthy"],
            "description": meta["description"],
            "treatment": meta["treatment"],
            "pesticide": meta["pesticide"],
            "dosage": meta["dosage"],
            "precautions": meta["precautions"],
            "safety_interval_days": meta.get("safety_interval_days", 7),
            "needs_expert_review": needs_expert_review,
            "top_candidates": top_candidates,
            "model_architecture": "Vision Transformer (ViT-Base / PlantVillage 38-Class)",
            "model_accuracy_benchmark": MODEL_BENCHMARK_NOTE,
            "escalation_message": (
                "⚠️ Confidence is below 70%. Recommendation flagged for Krishi Vigyan Kendra agronomist review. "
                "Please do not apply high dosages before confirmation."
                if needs_expert_review else None
            )
        }


# Global singleton instances & aliases for compatibility
disease_detector = DiseaseDetector()
detector = disease_detector
PlantDiseaseCNN = DiseaseDetector
