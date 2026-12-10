"""
AgriMind AI — LLM Provider Chain Test Suite (Groq first, Gemini fallback, rate-limit cooldown)
Validates:
1. Groq (OpenAI-compatible API): request fields, a full tool round trip, no reasoning echo, failures.
2. The provider chain: LLM_PROVIDER_ORDER parsing, OpenAI (paid) only when named, unknown names.
3. HTTP 429 cooldown: retry-after / RetryInfo / per-day quota delays, skipping while cooling, recovery.
4. Placeholder API keys never count as configured; Groq and Google "AQ." keys are redacted.
5. The startup status lists the chain and each key's state without printing any key.

No network: every LLM HTTP call is mocked with patch("httpx.Client.post"). Run from backend/:
    python -m pytest test_llm_providers.py -v
Side effects: the throwaway test DB only (testing_env); test_config_parsing starts a short Python
subprocess that imports app.config with controlled environment variables.
"""

import copy
import json
import logging
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

import testing_env  # noqa: F401  (must precede app imports: throwaway DB, no LLM keys)
import app.main as app_main
from app.config import GROQ_MAX_COMPLETION_TOKENS, LLM_MAX_OUTPUT_TOKENS
from app.ml import llm_provider as lp
from app.ml.llm_provider import GeminiProvider, GroqProvider, LLMService, OpenAIProvider, sanitize_error
from app.ml.orchestrator import thinking_engine as te
from app.ml.orchestrator.agent_tools import TOOL_LABELS


class FakeClock:
    """Stands in for llm_provider._cooldown_clock: time moves only when a test calls advance()."""

    def __init__(self, start: float = 1000.0):
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


# ─── Constants & Helpers ─────────────────────────────────────────────────────

GROQ_KEY = "gsk_TESTfakeGroqKey0123456789abcdefGHIJKLMNOPqrstuvw01"
GEMINI_KEY = "AIzaSyTEST-fake-gemini-key-0123456789abc"
OPENAI_KEY = "sk-test-FAKE-openai-key-0123456789abcdef"
GROQ_MODEL = "openai/gpt-oss-120b"
GEMINI_MODEL = "gemini-3.8-flash"
GROQ_URL = f"{lp.GROQ_BASE_URL}/chat/completions"
BACKEND_DIR = Path(__file__).resolve().parent


def http_response(status_code, body=None, headers=None):
    """A stand-in for httpx.Response with status_code, headers, json() and text."""
    resp = MagicMock()
    resp.status_code = status_code
    resp.headers = dict(headers or {})
    resp.json.return_value = body
    resp.text = json.dumps(body) if body is not None else ""
    return resp


def chat_reply(message, finish_reason="stop", usage=None):
    body = {"choices": [{"index": 0, "message": message, "finish_reason": finish_reason}]}
    if usage:
        body["usage"] = usage
    return http_response(200, body)


def chat_text(text):
    return chat_reply({"role": "assistant", "content": text})


def gemini_text(text):
    return http_response(200, {"candidates": [{"content": {"role": "model", "parts": [{"text": text}]},
                                               "finishReason": "STOP"}]})


def is_gemini(request):
    return "generativelanguage" in request["url"]


class HTTPRecorder:
    """Replaces httpx.Client.post: deep-copies every request and replies via handler(request, n)."""

    def __init__(self, handler):
        self.handler = handler
        self.requests = []

    def __call__(self, url, **kwargs):
        request = {"url": str(url), "headers": dict(kwargs.get("headers") or {}),
                   "json": copy.deepcopy(kwargs.get("json"))}
        self.requests.append(request)
        return self.handler(request, len(self.requests))


def groq_provider(max_retries=0, **kwargs):
    kwargs.setdefault("reasoning_effort", "low")
    return GroqProvider(api_key=GROQ_KEY, model=GROQ_MODEL, timeout=5.0, max_retries=max_retries, **kwargs)


def gemini_provider(max_retries=0):
    return GeminiProvider(api_key=GEMINI_KEY, model=GEMINI_MODEL, timeout=5.0, max_retries=max_retries)


