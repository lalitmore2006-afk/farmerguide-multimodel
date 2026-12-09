"""Phase 6 regression tests: honest model metrics and label-safe treatment matching (no network, no LLM)."""
import testing_env  # noqa: F401  (must precede any app import)

import pytest

from app.ml.crop_recommendation.model import crop_recommender
from app.ml.disease_detection.model import MODEL_BENCHMARK_NOTE
from app.ml.treatment_advisor.database import APPROVED_PESTICIDES
from app.ml.treatment_advisor.engine import crop_on_label, treatment_advisor


@pytest.mark.parametrize("crop, targets, expected", [
    ("pea", ["Peach"], False),
    ("pineapple", ["Apple"], False),
    ("", ["Rice"], False),
    ("tomatoes", ["Tomato"], True),
    ("Maize", ["Corn (Maize)"], True),
    ("corn", ["Corn (Maize)"], True),
    ("bell peppers", ["Bell Pepper"], True),
    ("pepper", ["Bell Pepper"], False),
    ("sweet potato", ["Potato"], False),
])
def test_crop_on_label_matches_whole_names_only(crop, targets, expected):
    assert crop_on_label(crop, targets) is expected


def test_unmatched_problem_is_flagged_not_prescribed():
    rec = treatment_advisor.recommend_treatment("Tomato", "zzqx unknown pest")
    assert rec["match_found"] is False
    assert rec["crop_listed"] is False


def _product_and_unlisted_crop():
    all_crops = {"Rice", "Tomato", "Cotton", "Potato", "Onion", "Grape", "Mango", "Sugarcane", "Tea"}
    for p in APPROVED_PESTICIDES:
        unlisted = sorted(c for c in all_crops if not crop_on_label(c, p["target_crops"]))
        if unlisted and p["target_diseases"]:
            return p, unlisted[0]
    pytest.skip("every product lists every sample crop")


def test_listed_crop_is_marked_on_label():
    p = APPROVED_PESTICIDES[0]
    rec = treatment_advisor.recommend_treatment(p["target_crops"][0], p["target_diseases"][0])
    assert rec["match_found"] is True and rec["crop_listed"] is True


def test_off_label_crop_is_disclosed():
    p, crop = _product_and_unlisted_crop()
    rec = treatment_advisor.recommend_treatment(crop, p["target_diseases"][0])
    assert rec["match_found"] is True
    product = next(x for x in APPROVED_PESTICIDES if x["name"] == rec["chemical_remedy"]["name"])
    assert rec["crop_listed"] is crop_on_label(crop, product["target_crops"])


def test_crop_fallback_has_no_invented_confidence(monkeypatch):
    monkeypatch.setattr(crop_recommender, "model", None)
    out = crop_recommender.recommend(90, 40, 40, 25, 70, 6.5, 200)
    top = out["recommendations"][0]
    assert top["confidence"] is None and top["suitability_score"] is None
    assert "%" not in top["confidence_percentage"]
    assert out["model_accuracy"] is None


def test_crop_model_accuracy_comes_from_the_trained_artifact():
    if crop_recommender.model is None:
        pytest.skip("crop model not loaded")
    assert crop_recommender.accuracy is not None
    assert "test split" in crop_recommender.recommend(90, 40, 40, 25, 70, 6.5, 200)["model_accuracy"]


def test_disease_benchmark_is_attributed_not_claimed():
    assert "author" in MODEL_BENCHMARK_NOTE and "field" in MODEL_BENCHMARK_NOTE


def test_chat_crop_answer_without_model_is_not_presented_as_scored(monkeypatch):
    from app.ml.orchestrator.thinking_engine import orchestrator
    monkeypatch.setattr(crop_recommender, "model", None)
    out = orchestrator.process_query("Which crop should I grow in black soil this Kharif on 3 acres?")
    text = out["response_text"]
    assert "not loaded" in text and "KVK" in text
    assert "Suitability Match" not in text and "%" not in text


@pytest.mark.parametrize("query", ["rot", "blight", "leaf", "ab", "fruit borer"])
def test_vague_or_fragment_problem_names_never_pick_a_product(query):
    rec = treatment_advisor.recommend_treatment("Tomato", query)
    assert rec["match_found"] is False and rec["organic_match_found"] is False


@pytest.mark.parametrize("query, expected", [
    ("early blight of tomato", 2),
    ("Mites", 2),
    ("whitefly", 2),
    ("early blight", 1),
    ("blight", 0),
    ("ab", 0),
])
def test_disease_match_strength(query, expected):
    from app.ml.treatment_advisor.engine import disease_match_strength
    target = {"early blight": "Early Blight Prophylaxis", "whitefly": "Whiteflies (TYLCV vector)",
              "Mites": "Mites"}.get(query, "Early Blight")
    assert disease_match_strength(query, target) == expected


def test_named_problems_still_match():
    for query in ("Early Blight", "aphids", "spider mites", "Powdery Mildew", "late blight"):
        assert treatment_advisor.recommend_treatment("Tomato", query)["match_found"] is True, query
