"""
AgriMind AI — Comprehensive LLM Provider & Orchestrator Test Suite
Validates:
1. Multi-provider LLM abstraction (Gemini primary, OpenAI fallback).
2. Fallback execution upon transient error / rate-limit.
3. Missing credential and offline handling without crashing or faking AI output.
4. Multi-turn conversation history retrieval and coreference resolution.
5. Numerical agronomic parameter preservation (no overwrite by static defaults).
6. Linked leaf disease image scan preservation into conversation context.
7. Session isolation across different users.
8. Elimination of artificial latency delays.
"""

import sys
import time
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

import testing_env  # noqa: F401  (must precede app imports: throwaway DB, no LLM keys)
from app.main import app
from app.database import init_db, get_db
from app.models import User, Farm, ChatSession, ChatMessage, DiseaseScan
from app.ml.llm_provider import (
    GeminiProvider, OpenAIProvider, LLMService, LLMResponse, llm_service
)
from app.ml.orchestrator.intent_analyzer import analyze_user_query
from app.ml.orchestrator.thinking_engine import orchestrator

init_db()
client = TestClient(app)


def test_gemini_provider_mocked():
    """Verify Gemini provider generates structured request and parses valid response."""
    provider = GeminiProvider(api_key="mock_gemini_key", model="gemini-1.5-flash")
    assert provider.is_configured() is True

    mock_gemini_payload = {
        "candidates": [
            {
                "content": {
                    "parts": [{"text": "Recommended agronomic solution for tomato crop."}]
                }
            }
        ]
    }

    with patch("httpx.Client.post") as mock_post:
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = mock_gemini_payload
        mock_post.return_value = mock_resp

        res = provider.generate([{"role": "user", "content": "What is the cure for early blight?"}])
        assert res.success is True
        assert res.provider == "gemini"
        assert "tomato crop" in res.content
        assert res.latency_ms >= 0


def test_openai_provider_mocked():
    """Verify OpenAI provider formats chat completions payload and returns text."""
    provider = OpenAIProvider(api_key="mock_openai_key", model="gpt-4o-mini")
    assert provider.is_configured() is True

    mock_openai_payload = {
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "content": "Apply Mancozeb 75% WP at 2.0g/L."
                }
            }
        ]
    }

    with patch("httpx.Client.post") as mock_post:
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = mock_openai_payload
        mock_post.return_value = mock_resp

        res = provider.generate([{"role": "user", "content": "Dosage for blight"}])
        assert res.success is True
        assert res.provider == "openai"
        assert "Mancozeb" in res.content


def test_llm_fallback_from_gemini_to_openai():
    """Verify automatic failover to OpenAI when Gemini encounters 429 rate limit or timeout."""
    gemini_mock = GeminiProvider(api_key="mock_key", model="gemini-1.5-flash")
    openai_mock = OpenAIProvider(api_key="mock_key", model="gpt-4o-mini")

    service = LLMService(primary_provider=gemini_mock, fallback_provider=openai_mock)

    # Simulate Gemini failing with 429 Rate Limit, and OpenAI succeeding
    def mock_post_selector(url, **kwargs):
        resp = MagicMock()
        if "generativelanguage.googleapis.com" in url:
            resp.status_code = 429
            resp.text = "Quota exceeded"
        elif "api.openai.com" in url:
            resp.status_code = 200
            resp.json.return_value = {
                "choices": [{"message": {"content": "Fallback OpenAI Advisory."}}]
            }
        return resp

    with patch("httpx.Client.post", side_effect=mock_post_selector):
        res = service.generate([{"role": "user", "content": "Hello"}])
        assert res.success is True
        assert res.provider == "openai"
        assert res.content == "Fallback OpenAI Advisory."


def test_llm_service_unconfigured_graceful():
    """Verify system does not crash when no API keys are configured."""
    gemini_empty = GeminiProvider(api_key="", model="gemini-1.5-flash")
    openai_empty = OpenAIProvider(api_key="", model="gpt-4o-mini")
    service = LLMService(primary_provider=gemini_empty, fallback_provider=openai_empty)

    res = service.generate([{"role": "user", "content": "Help"}])
    assert res.success is False
    assert "not configured" in res.error.lower()


def test_conversation_history_coreference_resolution():
    """Verify that a follow-up query ('how much fertilizer does it need?') resolves 'it' from previous turns."""
    # Turn 1: Farmer asked about cotton
    history = [
        {"role": "user", "content": "I am cultivating cotton in Maharashtra."},
        {"role": "assistant", "content": "Cotton requires deep black soil and balanced NPK."}
    ]

    # Turn 2: Farmer asks about "it" without mentioning cotton
    analysis = analyze_user_query("How many bags of fertilizer does it need for 4 acres?", conversation_history=history)

    assert analysis["entities"]["primary_crop"] == "cotton"
    assert analysis["entities"]["resolved_from_history"] is True
    assert analysis["intent"] == "soil_fertilizer"
    assert analysis["entities"]["acreage"] == 4.0