def run_chat(service, handler, *questions):
    """Run questions through the orchestrator with `service` as its provider chain and mocked HTTP."""
    recorder = HTTPRecorder(handler)
    with patch.object(te, "llm_service", service), patch("httpx.Client.post", side_effect=recorder):
        outs = [te.orchestrator.process_query(q) for q in questions]
    return recorder, outs


def thought_details(out, stage_prefix):
    return [t["detail"] for t in out["thought_process"] if t["stage"].startswith(stage_prefix)]


# ─── 1. Groq Requests & Round Trip ───────────────────────────────────────────

def test_groq_tool_round_trip_sends_groq_fields_and_never_echoes_reasoning():
    assistant_turn = {
        "role": "assistant", "content": None,
        "reasoning": "internal reasoning that must never be sent back",
        "tool_calls": [{"id": "call_wheat_1", "type": "function",
                        "function": {"name": "fertilizer_plan", "arguments": '{"crop":"wheat","area_acres":3}'}}],
    }
    pristine_calls = copy.deepcopy(assistant_turn["tool_calls"])

    def handler(request, n):
        if n == 1:
            return chat_reply(assistant_turn, "tool_calls")
        return chat_text("Use the urea and DAP bags from the ICAR plan.\nFOLLOW_UPS: Split schedule? | Bio-fertilizer?")

    http, (out,) = run_chat(LLMService(providers=[groq_provider()]), handler,
                            "How many bags of urea for 3 acres of wheat?")

    assert len(http.requests) == 2
    for request in http.requests:
        body = request["json"]
        assert request["url"] == GROQ_URL
        assert request["headers"]["Authorization"] == f"Bearer {GROQ_KEY}"
        assert GROQ_KEY not in json.dumps(body)
        assert body["model"] == GROQ_MODEL
        assert body["max_completion_tokens"] == min(LLM_MAX_OUTPUT_TOKENS, GROQ_MAX_COMPLETION_TOKENS)
        assert body["reasoning_effort"] == "low" and body["include_reasoning"] is False
        assert body["parallel_tool_calls"] is False and body["tool_choice"] == "auto"
        for unsupported in ("max_tokens", "reasoning_format", "logprobs", "logit_bias", "top_logprobs", "n"):
            assert unsupported not in body
        assert body["messages"][0]["role"] == "system"
        assert all("name" not in m for m in body["messages"])  # Groq rejects messages[].name

    messages = http.requests[1]["json"]["messages"]
    assert messages[-2] == {"role": "assistant", "content": None, "tool_calls": pristine_calls}  # no reasoning
    tool_message = messages[-1]
    assert set(tool_message) == {"role", "tool_call_id", "content"}
    assert tool_message["role"] == "tool" and tool_message["tool_call_id"] == "call_wheat_1"
    result = json.loads(tool_message["content"])
    assert tool_message["content"] == json.dumps(result, ensure_ascii=False, separators=(",", ":"))  # compact
    assert result["status"] == "ok" and result["crop"] == "Wheat" and result["area_acres"] == 3

    assert out["response_text"] == "Use the urea and DAP bags from the ICAR plan."
    assert out["suggested_actions"] == ["Split schedule?", "Bio-fertilizer?"]
    assert TOOL_LABELS["fertilizer_plan"] in out["models_used"]
    assert out["models_used"][-1] == f"LLM (Groq: {GROQ_MODEL})"
    assert not thought_details(out, "AI language model not used")


def test_groq_without_reasoning_effort_sends_no_reasoning_or_tool_fields():
    http = HTTPRecorder(lambda request, n: chat_text("Plain answer."))
    with patch("httpx.Client.post", side_effect=http):
        res = groq_provider(reasoning_effort="").generate([{"role": "user", "content": "Hi"}])

    body = http.requests[0]["json"]
    assert res.success and res.content == "Plain answer." and res.provider == "groq"
    for absent in ("reasoning_effort", "include_reasoning", "tools", "tool_choice", "parallel_tool_calls"):
        assert absent not in body


