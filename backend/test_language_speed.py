"""
AgriMind AI — App language, verified translation, photo diagnosis answer and agent speed settings.
All LLM HTTP is mocked (helpers from test_chat_agent.py); throwaway DB via testing_env.

Run: python -m pytest test_language_speed.py -v
"""

import json
import time
import uuid
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient

import testing_env  # noqa: F401  (must precede app imports: throwaway DB, no LLM keys)
from app.main import app
from app.database import init_db
from app.ml import translator
from app.ml.llm_provider import GeminiProvider, _timeout_retry_allowed
from app.ml.orchestrator import thinking_engine as te
from test_chat_agent import (
    GEMINI_URL, agent_run, gemini_provider, gemini_text, http_response, no_llm, openai_provider, openai_text,
)

init_db()
client = TestClient(app)


@pytest.fixture(autouse=True)
def _fresh_cache():
    translator.clear_cache()
    yield
    translator.clear_cache()


def _register(language="en"):
    email = f"lang-{uuid.uuid4().hex[:10]}@example.com"
    r = client.post("/api/v1/auth/register", json={
        "email": email, "password": "Str0ngPassw0rd!", "full_name": "Language Tester", "language_pref": language})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _echo_translation(mapping):
    """Gemini handler that answers a translation request with mapping[source] for each source string."""
    def handler(request, n):
        sources = json.loads(request["json"]["contents"][-1]["parts"][0]["text"])
        return gemini_text(json.dumps([mapping.get(s, s) for s in sources], ensure_ascii=False))
    return handler


# ─── Translation checks ──────────────────────────────────────────────────────

def test_verify_translation_accepts_faithful_text_and_devanagari_digits():
    src = "Spray Mancozeb 75% WP at 2.5 g per litre; wait 5 days."
    ok = "Mancozeb 75% WP को २.५ g प्रति लीटर छिड़कें; 5 दिन रुकें।"
    assert translator.verify_translation(src, ok) is None


@pytest.mark.parametrize("bad,reason", [
    ("Mancozeb 75% WP को 3 g प्रति लीटर छिड़कें; 5 दिन रुकें।", "numbers changed"),
    ("मैंकोजेब 75% WP को 2.5 g प्रति लीटर छिड़कें; 5 दिन रुकें।", "chemical name written in Devanagari"),
    ("75% WP को 2.5 g प्रति लीटर छिड़कें; 5 दिन रुकें।", "chemical name dropped or transliterated"),
    ("Mancozeb 75% WP को 2.5 kg प्रति लीटर छिड़कें; 5 दिन रुकें।", "units changed"),
    ("Mancozeb 75 WP को 2.5 g प्रति लीटर छिड़कें; 5 दिन रुकें।", "units changed"),
    ("Mancozeb 75% WP और Carbendazim को 2.5 g प्रति लीटर छिड़कें; 5 दिन रुकें।", "chemical name added"),
    ("", "empty translation"),
])
def test_verify_translation_rejects_unsafe_text(bad, reason):
    src = "Spray Mancozeb 75% WP at 2.5 g per litre; wait 5 days."
    assert translator.verify_translation(src, bad) == reason


def test_translate_texts_uses_llm_caches_and_falls_back_per_string():
    mapping = {"Water the field in the evening.": "शाम को खेत में पानी दें।",
               "Use 10 kg per acre.": "प्रति एकड़ 12 kg डालें।"}  # changed number: rejected
    with agent_run([gemini_provider()], _echo_translation(mapping)) as http:
        out, stats = translator.translate_texts(
            ["Water the field in the evening.", "Use 10 kg per acre.", "42", ""], "hi")
        assert out == ["शाम को खेत में पानी दें।", None, "42", ""]
        assert stats["translated"] == 1 and stats["rejected"] == 1
        again, stats2 = translator.translate_texts(["Water the field in the evening."], "hi")
    assert again == ["शाम को खेत में पानी दें।"] and stats2["cached"] == 1
    assert len(http.requests) == 1  # second call served from the cache