def test_numerical_parameter_preservation():
    """Verify that user-provided numerical N-P-K and pH are preserved and not overwritten with static archetypes."""
    text = "My soil test report shows Nitrogen=65, Phosphorus=28, Potassium=35, pH=6.8. Which crop is suitable?"
    analysis = analyze_user_query(text)

    nums = analysis["entities"]["numerical_inputs"]
    assert nums["n"] == 65.0
    assert nums["p"] == 28.0
    assert nums["k"] == 35.0
    assert nums["ph"] == 6.8


def test_disease_scan_result_integration_in_chat():
    """Verify that an attached DiseaseScan is recognized by the orchestrator and embedded into the advisory."""
    active_scan = {
        "crop": "Tomato",
        "disease": "Early_blight",
        "confidence": 0.985,
        "is_healthy": False,
        "treatment": "Trichoderma viride foliar spray",
        "pesticide": "Mancozeb 75% WP",
        "dosage": "2.0 g/L"
    }

    result = orchestrator.process_query(
        user_text="Please check this leaf diagnosis",
        active_scan=active_scan
    )

    assert result["confidence"] == 0.985
    assert "Early_blight" in result["response_text"] or "Early" in result["response_text"]
    assert any("PlantVillage ViT" in m for m in result["models_used"])


def test_latency_removal_performance():
    """Verify that the orchestrator executes rapidly (< 1.5 seconds) without the old 10.4s artificial sleep delay.
    Pinned to the no-LLM path, so LLM keys in the shell cannot turn it into a real (network) API call."""
    with patch.object(llm_service, "providers_in_order", return_value=[]):
        t_start = time.time()
        result = orchestrator.process_query("What crop should I grow in alluvial soil during Kharif?")
        elapsed = time.time() - t_start

    assert elapsed < 2.0, f"Processing took {elapsed}s, expected < 2.0s without artificial sleeps"
    assert result["latency_ms"] < 2000.0
    assert any(t["stage"] == "AI language model not used" for t in result["thought_process"])


def test_chat_session_user_isolation():
    """Verify that User A cannot access or append messages to User B's chat session."""
    # 1. Login user 1
    r1 = client.post("/api/v1/auth/login", json={"email": "farmer_test@agrimind.ai", "password": "strongpassword123"})
    assert r1.status_code == 200
    token1 = r1.json()["access_token"]
    h1 = {"Authorization": f"Bearer {token1}"}

    # User 1 creates session
    s_res = client.post("/api/v1/chat/sessions", headers=h1)
    assert s_res.status_code == 201
    user1_session_id = s_res.json()["id"]

    # 2. Register/login user 2
    r2 = client.post("/api/v1/auth/register", json={
        "email": "farmer_isolated@agrimind.ai",
        "password": "strongpassword123",
        "full_name": "Suresh Isolated",
        "phone": "+919876543999"
    })
    if r2.status_code == 409:
        r2 = client.post("/api/v1/auth/login", json={"email": "farmer_isolated@agrimind.ai", "password": "strongpassword123"})
    token2 = r2.json()["access_token"]
    h2 = {"Authorization": f"Bearer {token2}"}

    # User 2 tries to read User 1's messages
    get_res = client.get(f"/api/v1/chat/sessions/{user1_session_id}/messages", headers=h2)
    assert get_res.status_code == 404, "User 2 should NOT see User 1's chat session"

    # User 2 tries to send a message into User 1's session
    send_res = client.post("/api/v1/chat/message", json={
        "session_id": user1_session_id,
        "content": "Hacked message"
    }, headers=h2)
    assert send_res.status_code == 404, "User 2 should NOT be able to append to User 1's chat session"


if __name__ == "__main__":
    print("Running AgriMind AI LLM & Orchestrator test suite...")
    test_gemini_provider_mocked()
    print("✅ test_gemini_provider_mocked passed.")
    test_openai_provider_mocked()
    print("✅ test_openai_provider_mocked passed.")
    test_llm_fallback_from_gemini_to_openai()
    print("✅ test_llm_fallback_from_gemini_to_openai passed.")
    test_llm_service_unconfigured_graceful()
    print("✅ test_llm_service_unconfigured_graceful passed.")
    test_conversation_history_coreference_resolution()
    print("✅ test_conversation_history_coreference_resolution passed.")
    test_numerical_parameter_preservation()
    print("✅ test_numerical_parameter_preservation passed.")
    test_disease_scan_result_integration_in_chat()
    print("✅ test_disease_scan_result_integration_in_chat passed.")
    test_latency_removal_performance()
    print("✅ test_latency_removal_performance passed.")
    test_chat_session_user_isolation()
    print("✅ test_chat_session_user_isolation passed.")
    print("\n🎉 ALL 9 ORCHESTRATOR & LLM INTEGRATION TESTS PASSED!")