def test_openai_requests_carry_no_groq_only_fields():
    http = HTTPRecorder(lambda request, n: chat_text("ok"))
    tool = {"name": "get_growth_guide", "description": "d", "parameters": {"type": "object", "properties": {}}}
    with patch("httpx.Client.post", side_effect=http):
        OpenAIProvider(api_key=OPENAI_KEY, model="gpt-6-luna", timeout=5.0, max_retries=0).generate(
            [{"role": "user", "content": "Hi"}], tools=[tool])

    body = http.requests[0]["json"]
    assert http.requests[0]["url"] == "https://api.openai.com/v1/chat/completions"
    assert body["max_completion_tokens"] == LLM_MAX_OUTPUT_TOKENS
    for absent in ("reasoning_effort", "include_reasoning", "parallel_tool_calls"):
        assert absent not in body


def test_groq_answer_cut_off_at_the_token_limit_is_not_shown_and_gemini_answers():
    def handler(request, n):
        if is_gemini(request):
            return gemini_text("Complete answer from Gemini.")
        return chat_reply({"role": "assistant", "content": "Half an answer about whe"}, "length")

    http, (out,) = run_chat(LLMService(providers=[groq_provider(), gemini_provider()]), handler,
                            "How do I grow wheat?")

    assert out["response_text"] == "Complete answer from Gemini."
    assert "Half an answer" not in json.dumps(out, ensure_ascii=False)
    assert "output token limit" in " ".join(thought_details(out, "LLM call 1 (Groq)"))


def test_groq_400_malformed_tool_call_is_not_retried_and_gemini_answers(caplog):
    caplog.set_level(logging.DEBUG)

    def handler(request, n):
        if is_gemini(request):
            return gemini_text("Gemini answer.")
        return http_response(400, {"error": {
            "message": f"Failed to call a function. Please adjust your prompt. (key {GROQ_KEY})",
            "type": "invalid_request_error", "code": "tool_use_failed", "failed_generation": "{bad"}})

    with patch("app.ml.llm_provider.time.sleep") as sleep:
        http, (out,) = run_chat(LLMService(providers=[groq_provider(max_retries=2), gemini_provider()]), handler,
                                "Which crop suits black soil in kharif?")

    assert len([r for r in http.requests if not is_gemini(r)]) == 1  # no retry of a 400
    sleep.assert_not_called()
    assert out["response_text"] == "Gemini answer."
    assert "Groq HTTP 400" in " ".join(thought_details(out, "LLM call 1 (Groq)"))
    assert GROQ_KEY not in json.dumps(out, ensure_ascii=False)
    assert GROQ_KEY not in caplog.text


def test_token_usage_is_logged_at_debug_level_without_the_key(caplog):
    caplog.set_level(logging.DEBUG, logger="agrimind.llm")
    usage = {"prompt_tokens": 2400, "completion_tokens": 310, "total_tokens": 2710}
    with patch("httpx.Client.post", return_value=chat_reply({"role": "assistant", "content": "ok"}, usage=usage)):
        groq_provider().generate([{"role": "user", "content": "Hi"}])

    assert "Groq token usage" in caplog.text and "2400" in caplog.text
    assert GROQ_KEY not in caplog.text


# ─── 2. Provider Chain & Configuration ───────────────────────────────────────

def test_chain_follows_the_order_and_never_adds_openai_unless_named():
    assert [p.name for p in LLMService(order=["groq", "gemini"]).providers] == ["groq", "gemini"]
    assert [p.name for p in LLMService(order=[" Gemini ", "groq", "gemini"]).providers] == ["gemini", "groq"]

    service = LLMService(order=["groq", "openai", "bard"])
    status = service.get_status()
    assert [p.name for p in service.providers] == ["groq", "openai"]
    assert service.unknown_names == ["bard"] and status["unknown_names"] == ["bard"]
    assert [(p["name"], p["paid"]) for p in status["providers"]] == [("groq", False), ("openai", True)]

    # Cooldowns only remove providers: with both free providers cooling, nothing (no paid one) is used.
    groq, gemini = groq_provider(), gemini_provider()
    free_chain = LLMService(providers=[groq, gemini])
    groq.start_cooldown(60)
    gemini.start_cooldown(60)
    assert free_chain.providers_in_order() == []