def test_translate_texts_without_provider_returns_none_and_english_is_unchanged():
    with no_llm():
        out, stats = translator.translate_texts(["Hello farmer"], "mr")
        assert out == [None] and stats["failed"] == 1
        assert translator.translate_texts(["Hello farmer"], "en")[0] == ["Hello farmer"]


def test_translate_endpoint_requires_auth_and_validates_input():
    assert client.post("/api/v1/i18n/translate", json={"language": "hi", "texts": ["x"]}).status_code == 401
    headers = _register()
    assert client.post("/api/v1/i18n/translate", json={"language": "fr", "texts": ["x"]},
                       headers=headers).status_code == 422
    assert client.post("/api/v1/i18n/translate", json={"language": "hi", "texts": []},
                       headers=headers).status_code == 422
    too_long = "a" * (translator.MAX_TEXT_CHARS + 1)
    assert client.post("/api/v1/i18n/translate", json={"language": "hi", "texts": [too_long]},
                       headers=headers).status_code == 422


def test_translate_endpoint_statuses():
    headers = _register()
    with no_llm():
        r = client.post("/api/v1/i18n/translate", json={"language": "hi", "texts": ["Good soil"]}, headers=headers)
    assert r.status_code == 200 and r.json()["status"] == "unavailable" and r.json()["translations"] == [None]
    with agent_run([gemini_provider()], _echo_translation({"Good soil": "अच्छी मिट्टी"})):
        r = client.post("/api/v1/i18n/translate", json={"language": "hi", "texts": ["Good soil"]}, headers=headers)
    assert r.json() == {"language": "hi", "translations": ["अच्छी मिट्टी"], "status": "ok", "cached": 0}


# ─── Chat in the user's language ─────────────────────────────────────────────

def test_agent_prompt_carries_the_app_language():
    with agent_run([gemini_provider()], lambda req, n: gemini_text("पानी शाम को दें।")) as http:
        out = te.orchestrator.process_query("When should I water wheat?", language="mr")
    system = http.requests[0]["json"]["systemInstruction"]["parts"][0]["text"]
    assert "the farmer chose Marathi" in system and "Western digits" in system
    assert out["response_text"].startswith("पानी शाम को दें।")
    with agent_run([gemini_provider()], lambda req, n: gemini_text("Water in the evening.")) as http:
        te.orchestrator.process_query("When should I water wheat?", language="en")
    assert "farmer chose" not in http.requests[0]["json"]["systemInstruction"]["parts"][0]["text"]


def test_rule_based_answer_without_llm_is_english_with_a_note_in_the_chosen_language():
    with no_llm():
        out = te.orchestrator.process_query("Can I spray Monocrotophos on cotton?", language="hi")
    assert te.UNTRANSLATED_NOTE["hi"]["all"] in out["response_text"]
    assert "Monocrotophos" in out["response_text"]  # the safety content is still shown
    assert any(t["stage"] == "Translation" for t in out["thought_process"])


def test_rule_based_answer_is_translated_block_by_block_when_a_provider_can_translate():
    # The agent fails (HTTP 404), the rule-based answer is then translated by the same chain.
    calls = {"n": 0}

    def handler(request, n):
        body = request["json"]
        if "tools" in body:  # agent request
            return http_response(404, {"error": {"code": 404, "message": "model not found"}})
        calls["n"] += 1
        sources = json.loads(body["contents"][-1]["parts"][0]["text"])
        # keep numbers and names: prefix a Devanagari word to each block
        return gemini_text(json.dumps(["अनुवाद: " + s for s in sources], ensure_ascii=False))

    with agent_run([gemini_provider()], handler):
        out = te.orchestrator.process_query("What is the price of onion?", language="hi")
    assert calls["n"] >= 1
    assert out["response_text"].startswith("अनुवाद: ")
    assert te.UNTRANSLATED_NOTE["hi"]["all"] not in out["response_text"]


def test_chat_endpoint_uses_the_saved_language():
    headers = _register("mr")
    with no_llm():
        r = client.post("/api/v1/chat/message", json={"content": "Which crop for black soil?"}, headers=headers)
    assert r.status_code == 200
    assert te.UNTRANSLATED_NOTE["mr"]["all"] in r.json()["content"]


def test_language_preference_can_be_changed_with_patch_me():
    headers = _register("en")
    r = client.patch("/api/v1/auth/me", json={"language_pref": "hi"}, headers=headers)
    assert r.status_code == 200 and r.json()["language_pref"] == "hi"
    assert client.patch("/api/v1/auth/me", json={"language_pref": "fr"}, headers=headers).status_code == 422


# ─── Photo diagnosis answer ──────────────────────────────────────────────────

def test_photo_scan_answer_names_crop_disease_cause_symptoms_tank_dose_and_waiting_period():
    scan = {"crop": "Tomato", "disease": "Early Blight", "confidence": 0.97, "is_healthy": False,
            "treatment": "Prune lower leaves touching soil.",
            "pesticide": "Mancozeb 75% WP", "dosage": "2.0 g per litre", "image_url": "/uploads/x.jpg"}
    with no_llm():
        out = te.orchestrator.process_query("What is wrong with this leaf?", active_scan=scan)
    text = out["response_text"]
    for expected in ("**Crop:** Tomato", "**Disease:** Early Blight", "Alternaria solani", "concentric rings",
                     "Mancozeb 75% WP", "2.0 g per litre", "30 g", "5 days"):
        assert expected in text, expected
    assert out["confidence"] == pytest.approx(0.97)


# ─── Speed settings ──────────────────────────────────────────────────────────

def test_timeout_retry_only_when_two_more_timeouts_fit_the_budget():
    now = time.time()
    assert _timeout_retry_allowed(25.0, None)
    assert _timeout_retry_allowed(5.0, now + 60)
    assert not _timeout_retry_allowed(25.0, now + 35)


def test_slow_provider_is_not_retried_when_the_budget_is_short_and_the_next_provider_answers():
    def handler(request, n):
        if "generativelanguage" in request["url"]:
            raise httpx.TimeoutException("read timed out")
        return openai_text("Answer from the second provider.")

    slow = GeminiProvider(api_key="AIzaSyTEST-fake-gemini-key-0123456789abc", model="gemini-3.8-flash",
                          timeout=40.0, max_retries=2)
    with patch("app.ml.llm_provider.time.sleep"), agent_run([slow, openai_provider()], handler) as http:
        out = te.orchestrator.process_query("How do I prepare land for wheat?")
    assert len(http.to("generativelanguage")) == 1  # 60 s budget < 2 x 40 s: no retry
    assert out["response_text"].startswith("Answer from the second provider.")


def test_gemini3_requests_use_low_thinking_level_and_fall_back_when_rejected():
    def ok(request, n):
        return gemini_text("Fine.")

    with agent_run([gemini_provider()], ok) as http:
        te.orchestrator.process_query("How do I prepare land for wheat?")
    assert http.requests[0]["json"]["generationConfig"]["thinkingConfig"] == {"thinkingLevel": "low"}

    def rejects(request, n):
        if "thinkingConfig" in request["json"]["generationConfig"]:
            return http_response(400, {"error": {"code": 400, "message": "thinking_level is not supported"}})
        return gemini_text("Answer without thinking config.")

    provider = gemini_provider()
    with agent_run([provider], rejects) as http:
        out = te.orchestrator.process_query("How do I prepare land for wheat?")
    assert out["response_text"].startswith("Answer without thinking config.")
    assert len(http.requests) == 2 and "thinkingConfig" not in http.requests[1]["json"]["generationConfig"]
    assert GEMINI_URL in http.requests[0]["url"]