def test_config_parsing_of_the_provider_order_and_groq_settings():
    def config_values(**env):
        child_env = {k: v for k, v in os.environ.items()
                     if k not in ("LLM_PROVIDER_ORDER", "LLM_PROVIDER", "LLM_FALLBACK_ENABLED", "GROQ_BASE_URL",
                                  "GROQ_REASONING_EFFORT", "GROQ_MAX_COMPLETION_TOKENS")}
        child_env.update(env)
        code = ("import json; from app import config as c; print(json.dumps([c.LLM_PROVIDER_ORDER, "
                "c.LEGACY_LLM_SETTINGS_PRESENT, c.GROQ_BASE_URL, c.GROQ_REASONING_EFFORT, "
                "c.GROQ_MAX_COMPLETION_TOKENS]))")
        done = subprocess.run([sys.executable, "-c", code], cwd=BACKEND_DIR, env=child_env,
                              capture_output=True, text=True, timeout=120, check=False)
        assert done.returncode == 0, done.stderr
        return json.loads(done.stdout.strip().splitlines()[-1])

    default_url = "https://api.groq.com/openai/v1"
    # Legacy settings from the old template are reported, not honoured: Groq stays first.
    assert config_values(LLM_PROVIDER="openai", LLM_FALLBACK_ENABLED="true") == [
        ["groq", "gemini"], ["LLM_PROVIDER", "LLM_FALLBACK_ENABLED"], default_url, "low", 1024]
    assert config_values(LLM_PROVIDER_ORDER="")[0] == ["groq", "gemini"]
    assert config_values(LLM_PROVIDER_ORDER=" Gemini, groq ,gemini,")[0] == ["gemini", "groq"]
    # The key is sent to GROQ_BASE_URL, so a non-https URL is ignored.
    assert config_values(GROQ_BASE_URL="http://example.test/v1")[2] == default_url
    assert config_values(GROQ_BASE_URL="https://proxy.example.test/openai/v1/")[2] == \
        "https://proxy.example.test/openai/v1"
    assert [config_values(GROQ_REASONING_EFFORT=v)[3] for v in ("", "HIGH", "none", "max")] == \
        ["low", "high", "", "low"]
    assert config_values(GROQ_MAX_COMPLETION_TOKENS="")[4] == 1024
    assert config_values(GROQ_MAX_COMPLETION_TOKENS="100")[4] == 256


# ─── 3. Rate-Limit Cooldown ──────────────────────────────────────────────────

def _gemini_quota_429(quota_id):
    return {"error": {
        "code": 429, "status": "RESOURCE_EXHAUSTED",
        "message": "You exceeded your current quota. Please retry in 17.379s.",
        "details": [
            {"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [
                {"quotaMetric": "generativelanguage.googleapis.com/generate_content_free_tier_requests",
                 "quotaId": quota_id}]},
            {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "17s"},
        ]}}


@pytest.mark.parametrize("headers,body,seconds,daily", [
    ({"retry-after": "40"}, {"error": {"message": "Please try again in 17.5s."}}, 40.0, False),
    ({}, {"error": {"message": "Limit reached on tokens per minute (TPM). Please try again in 1m26.4s."}}, 86.4, False),
    ({}, _gemini_quota_429("GenerateRequestsPerMinutePerProjectPerModel-FreeTier"), 17.0, False),
    ({}, _gemini_quota_429("GenerateRequestsPerDayPerProjectPerModel-FreeTier"), 3600.0, True),
    ({"retry-after": "120"}, {"error": {"message": "Limit reached on requests per day (RPD)."}}, 120.0, True),
    ({}, {"error": {"message": "Quota exceeded"}}, 60.0, False),
    ({}, None, 60.0, False),
    ({"retry-after": "999999"}, None, 3600.0, False),
    ({"retry-after": "0"}, None, 1.0, False),
    ({"retry-after": "Wed, 21 Oct 2026 07:28:00 GMT"}, None, 60.0, False),
], ids=["header-wins", "groq-message", "gemini-per-minute", "gemini-per-day", "groq-rpd-header",
        "no-delay", "no-body", "capped-1h", "at-least-1s", "http-date"])
def test_rate_limit_cooldown_uses_the_providers_delay(headers, body, seconds, daily):
    assert lp._rate_limit_cooldown(http_response(429, body, headers)) == (pytest.approx(seconds), daily)