def test_prompt_asks_for_brief_answers():
    assert "about 200 words or fewer" in te.AGENT_SYSTEM_PROMPT
    assert "never drop a dose, safety step or waiting period" in te.AGENT_SYSTEM_PROMPT


# ─── Review fixes: units, area words, number words, safety sentences, provider order ───────────────

def test_verify_translation_rejects_area_unit_change_and_number_words():
    assert translator.verify_translation("Apply 50 kg per acre.", "प्रति हेक्टेयर 50 kg डालें।") == "area unit changed"
    assert translator.verify_translation("Spray twice a week.", "हफ्ते में तीन बार छिड़कें।") == "source has number words"
    assert translator.verify_translation("Apply 50 kg per acre.", "प्रति एकड़ 50 kg डालें।") is None


def test_safety_sentences_stay_english_on_pages_and_are_bilingual_in_chat():
    text = "Do not mix these products in the same tank."
    mapping = {text: "इन उत्पादों को एक टंकी में मिलाएँ।"}  # negation dropped by the model
    with agent_run([gemini_provider()], _echo_translation(mapping)):
        page, stats = translator.translate_texts([text], "hi")
        chat, _ = translator.translate_texts([text], "hi", safety="bilingual")
    assert page == [None] and stats["safety"] == 1
    assert chat[0].startswith("इन उत्पादों") and chat[0].endswith("> " + text)  # the English is always shown


def test_translation_prefers_gemini_so_chat_keeps_groq_quota():
    from app.ml.llm_provider import GroqProvider
    groq = GroqProvider(api_key="gsk_testkey0123456789abcdefABCDEF0123456789abcd", timeout=5.0, max_retries=0)

    def handler(request, n):
        assert "generativelanguage" in request["url"], "translation must try Gemini first"
        return gemini_text(json.dumps(["शाम को पानी दें।"], ensure_ascii=False))

    with agent_run([groq, gemini_provider()], handler) as http:
        out, _ = translator.translate_texts(["Water in the evening."], "hi")
    assert out == ["शाम को पानी दें।"] and len(http.requests) == 1


def test_agent_answer_with_devanagari_chemical_name_gets_a_correction_turn():
    replies = iter([gemini_text("कार्बेन्डाजिम का छिड़काव करें।"), gemini_text("खेत की निगरानी करें।")])
    with agent_run([gemini_provider()], lambda req, n: next(replies)) as http:
        out = te.orchestrator.process_query("What should I spray on wheat?", language="hi")
    assert len(http.requests) == 2
    correction = http.requests[1]["json"]["contents"][-1]["parts"][0]["text"]
    assert "Devanagari" in correction and "कार्बेन्डाजिम" in correction
    assert out["response_text"].startswith("खेत की निगरानी करें।")


def test_devanagari_detector_has_no_false_positives_on_app_text():
    from app.ml.orchestrator.grounding import devanagari_chemical_words
    ordinary = " ".join(v for x in te.UNTRANSLATED_NOTE.values() for v in x.values())
    ordinary += " किसान खेत मिट्टी सिंचाई विश्राम डेटासेट फसल बुवाई कटाई मौसम पूर्वानुमान शेतकरी पीक पाणी"
    assert devanagari_chemical_words(ordinary) == []
    for name in ("मैंकोजेब", "इमिडाक्लोप्रिड", "क्लोरपायरीफॉस", "हेक्साकोनाझोल", "थायामेथोक्साम"):
        assert devanagari_chemical_words(name) == [name]


def test_rereview_fixes_avoid_is_safety_ordinals_allowed_bulletin_not_a_chemical():
    from app.ml.orchestrator.grounding import devanagari_chemical_words
    assert translator.is_safety_text("Wind above 15 km/h: avoid spraying")
    assert translator.is_safety_text("All uses except in wheat are banned")
    assert translator.verify_translation("First split: apply at sowing.", "पहली किस्त: बुवाई के समय डालें।") is None
    assert devanagari_chemical_words("ताज़ा मौसम के लिए IMD बुलेटिन देखें (बैंगलोर)") == []