def test_groq_429_skips_groq_for_the_retry_after_delay_and_gemini_answers():
    groq, gemini = groq_provider(max_retries=2), gemini_provider()

    def handler(request, n):
        if is_gemini(request):
            return gemini_text("Gemini answered.")
        return http_response(429, {"error": {
            "message": "Rate limit reached on tokens per minute (TPM). Please try again in 17.5s.",
            "type": "tokens", "code": "rate_limit_exceeded"}}, headers={"retry-after": "40"})

    clock = FakeClock()  # cooldowns on a controlled clock: a slow machine must not shorten them
    with patch("app.ml.llm_provider.time.sleep") as sleep, patch("app.ml.llm_provider._cooldown_clock", clock):
        http, (first, second) = run_chat(LLMService(providers=[groq, gemini]), handler,
                                         "How much urea for 2 acres of wheat?", "And for 4 acres of wheat?")
        remaining = groq.cooldown_remaining()

    assert len([r for r in http.requests if not is_gemini(r)]) == 1  # one 429, no retry, then skipped
    sleep.assert_not_called()
    assert first["response_text"] == second["response_text"] == "Gemini answered."
    assert remaining == 40.0  # the retry-after header, not the 17.5 s in the text
    failure = " ".join(thought_details(first, "LLM call 1 (Groq)"))
    assert "Groq HTTP 429" in failure and "(rate limit; skipped for ≈" in failure
    assert not thought_details(first, "LLM provider skipped")
    skipped = thought_details(second, "LLM provider skipped")
    assert len(skipped) == 1
    match = re.fullmatch(r"Groq skipped — free quota cooling down \(≈(\d+) s\)\.", skipped[0])
    assert match and int(match.group(1)) == 40, skipped[0]
    for out in (first, second):
        assert out["models_used"][-1] == f"LLM (Gemini: {GEMINI_MODEL})"
        assert not any("OpenAI" in m for m in out["models_used"])


def test_provider_is_used_again_once_its_cooldown_ends():
    groq, gemini = groq_provider(), gemini_provider()
    service = LLMService(providers=[groq, gemini])
    limited = http_response(429, {"error": {"message": "Rate limit reached"}}, {"retry-after": "1"})
    # A 1-second retry-after is waited out once (short-wait retry); the retry is rate limited again,
    # so Groq cools down for 1 s and Gemini answers.
    groq_replies = iter([limited, limited, chat_text("Groq is back.")])

    def handler(request, n):
        return gemini_text("Gemini answered.") if is_gemini(request) else next(groq_replies)

    clock = FakeClock()  # a controlled clock: the run's own duration must not end the 1-second cooldown
    with patch("app.ml.llm_provider.time.sleep") as sleep, patch("app.ml.llm_provider._cooldown_clock", clock):
        http, (first,) = run_chat(service, handler, "How do I grow onion?")
        sleep.assert_called_once_with(1.0)
        assert first["response_text"] == "Gemini answered."
        assert [p.name for p in service.providers_in_order()] == ["gemini"]
        assert [p.name for p, _ in service.cooling_down()] == ["groq"]

        clock.advance(1.1)  # the 1-second cooldown (retry-after: 1) runs out
        assert [p.name for p in service.providers_in_order()] == ["groq", "gemini"]
        assert service.cooling_down() == []
        http, (second,) = run_chat(service, handler, "How do I grow onion?")
    assert second["response_text"] == "Groq is back."
    assert second["models_used"][-1] == f"LLM (Groq: {GROQ_MODEL})"
    assert not thought_details(second, "LLM provider skipped")


# ─── 3b. Short Rate-Limit Wait (live finding E) ──────────────────────────────

def test_short_429_mid_answer_waits_and_retries_once_keeping_the_tool_work():
    """Live finding E: round 3 got a 429 with retry-after 2 s after two tools had run, and the agent threw
    the work away. A short provider delay is now waited out once, with no cooldown."""
    groq = groq_provider()
    replies = iter([
        chat_reply({"role": "assistant", "content": None, "tool_calls": [
            {"id": "c1", "type": "function", "function": {"name": "get_growth_guide", "arguments": '{"crop": "rice"}'}}]},
            "tool_calls"),
        http_response(429, {"error": {"message": "Rate limit reached on tokens per minute (TPM)."}},
                      {"retry-after": "2"}),
        chat_text("Transplant rice seedlings after the nursery stage."),
    ])
    with patch("app.ml.llm_provider.time.sleep") as sleep:
        http, (out,) = run_chat(LLMService(providers=[groq]), lambda request, n: next(replies),
                                "When do I transplant rice?")

    sleep.assert_called_once_with(2.0)
    assert len(http.requests) == 3
    assert out["response_text"] == "Transplant rice seedlings after the nursery stage."
    assert TOOL_LABELS["get_growth_guide"] in out["models_used"]
    assert out["models_used"][-1] == f"LLM (Groq: {GROQ_MODEL})"
    assert groq.cooldown_remaining() == 0  # no cooldown after a successful short wait
    assert not thought_details(out, "AI language model not used")


def test_short_429_twice_cools_down_after_the_single_retry():
    groq = groq_provider(max_retries=2)
    limited = http_response(429, {"error": {"message": "Rate limit reached"}}, {"retry-after": "3"})
    http = HTTPRecorder(lambda request, n: limited)
    with patch("httpx.Client.post", side_effect=http), patch("app.ml.llm_provider.time.sleep") as sleep:
        res = groq.generate([{"role": "user", "content": "Hi"}], deadline=time.time() + 60)
    assert len(http.requests) == 2  # the first attempt and one short-wait retry; 429 never uses max_retries
    sleep.assert_called_once_with(3.0)
    assert not res.success and res.error_code == "http_429"
    assert 2.0 < groq.cooldown_remaining() <= 3.0


@pytest.mark.parametrize("headers,body,budget", [
    ({"retry-after": "40"}, {"error": {"message": "Rate limit reached"}}, 60),
    ({}, {"error": {"message": "Quota exceeded"}}, 60),
    ({"retry-after": "2"}, {"error": {"message": "Limit reached on requests per day (RPD)."}}, 60),
    ({"retry-after": "2"}, {"error": {"message": "Rate limit reached"}}, 4),
], ids=["long-retry-after", "unknown-delay", "per-day-quota", "budget-too-short"])
def test_long_unknown_or_unaffordable_429_is_not_retried_and_cools_down(headers, body, budget):
    groq = groq_provider(max_retries=2)
    http = HTTPRecorder(lambda request, n: http_response(429, body, headers))
    with patch("httpx.Client.post", side_effect=http), patch("app.ml.llm_provider.time.sleep") as sleep:
        res = groq.generate([{"role": "user", "content": "Hi"}], deadline=time.time() + budget)
    assert len(http.requests) == 1
    sleep.assert_not_called()
    assert res.error_code == "http_429" and groq.cooldown_remaining() > 0


def test_every_provider_cooling_down_gives_the_rule_based_answer_without_http():
    groq, gemini = groq_provider(), gemini_provider()
    groq.start_cooldown(30)
    gemini.start_cooldown(3600)
    with patch.object(te, "llm_service", LLMService(providers=[groq, gemini])), \
            patch("httpx.Client.post") as post:
        out = te.orchestrator.process_query("How much urea for 2 acres of wheat?")

    post.assert_not_called()
    skipped = thought_details(out, "LLM provider skipped")
    assert len(skipped) == 2 and skipped[0].startswith("Groq skipped") and skipped[1].startswith("Gemini skipped")
    assert "(≈60 min)" in skipped[1]
    reason = thought_details(out, "AI language model not used")
    assert reason and "cooling down after a rate limit" in reason[0]
    assert TOOL_LABELS["fertilizer_plan"] in out["models_used"]  # the deterministic fertilizer engine answered


def test_llm_service_generate_skips_cooling_providers():
    groq, gemini = groq_provider(), gemini_provider()
    service = LLMService(providers=[groq, gemini])
    groq.start_cooldown(60)

    http = HTTPRecorder(lambda request, n: gemini_text("Gemini only."))
    with patch("httpx.Client.post", side_effect=http):
        res = service.generate([{"role": "user", "content": "Hi"}])
    assert res.success and res.provider == "gemini" and all(is_gemini(r) for r in http.requests)

    gemini.start_cooldown(60)
    with patch("httpx.Client.post") as post:
        res = service.generate([{"role": "user", "content": "Hi"}])
        direct = groq.generate([{"role": "user", "content": "Hi"}])
    post.assert_not_called()
    assert not res.success and res.error_code == "cooling_down"
    assert direct.error_code == "cooling_down" and lp.public_error_text(direct) == "Groq skipped: quota cooling down"


def test_concurrent_cooldowns_keep_the_latest_end():
    provider = groq_provider()
    threads = [threading.Thread(target=provider.start_cooldown, args=(s,)) for s in (5, 50, 20, 3600, 1, 300)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert 3590.0 < provider.cooldown_remaining() <= 3600.0


# ─── 4. Placeholder Keys & Redaction ─────────────────────────────────────────

PROVIDER_FACTORIES = {"groq": GroqProvider, "gemini": GeminiProvider, "openai": OpenAIProvider}


@pytest.mark.parametrize("name", list(PROVIDER_FACTORIES))
@pytest.mark.parametrize("key", [
    "", "   ", "your_groq_api_key", "YOUR-API-KEY-HERE", "<GROQ_API_KEY>", "placeholder", "my-placeholder-key",
    "changeme", "CHANGE_ME", "xxx", "gsk_xxxxxxxxxxxxxxxxxxxxxxxx", "sk-XXXXXXXXXXXXXXXX",
    "AIzaSyXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
])
def test_placeholder_keys_do_not_count_as_configured(name, key):
    provider = PROVIDER_FACTORIES[name](api_key=key)
    assert provider.is_configured() is False
    assert provider.key_state() == ("missing" if not key.strip() else "placeholder")
    assert LLMService(providers=[provider]).providers_in_order() == []
    with patch("httpx.Client.post") as post:
        res = provider.generate([{"role": "user", "content": "Hi"}])
    post.assert_not_called()
    assert res.error_code == "not_configured"
    assert res.error == f"{name.upper()}_API_KEY is not configured" + (
        "." if not key.strip() else " (placeholder value).")  # names the setting, never echoes the value


@pytest.mark.parametrize("key", [
    GROQ_KEY, GEMINI_KEY, OPENAI_KEY,
    "gsk_" + "a1B2" * 6 + "xxx" + "Zq9" * 9,  # a random key that happens to contain "xxx"
    " " + GROQ_KEY + "\n",                    # surrounding whitespace is stripped
])
def test_real_looking_keys_count_as_configured(key):
    provider = GroqProvider(api_key=key)
    assert provider.is_configured() is True and provider.key_state() == "ok"
    assert provider.api_key == key.strip()


def test_groq_and_google_aq_keys_are_redacted_in_error_text():
    groq_key = "gsk_" + "A1b2C3d4" * 6
    aq_key = "AQ.Ab8RN6" + "x9Y8z7W6v5" * 3
    clean = sanitize_error(f"bad key {groq_key} and {aq_key} in an error", max_len=500)
    assert groq_key not in clean and aq_key not in clean
    assert "gsk_[REDACTED]" in clean and "AQ.[REDACTED]" in clean


# ─── 5. Startup Status ───────────────────────────────────────────────────────

def test_startup_status_lists_the_chain_and_key_state_but_never_a_key(capsys):
    placeholder = "your_groq_api_key_here"
    service = LLMService(providers=[GroqProvider(api_key=placeholder), GeminiProvider(api_key=GEMINI_KEY),
                                    OpenAIProvider(api_key="")])
    with patch.object(app_main, "llm_service", service):
        with TestClient(app_main.app):
            pass
    printed = capsys.readouterr().out

    assert "LLM provider order: groq, gemini, openai" in printed
    assert f"1. Groq ({lp.GROQ_MODEL}, free tier) — configured: no (placeholder value)" in printed
    assert f"2. Gemini ({lp.GEMINI_MODEL}, free tier) — configured: yes" in printed
    assert f"3. OpenAI ({lp.OPENAI_MODEL}, PAID API) — configured: no (no key)" in printed
    assert "No LLM API key configured" not in printed
    assert GEMINI_KEY not in printed and placeholder not in printed
