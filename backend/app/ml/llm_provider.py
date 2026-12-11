"""
AgriMind AI — Resilient Multi-Provider LLM Service
Provider-neutral chat and tool (function) calling over raw REST, with an ordered provider chain
(LLM_PROVIDER_ORDER, default "groq,gemini"): Groq (OpenAI-compatible API, free plan) first, Google
Gemini (free tier) as fallback. OpenAI (paid) is used only when it is listed in the order.
Timeouts, key redaction and bounded retries apply to every provider.

Retries: only transient failures (HTTP 500/502/503/504 and timeouts) are retried, with a short
backoff and never after the last attempt. HTTP 429 (rate limit or quota): when the provider asks
for a short wait (retry-after / RetryInfo delay of at most SHORT_RATE_LIMIT_WAIT_SECONDS, not a
per-day quota) and the time budget covers the wait plus a request, the call waits that long and
retries once, with no cooldown. Otherwise (or if the retry is also rate limited) it is not retried:
the provider is put in a cooldown (the provider's delay, else 60 s; a per-day quota or any delay is
capped at 1 hour) and LLMService.providers_in_order() skips it until the cooldown ends, so the next
free provider answers. A cooldown never adds a paid provider.
An optional `deadline` (time.time() value) caps every attempt's timeout and skips retries that
cannot fit in the remaining time budget.
"""

import json
import math
import re
import threading
import time
import logging
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple

import httpx

from app.config import (
    LLM_PROVIDER_ORDER,
    LEGACY_LLM_SETTINGS_PRESENT,
    GROQ_API_KEY,
    GROQ_MODEL,
    GROQ_BASE_URL,
    GROQ_REASONING_EFFORT,
    GROQ_MAX_COMPLETION_TOKENS,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    GEMINI_THINKING_LEVEL,
    OPENAI_API_KEY,
    OPENAI_MODEL,
    LLM_TIMEOUT_SECONDS,
    LLM_MAX_RETRIES,
    LLM_MAX_OUTPUT_TOKENS,
)

logger = logging.getLogger("agrimind.llm")

OPENAI_BASE_URL = "https://api.openai.com/v1"
FREE_PROVIDERS = frozenset({"groq", "gemini"})

# ─── Rate-Limit Cooldown ─────────────────────────────────────────────────────
COOLDOWN_DEFAULT_SECONDS = 60.0  # HTTP 429 without a retry delay
COOLDOWN_MAX_SECONDS = 3600.0    # cap for any delay; also used for an exhausted per-day quota
# Clock for rate-limit cooldowns (a module attribute so tests can control time without patching the
# process-wide time.monotonic).
_cooldown_clock = time.monotonic
_COOLDOWN_LOCK = threading.Lock()  # guards every provider's _cooldown_until (requests run in threads)
_DAILY_QUOTA = re.compile(r"per[\s_-]?day|perday|\b(?:rpd|tpd)\b|daily", re.IGNORECASE)
_RETRY_IN_TEXT = re.compile(r"(?:retry|try again) in ([0-9][0-9hms.]*)", re.IGNORECASE)
_DURATION_PART = re.compile(r"(\d+(?:\.\d+)?)(ms|h|m|s)?")

PROVIDER_DISPLAY_NAMES = {"groq": "Groq", "gemini": "Gemini", "openai": "OpenAI"}
_RETRY_BACKOFF_SECONDS = 0.5  # multiplied by the attempt number
_MIN_ATTEMPT_SECONDS = 0.5    # a retry is skipped unless at least this much budget remains after the backoff
# HTTP 429 with a short provider delay (Groq's per-minute token window often says retry-after 1-3 s):
# waiting it out once keeps the work of earlier agent rounds. The retry also needs this much budget left
# after the wait, because a tool-calling request takes a few seconds.
# Groq's free 8K tokens-per-minute limit typically asks for 15-25 s; waiting that long keeps tool work
# already done in this answer (the budget check below still applies). Live-tested 2026-12-04.
SHORT_RATE_LIMIT_WAIT_SECONDS = 25.0
_SHORT_RATE_LIMIT_MIN_REQUEST_SECONDS = 5.0
# Gemini finish reasons that mean the candidate must not be used (it may hold partial or blocked text).
_GEMINI_FAILED_FINISH_REASONS = (
    "SAFETY", "RECITATION", "MALFORMED_FUNCTION_CALL", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII",
)

_ERROR_TEXT_MAX = 150
_SECRET_PATTERNS = [
    (re.compile(r"(?i)(key=)[^&\s\"']+"), r"\1[REDACTED]"),
    (re.compile(r"sk-[A-Za-z0-9_\-]{8,}"), "sk-[REDACTED]"),
    (re.compile(r"gsk_[A-Za-z0-9]{8,}"), "gsk_[REDACTED]"),       # Groq keys
    (re.compile(r"AIza[0-9A-Za-z_\-]{20,}"), "[REDACTED]"),
    (re.compile(r"AQ\.[A-Za-z0-9_\-]{10,}"), "AQ.[REDACTED]"),    # Google keys in the AQ. format
    (re.compile(r"(?i)(bearer\s+)[A-Za-z0-9_\-\.]{8,}"), r"\1[REDACTED]"),
]
_PLACEHOLDER_KEY_WORDS = ("placeholder", "changeme", "change_me", "change-me")


def _redact_key(key: str) -> str:
    """Safely redact secret keys for logging."""
    if not key or len(key) < 8:
        return "[NOT SET]"
    return f"{key[:4]}...{key[-4:]}"


def _looks_like_placeholder(key: Any) -> bool:
    """True when an API key setting is empty or still a template value, which must not count as configured:
    'your_...' / 'your-...', anything containing 'placeholder' or 'changeme' / 'change_me', a value wrapped
    in <...>, or one masked with x's ('sk-xxxxxxxx', 'xxx'). A mask is 3+ x's in a row with x making up at
    least a quarter of the value, so a real random key that happens to contain 'xxx' is still accepted."""
    if not isinstance(key, str) or not key.strip():
        return True
    value = key.strip()
    lowered = value.lower()
    if lowered.startswith(("your_", "your-", "your ")) or any(w in lowered for w in _PLACEHOLDER_KEY_WORDS):
        return True
    if value.startswith("<") and value.endswith(">"):
        return True
    return "xxx" in lowered and lowered.count("x") * 4 >= len(lowered)


def sanitize_error(text: Any, secret: str = "", max_len: int = _ERROR_TEXT_MAX) -> str:
    """Collapse whitespace, remove anything that looks like a credential, and truncate."""
    if not isinstance(text, str):
        text = "" if text is None else str(text)
    clean = " ".join(text.split())
    if secret and len(secret) >= 8:
        clean = clean.replace(secret, "[REDACTED]")
    for pattern, repl in _SECRET_PATTERNS:
        clean = pattern.sub(repl, clean)
    return clean[:max_len]


def _http_error_summary(resp: Any, secret: str = "") -> str:
    """Extract the provider's error message from a non-200 response, sanitized and short."""
    message = ""
    try:
        data = resp.json()
    except ValueError:  # body is not JSON (JSONDecodeError/UnicodeDecodeError)
        data = None
    if isinstance(data, list) and data and isinstance(data[0], dict):
        data = data[0]
    if isinstance(data, dict):
        err = data.get("error")
        if isinstance(err, dict):
            message = err.get("message") or err.get("status") or ""
        elif isinstance(err, str):
            message = err
    if not isinstance(message, str) or not message:
        body = getattr(resp, "text", "")
        message = body if isinstance(body, str) else ""
    return sanitize_error(message, secret) or "no error message"


def provider_display_name(name: Any) -> str:
    """'gemini' -> 'Gemini', 'openai' -> 'OpenAI'."""
    text = str(name or "")
    return PROVIDER_DISPLAY_NAMES.get(text.lower(), text.title() or "LLM")


def public_error_text(resp: "LLMResponse") -> str:
    """A short failure reason that is safe to show users: built from the structured error_code only,
    never from the provider's message text (which can carry setup hints, key or quota details)."""
    who = provider_display_name(getattr(resp, "provider", ""))
    code = getattr(resp, "error_code", None) or ""
    if code.startswith("http_"):
        return f"{who} HTTP {code[5:]}"
    if code.startswith("finish_"):
        return f"{who} stopped generation (finishReason={code[7:]})"
    return {
        "not_configured": f"{who} is not configured",
        "timeout": f"{who} request timed out",
        "network": f"{who} network error",
        "blocked": f"{who} blocked the prompt",
        "max_tokens": f"{who} hit the output token limit before answering",
        "bad_response": f"{who} returned an unusable response",
        "deadline": f"{who} not called again: time budget used up",
        "client_error": f"{who} client error",
        "cooling_down": f"{who} skipped: quota cooling down",
    }.get(code, f"{who} request failed")


def _parse_duration(text: Any) -> Optional[float]:
    """Seconds from '37', '37.5s', '1m26.4s', '2h', '850ms' (retry-after, RetryInfo.retryDelay and
    'try again in ...' formats). None if it cannot be read."""
    value = str(text or "").strip().lower()
    if not value:
        return None
    try:
        number = float(value)
        return max(0.0, number) if math.isfinite(number) else None
    except ValueError:
        pass
    total, pos = 0.0, 0
    for m in _DURATION_PART.finditer(value):
        if m.start() != pos or not m.group(2):
            return None
        number, unit = float(m.group(1)), m.group(2)
        total += number * {"h": 3600.0, "m": 60.0, "s": 1.0, "ms": 0.001}[unit]
        pos = m.end()
    return total if pos == len(value) else None


def _rate_limit_cooldown(resp: Any) -> Tuple[float, bool]:
    """(seconds to skip the provider, per-day quota named in the error?) after an HTTP 429.
    1. A retry-after header (Groq, OpenAI) is the provider's own instruction and is used as given.
    2. Otherwise an exhausted per-day quota (Gemini quotaId ...PerDay..., or 'per day' / RPD / TPD in the
       message) gives COOLDOWN_MAX_SECONDS: Gemini's RetryInfo delay of a few seconds does not apply to a
       daily quota, which resets only once a day.
    3. Otherwise Gemini's RetryInfo.retryDelay, else a 'try again in ...' phrase in the message, else
       COOLDOWN_DEFAULT_SECONDS.
    The result is always clamped to 1 s .. COOLDOWN_MAX_SECONDS (1 hour)."""
    header_delay: Optional[float] = None
    headers = getattr(resp, "headers", None)
    value = headers.get("retry-after") if hasattr(headers, "get") else None
    if isinstance(value, (str, int, float)) and not isinstance(value, bool):
        header_delay = _parse_duration(value)

    texts: List[str] = []
    body_delay: Optional[float] = None
    try:
        data = resp.json()
    except ValueError:  # body is not JSON (JSONDecodeError/UnicodeDecodeError)
        data = None
    if isinstance(data, list) and data and isinstance(data[0], dict):
        data = data[0]
    err = data.get("error") if isinstance(data, dict) else None
    if isinstance(err, dict):
        texts.append(str(err.get("message") or ""))
        for detail in err.get("details") or []:
            if not isinstance(detail, dict):
                continue
            if body_delay is None and detail.get("retryDelay"):
                body_delay = _parse_duration(detail.get("retryDelay"))
            for violation in detail.get("violations") or []:
                if isinstance(violation, dict):
                    texts += [str(violation.get("quotaId") or ""), str(violation.get("quotaMetric") or "")]
    elif isinstance(err, str):
        texts.append(err)
    joined = " ".join(texts)
    if body_delay is None:
        m = _RETRY_IN_TEXT.search(joined)
        body_delay = _parse_duration(m.group(1).rstrip(".")) if m else None

    daily = bool(_DAILY_QUOTA.search(joined))
    if header_delay is not None:
        seconds = header_delay
    elif daily:
        seconds = COOLDOWN_MAX_SECONDS
    else:
        seconds = body_delay if body_delay is not None else COOLDOWN_DEFAULT_SECONDS
    return min(max(seconds, 1.0), COOLDOWN_MAX_SECONDS), daily


def _log_usage(who: str, data: Any) -> None:
    """Token usage reported by the provider, at debug level (to size requests for free-tier limits)."""
    if not logger.isEnabledFor(logging.DEBUG) or not isinstance(data, dict):
        return
    usage = data.get("usage") or data.get("usageMetadata")
    if isinstance(usage, dict):
        counts = {k: v for k, v in usage.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
        logger.debug("%s token usage: %s", who, counts)


def _attempt_timeout(timeout: float, deadline: Optional[float]) -> Optional[float]:
    """Per-attempt timeout: the configured timeout, capped by the time left before `deadline`.
    None when the deadline has already passed."""
    if deadline is None:
        return timeout
    remaining = deadline - time.time()
    if remaining <= 0:
        return None
    return min(timeout, remaining)


def _short_rate_limit_wait(resp: Any, deadline: Optional[float]) -> Optional[float]:
    """Seconds to wait before one retry of an HTTP 429, or None (cool down instead): only a provider
    delay of at most SHORT_RATE_LIMIT_WAIT_SECONDS that is not a per-day quota, and only when the time
    left before `deadline` covers the wait plus a request."""
    seconds, daily = _rate_limit_cooldown(resp)
    if daily or seconds > SHORT_RATE_LIMIT_WAIT_SECONDS:
        return None
    if deadline is not None and deadline - time.time() < seconds + _SHORT_RATE_LIMIT_MIN_REQUEST_SECONDS:
        return None
    return seconds


def _timeout_retry_allowed(timeout: float, deadline: Optional[float]) -> bool:
    """A timed-out request is retried on the same provider only when the time left covers two more full
    timeouts; otherwise the remaining budget is better spent on the next provider in the chain (a retry
    of a slow provider is usually slow too). Without a deadline the normal retry rules apply."""
    if deadline is None:
        return True
    return deadline - time.time() >= 2 * timeout


def _wait_before_retry(attempt: int, attempts: int, deadline: Optional[float]) -> bool:
    """Sleep the backoff and return True if another attempt should follow. False (and no sleep) after
    the last attempt, or when the time left cannot cover the backoff plus a minimal attempt."""
    if attempt + 1 >= attempts:
        return False
    delay = _RETRY_BACKOFF_SECONDS * (attempt + 1)
    if deadline is not None and deadline - time.time() < delay + _MIN_ATTEMPT_SECONDS:
        return False
    time.sleep(delay)
    return True


# ─── Provider-Neutral Types ──────────────────────────────────────────────────

@dataclass
class ToolCall:
    """A function/tool call requested by the model, in provider-neutral form."""
    id: str
    name: str
    args: Dict[str, Any] = field(default_factory=dict)
    parse_error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {"id": self.id, "name": self.name, "args": self.args, "parse_error": self.parse_error}


def _tool_call_fields(tc: Any) -> tuple:
    """Return (id, name, args) for a ToolCall or an equivalent dict."""
    if isinstance(tc, ToolCall):
        return tc.id, tc.name, tc.args or {}
    if isinstance(tc, dict):
        return tc.get("id"), tc.get("name"), tc.get("args") or {}
    return None, None, {}


class LLMResponse:
    def __init__(
        self,
        content: str,
        provider: str,
        model: str,
        success: bool = True,
        error: Optional[str] = None,
        latency_ms: float = 0.0,
        tool_calls: Optional[List[ToolCall]] = None,
        raw_message: Any = None,
        error_code: Optional[str] = None,
    ):
        self.content = content
        self.provider = provider
        self.model = model
        self.success = success
        self.error = error  # sanitized detail for server logs
        self.error_code = error_code  # short category for users: see public_error_text()
        self.latency_ms = latency_ms
        self.tool_calls: List[ToolCall] = list(tool_calls) if tool_calls else []
        self.raw_message = raw_message

    def to_dict(self) -> Dict[str, Any]:
        return {
            "content": self.content,
            "provider": self.provider,
            "model": self.model,
            "success": self.success,
            "error": self.error,
            "error_code": self.error_code,
            "latency_ms": self.latency_ms,
            "tool_calls": [tc.to_dict() for tc in self.tool_calls],
        }


class BaseLLMProvider:
    """Abstract interface for LLM providers.

    `messages` use a neutral format:
      {"role": "user"|"assistant", "content": str}
      {"role": "assistant", "content": str|None, "tool_calls": [ToolCall], "raw_message": <native>, "provider": name}
      {"role": "tool", "tool_call_id": str, "name": str, "content": dict}
    `tools` is a list of {"name", "description", "parameters"} with a lowercase JSON-Schema subset.
    With tools=None the request is exactly a plain chat completion.
    `deadline` (optional, a time.time() value) bounds the whole call, retries included.
    After an HTTP 429 the provider is in a cooldown: generate() returns error_code "cooling_down" without
    any HTTP call, and LLMService.providers_in_order() leaves it out, until the cooldown ends.
    """

    name: str = "base"
    display_name: str = "LLM"
    model: str = "default"
    api_key: str = ""
    key_setting: str = "API key"     # the environment variable that holds the key (for error messages)
    _cooldown_until: float = 0.0     # _cooldown_clock() value; set per instance by start_cooldown()

    def key_state(self) -> str:
        """'ok', 'missing' (empty) or 'placeholder' (a template value such as 'your_api_key_here')."""
        key = self.api_key
        if not isinstance(key, str) or not key.strip():
            return "missing"
        return "placeholder" if _looks_like_placeholder(key) else "ok"

    def is_configured(self) -> bool:
        return self.key_state() == "ok"

    def cooldown_remaining(self) -> float:
        """Seconds left before this provider may be called again after a rate limit (0.0 when available)."""
        with _COOLDOWN_LOCK:
            until = self._cooldown_until
        return max(0.0, until - _cooldown_clock())

    def start_cooldown(self, seconds: float) -> float:
        """Skip this provider for `seconds` (clamped to 1 s .. COOLDOWN_MAX_SECONDS); a later end already set
        by a concurrent request is kept. Returns the seconds remaining."""
        seconds = min(max(float(seconds), 1.0), COOLDOWN_MAX_SECONDS)
        with _COOLDOWN_LOCK:
            now = _cooldown_clock()
            self._cooldown_until = max(self._cooldown_until, now + seconds)
            return self._cooldown_until - now

    def _failure(self, error: str, latency_ms: float, code: Optional[str] = None) -> LLMResponse:
        return LLMResponse(content="", provider=self.name, model=self.model, success=False,
                           error=error, latency_ms=latency_ms, error_code=code)

    def _unavailable(self) -> Optional[LLMResponse]:
        """The failure to return without any HTTP call (no usable key, or a rate-limit cooldown), else None."""
        state = self.key_state()
        if state != "ok":
            note = " (placeholder value)" if state == "placeholder" else ""
            return self._failure(f"{self.key_setting} is not configured{note}.", 0.0, "not_configured")
        remaining = self.cooldown_remaining()
        if remaining > 0:
            return self._failure(f"{self.display_name} skipped: rate-limit cooldown, {remaining:.0f} s left.",
                                 0.0, "cooling_down")
        return None

    def _rate_limited(self, resp: Any) -> str:
        """HTTP 429: not retried now. Starts the cooldown and returns the sanitized error for the logs."""
        error = f"{self.display_name} HTTP 429: {_http_error_summary(resp, self.api_key)}"
        seconds, daily = _rate_limit_cooldown(resp)
        remaining = self.start_cooldown(seconds)
        logger.warning("%s rate limit or %squota reached (not retried); provider skipped for %.0f s: %s",
                       self.display_name, "per-day " if daily else "", remaining, error)
        return error

    def generate(
        self,
        messages: List[Dict[str, Any]],
        system_prompt: str = "",
        temperature: float = 0.2,
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_mode: str = "auto",
        deadline: Optional[float] = None,
    ) -> LLMResponse:
        raise NotImplementedError


class GeminiProvider(BaseLLMProvider):
    """Google Gemini provider via official Generative Language REST interface."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        timeout: float = LLM_TIMEOUT_SECONDS,
        max_retries: int = LLM_MAX_RETRIES,
    ):
        self.name = "gemini"
        self.display_name = "Gemini"
        self.key_setting = "GEMINI_API_KEY"
        self.api_key = str(api_key if api_key is not None else GEMINI_API_KEY).strip()
        self.model = model or GEMINI_MODEL
        self.timeout = timeout
        self.max_retries = max_retries
        # Set to False after the API rejects thinkingConfig for this model (then sent without it).
        self._thinking_config_ok = True

    def _thinking_config(self, model: str) -> Optional[Dict[str, Any]]:
        """Gemini 3 models think at a 'high' level by default, which makes every agent round slow.
        GEMINI_THINKING_LEVEL (default low) is sent for gemini-3 models only; 'none' sends nothing."""
        if not GEMINI_THINKING_LEVEL or not self._thinking_config_ok or not model.startswith("gemini-3"):
            return None
        return {"thinkingLevel": GEMINI_THINKING_LEVEL}

    def _convert_messages(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Converts neutral messages to the Gemini `contents` schema.

        - A Gemini assistant turn with `raw_message` is echoed verbatim (keeps thoughtSignature parts).
        - Consecutive tool results become ONE user turn of functionResponse parts.
        - Consecutive same-role plain-text turns are merged; leading model turns are dropped.
        """
        turns: List[Dict[str, Any]] = []
        known_call_ids = set()

        for msg in messages:
            if not isinstance(msg, dict):
                continue
            role = msg.get("role", "user")

            if role == "tool":
                response = msg.get("content")
                if not isinstance(response, dict):
                    response = {"result": response}
                fr: Dict[str, Any] = {"name": str(msg.get("name") or ""), "response": response}
                call_id = msg.get("tool_call_id")
                if call_id and call_id in known_call_ids:
                    fr["id"] = call_id
                part = {"functionResponse": fr}
                if turns and turns[-1]["kind"] == "function_responses":
                    turns[-1]["parts"].append(part)
                else:
                    turns.append({"role": "user", "kind": "function_responses", "parts": [part]})
                continue

            if role == "assistant" and (msg.get("tool_calls") or msg.get("raw_message") is not None):
                raw = msg.get("raw_message")
                if msg.get("provider") == "gemini" and isinstance(raw, dict) and raw.get("parts"):
                    for p in raw.get("parts") or []:
                        fc = p.get("functionCall") if isinstance(p, dict) else None
                        if isinstance(fc, dict) and fc.get("id"):
                            known_call_ids.add(fc["id"])
                    content = raw if raw.get("role") == "model" else {**raw, "role": "model"}
                    turns.append({"role": "model", "kind": "model_raw", "content": content})
                else:
                    parts: List[Dict[str, Any]] = []
                    if msg.get("content"):
                        parts.append({"text": msg["content"]})
                    for tc in msg.get("tool_calls") or []:
                        _, name, args = _tool_call_fields(tc)
                        if name:
                            parts.append({"functionCall": {"name": name, "args": args}})
                    if parts:
                        turns.append({"role": "model", "kind": "function_calls", "parts": parts})
                continue

            content = msg.get("content", "")
            if not content:
                continue
            gemini_role = "model" if role == "assistant" else "user"
            if turns and turns[-1]["kind"] == "text" and turns[-1]["role"] == gemini_role:
                turns[-1]["parts"].append({"text": content})
            else:
                turns.append({"role": gemini_role, "kind": "text", "parts": [{"text": content}]})

        while turns and turns[0]["role"] == "model":
            turns.pop(0)

        contents = []
        for t in turns:
            if t["kind"] == "model_raw":
                contents.append(t["content"])
            else:
                contents.append({"role": t["role"], "parts": t["parts"]})
        return contents

    def _parse_success(self, data: Any, latency_ms: float) -> LLMResponse:
        if not isinstance(data, dict):
            return self._failure("Gemini returned an unexpected response body.", latency_ms, "bad_response")

        feedback = data.get("promptFeedback")
        if isinstance(feedback, dict) and feedback.get("blockReason"):
            return self._failure(
                f"Gemini blocked the prompt ({sanitize_error(feedback.get('blockReason'), max_len=40)}).",
                latency_ms, "blocked",
            )

        candidates = data.get("candidates") or []
        if not candidates or not isinstance(candidates[0], dict) or "content" not in candidates[0]:
            return self._failure("No candidate text returned by Gemini API.", latency_ms, "bad_response")

        candidate = candidates[0]
        finish = candidate.get("finishReason") or ""
        if finish in _GEMINI_FAILED_FINISH_REASONS:
            return self._failure(f"Gemini stopped generation (finishReason={finish}).", latency_ms,
                                 f"finish_{finish}")

        content = candidate.get("content")
        parts = content.get("parts", []) if isinstance(content, dict) else []
        texts: List[str] = []
        tool_calls: List[ToolCall] = []
        for i, part in enumerate(parts or []):
            if not isinstance(part, dict) or part.get("thought"):
                continue
            fc = part.get("functionCall")
            if isinstance(fc, dict) and fc.get("name"):
                args = fc.get("args") or {}
                parse_error = None
                if not isinstance(args, dict):
                    args, parse_error = {}, "function call arguments were not a JSON object"
                tool_calls.append(ToolCall(id=fc.get("id") or f"call_{i}", name=str(fc["name"]),
                                           args=args, parse_error=parse_error))
                continue
            text_part = part.get("text")
            if isinstance(text_part, str):
                texts.append(text_part)

        text = "".join(texts).strip()
        # A cut-off answer is never shown, even with partial text: it may stop mid-dose or cut a
        # chemical name in half (so the banned-chemical guardrail cannot match it). Same rule as
        # finish_reason "length" in OpenAICompatibleProvider.
        if finish == "MAX_TOKENS" and not tool_calls:
            return self._failure("Gemini hit the output token limit before finishing the answer.", latency_ms,
                                 "max_tokens")

        return LLMResponse(
            content=text,
            provider=self.name,
            model=self.model,
            success=True,
            latency_ms=latency_ms,
            tool_calls=tool_calls,
            raw_message=content,
        )

    def generate(
        self,
        messages: List[Dict[str, Any]],
        system_prompt: str = "",
        temperature: float = 0.2,
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_mode: str = "auto",
        deadline: Optional[float] = None,
    ) -> LLMResponse:
        start_time = time.time()
        unavailable = self._unavailable()
        if unavailable is not None:
            return unavailable

        clean_model = (self.model or GEMINI_MODEL).removeprefix("models/")
        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{clean_model}:generateContent"
        # Key goes in a header so it can never appear in URLs, exception strings or logs.
        headers = {"x-goog-api-key": self.api_key, "Content-Type": "application/json"}

        payload: Dict[str, Any] = {
            "contents": self._convert_messages(messages),
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": LLM_MAX_OUTPUT_TOKENS,
            }
        }
        thinking = self._thinking_config(clean_model)
        if thinking:
            payload["generationConfig"]["thinkingConfig"] = thinking
        if system_prompt:
            payload["systemInstruction"] = {
                "parts": [{"text": system_prompt}]
            }
        if tools:
            payload["tools"] = [{"functionDeclarations": tools}]
            payload["toolConfig"] = {
                "functionCallingConfig": {"mode": "NONE" if tool_mode == "none" else "AUTO"}
            }

        last_error, last_code = None, None
        attempts = 1 + max(0, self.max_retries)
        attempt, short_wait_used = 0, False
        while attempt < attempts:
            attempt_timeout = _attempt_timeout(self.timeout, deadline)
            if attempt_timeout is None:
                last_error = last_error or "Gemini call not started: the time budget is used up."
                last_code = last_code or "deadline"
                break
            try:
                with httpx.Client(timeout=attempt_timeout) as client:
                    resp = client.post(endpoint, headers=headers, json=payload)

                latency_ms = round((time.time() - start_time) * 1000, 1)

                if resp.status_code == 200:
                    data = resp.json()
                    _log_usage(self.display_name, data)
                    return self._parse_success(data, latency_ms)

                last_code = f"http_{resp.status_code}"
                if resp.status_code in (401, 403):
                    # Authentication failure: permanent, do not retry
                    last_error = f"Gemini Authentication Error ({resp.status_code}): Invalid or unauthorized API key."
                    logger.warning(last_error)
                    break
                if resp.status_code == 429:
                    # Rate limit or quota (free tier): wait once if the provider asks for only a few seconds
                    # (not counted as an attempt); otherwise it resets per minute or per day: cool down.
                    wait = None if short_wait_used else _short_rate_limit_wait(resp, deadline)
                    if wait is not None:
                        short_wait_used = True
                        logger.warning("Gemini HTTP 429 with a %.1f s retry delay: waiting once, then retrying", wait)
                        time.sleep(wait)
                        continue
                    last_error = self._rate_limited(resp)
                    break
                if resp.status_code in (500, 502, 503, 504):
                    # Transient server error: retry while attempts and time remain
                    last_error = f"Gemini HTTP {resp.status_code}: {_http_error_summary(resp, self.api_key)}"
                    logger.warning("Attempt %d/%d failed: %s", attempt + 1, attempts, last_error)
                    if not _wait_before_retry(attempt, attempts, deadline):
                        break
                    attempt += 1
                    continue
                # Non-retryable client error (e.g. 400 bad request, 404 retired model)
                last_error = f"Gemini HTTP {resp.status_code}: {_http_error_summary(resp, self.api_key)}"
                if (resp.status_code == 400 and "thinkingConfig" in payload["generationConfig"]
                        and "think" in last_error.lower()):
                    # This model does not accept the thinking level: resend once without it, and stop
                    # sending it (not counted as an attempt).
                    logger.warning("Gemini model %s rejected thinkingConfig; sending requests without it.", clean_model)
                    self._thinking_config_ok = False
                    payload["generationConfig"].pop("thinkingConfig", None)
                    continue
                logger.warning("Gemini request failed (model=%s, not retried): %s", clean_model, last_error)
                break

            except httpx.TimeoutException:
                last_error, last_code = f"Gemini API request timed out after {attempt_timeout:g}s.", "timeout"
                logger.warning("Attempt %d/%d timed out", attempt + 1, attempts)
                if not _timeout_retry_allowed(self.timeout, deadline) or \
                        not _wait_before_retry(attempt, attempts, deadline):
                    break
                attempt += 1
            except Exception as ex:  # noqa: BLE001 — a provider must never raise; logged and returned as an error
                last_error = f"Gemini Network Error: {sanitize_error(str(ex), self.api_key)}"
                last_code = "network"
                logger.warning("Attempt %d/%d exception: %s", attempt + 1, attempts, last_error)
                break

        latency_ms = round((time.time() - start_time) * 1000, 1)
        return self._failure(last_error or "Unknown Gemini failure", latency_ms, last_code)


def _compact_json(value: Any) -> str:
    """JSON without spaces after separators (tool results and arguments: fewer tokens, same data)."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


class OpenAICompatibleProvider(BaseLLMProvider):
    """Any Chat Completions API (OpenAI, Groq): the same request and response format with a different base
    URL, key, model and extra request fields.

    extra_body: fields added to every request (e.g. Groq's reasoning_effort, include_reasoning).
    tool_body: fields added only when tools are sent (e.g. parallel_tool_calls=false).
    The assistant turn is echoed with its role, content and tool calls only: never a reasoning field.
    Tool results carry no `name` field (Groq rejects messages[].name with HTTP 400).
    """

    def __init__(
        self,
        name: str,
        display_name: str,
        api_key: Optional[str],
        model: str,
        base_url: str,
        timeout: float = LLM_TIMEOUT_SECONDS,
        max_retries: int = LLM_MAX_RETRIES,
        max_completion_tokens: int = LLM_MAX_OUTPUT_TOKENS,
        extra_body: Optional[Dict[str, Any]] = None,
        tool_body: Optional[Dict[str, Any]] = None,
        key_setting: str = "",
    ):
        self.name = name
        self.display_name = display_name
        self.key_setting = key_setting or f"{name.upper()}_API_KEY"
        self.api_key = str(api_key or "").strip()
        self.model = model
        self.base_url = str(base_url).rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.max_completion_tokens = max_completion_tokens
        self.extra_body: Dict[str, Any] = dict(extra_body or {})
        self.tool_body: Dict[str, Any] = dict(tool_body or {})

    @staticmethod
    def _echo_tool_calls(raw_calls: List[Any]) -> List[Dict[str, Any]]:
        """The model's own tool calls with their exact ids and argument strings, request fields only.
        Skips and ids follow _parse_success, so every echoed call matches one tool result."""
        calls: List[Dict[str, Any]] = []
        for i, tc in enumerate(raw_calls):
            fn = tc.get("function") if isinstance(tc, dict) else None
            if not isinstance(fn, dict) or not fn.get("name"):
                continue
            args = fn.get("arguments")
            calls.append({
                "id": str(tc.get("id") or f"call_{i}"),
                "type": "function",
                "function": {"name": str(fn["name"]),
                             "arguments": args if isinstance(args, str) else _compact_json(args or {})},
            })
        return calls

    def _convert_messages(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Converts neutral messages to Chat Completions messages."""
        out: List[Dict[str, Any]] = []
        for msg in messages:
            if not isinstance(msg, dict):
                continue
            role = msg.get("role", "user")

            if role == "tool":
                content = msg.get("content")
                out.append({
                    "role": "tool",
                    "tool_call_id": str(msg.get("tool_call_id") or ""),
                    "content": content if isinstance(content, str) else _compact_json(content),
                })
                continue

            if role == "assistant" and msg.get("tool_calls"):
                raw = msg.get("raw_message")
                if msg.get("provider") == self.name and isinstance(raw, dict) and raw.get("tool_calls"):
                    # Reuse this provider's own turn (exact ids and argument strings), request fields only.
                    content = raw.get("content") if isinstance(raw.get("content"), str) else None
                    calls = self._echo_tool_calls(raw["tool_calls"])
                else:
                    content = msg.get("content") if isinstance(msg.get("content"), str) else None
                    calls = []
                    for tc in msg["tool_calls"]:
                        call_id, name, args = _tool_call_fields(tc)
                        if name:
                            calls.append({
                                "id": str(call_id or ""),
                                "type": "function",
                                "function": {"name": name, "arguments": _compact_json(args)},
                            })
                out.append({"role": "assistant", "content": content or None, "tool_calls": calls})
                continue

            content = msg.get("content", "")
            if content:
                out.append({"role": role, "content": content})
        return out

    def _parse_success(self, data: Any, latency_ms: float) -> LLMResponse:
        who = self.display_name
        choices = data.get("choices", []) if isinstance(data, dict) else []
        if not choices or not isinstance(choices[0], dict) or not isinstance(choices[0].get("message"), dict):
            return self._failure(f"No message choice returned by {who} API.", latency_ms, "bad_response")

        message = choices[0]["message"]
        text = message.get("content") or ""
        if not isinstance(text, str):
            text = ""
        tool_calls: List[ToolCall] = []
        for i, tc in enumerate(message.get("tool_calls") or []):
            if not isinstance(tc, dict):
                continue
            fn = tc.get("function")
            name = fn.get("name") if isinstance(fn, dict) else None
            if not name:
                continue
            raw_args = fn.get("arguments")
            args: Dict[str, Any] = {}
            parse_error = None
            try:
                parsed = json.loads(raw_args) if isinstance(raw_args, str) and raw_args.strip() else (raw_args or {})
                if isinstance(parsed, dict):
                    args = parsed
                else:
                    parse_error = "function call arguments were not a JSON object"
            except (ValueError, TypeError) as ex:
                parse_error = f"invalid JSON arguments: {sanitize_error(str(ex), max_len=100)}"
            tool_calls.append(ToolCall(id=str(tc.get("id") or f"call_{i}"), name=str(name), args=args,
                                       parse_error=parse_error))

        if choices[0].get("finish_reason") == "length" and not tool_calls:
            # The answer was cut off at max_completion_tokens: not shown half-finished; the next provider
            # (or the rule-based answer) is used instead.
            return self._failure(
                f"{who} hit the output token limit (max_completion_tokens={self.max_completion_tokens}) "
                "before finishing the answer.", latency_ms, "max_tokens")

        return LLMResponse(
            content=text.strip(),
            provider=self.name,
            model=self.model,
            success=True,
            latency_ms=latency_ms,
            tool_calls=tool_calls,
            raw_message=message,
        )

    def generate(
        self,
        messages: List[Dict[str, Any]],
        system_prompt: str = "",
        temperature: float = 0.2,
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_mode: str = "auto",
        deadline: Optional[float] = None,
    ) -> LLMResponse:
        start_time = time.time()
        unavailable = self._unavailable()
        if unavailable is not None:
            return unavailable
        who = self.display_name

        endpoint = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        formatted_messages = []
        if system_prompt:
            formatted_messages.append({"role": "system", "content": system_prompt})
        formatted_messages.extend(self._convert_messages(messages))

        payload: Dict[str, Any] = dict(self.extra_body)  # the standard fields below always take precedence
        payload.update({
            "model": self.model,
            "messages": formatted_messages,
            "temperature": temperature,
            "max_completion_tokens": self.max_completion_tokens,
        })
        if tools:
            payload["tools"] = [{"type": "function", "function": t} for t in tools]
            payload["tool_choice"] = "none" if tool_mode == "none" else "auto"
            payload.update(self.tool_body)

        last_error, last_code = None, None
        attempts = 1 + max(0, self.max_retries)
        attempt, short_wait_used = 0, False
        while attempt < attempts:
            attempt_timeout = _attempt_timeout(self.timeout, deadline)
            if attempt_timeout is None:
                last_error = last_error or f"{who} call not started: the time budget is used up."
                last_code = last_code or "deadline"
                break
            try:
                with httpx.Client(timeout=attempt_timeout) as client:
                    resp = client.post(endpoint, headers=headers, json=payload)

                latency_ms = round((time.time() - start_time) * 1000, 1)

                if resp.status_code == 200:
                    data = resp.json()
                    _log_usage(who, data)
                    return self._parse_success(data, latency_ms)

                last_code = f"http_{resp.status_code}"
                if resp.status_code in (401, 403):
                    last_error = f"{who} Authentication Error ({resp.status_code}): Invalid API key."
                    logger.warning(last_error)
                    break
                if resp.status_code == 429:
                    # Rate limit or quota: wait once if the provider asks for only a few seconds (not counted
                    # as an attempt); otherwise an immediate retry cannot succeed: cool down.
                    wait = None if short_wait_used else _short_rate_limit_wait(resp, deadline)
                    if wait is not None:
                        short_wait_used = True
                        logger.warning("%s HTTP 429 with a %.1f s retry delay: waiting once, then retrying", who, wait)
                        time.sleep(wait)
                        continue
                    last_error = self._rate_limited(resp)
                    break
                if resp.status_code in (500, 502, 503, 504):
                    last_error = f"{who} HTTP {resp.status_code}: {_http_error_summary(resp, self.api_key)}"
                    logger.warning("Attempt %d/%d failed: %s", attempt + 1, attempts, last_error)
                    if not _wait_before_retry(attempt, attempts, deadline):
                        break
                    attempt += 1
                    continue
                # Non-retryable client error, e.g. 400 bad request (on Groq also a malformed tool call),
                # 404 unknown model, 413 request too large, 498 capacity
                last_error = f"{who} HTTP {resp.status_code}: {_http_error_summary(resp, self.api_key)}"
                logger.warning("%s request failed (model=%s, not retried): %s", who, self.model, last_error)
                break

            except httpx.TimeoutException:
                last_error, last_code = f"{who} API request timed out after {attempt_timeout:g}s.", "timeout"
                logger.warning("Attempt %d/%d timed out", attempt + 1, attempts)
                if not _timeout_retry_allowed(self.timeout, deadline) or \
                        not _wait_before_retry(attempt, attempts, deadline):
                    break
                attempt += 1
            except Exception as ex:  # noqa: BLE001 — a provider must never raise; logged and returned as an error
                last_error = f"{who} Network Error: {sanitize_error(str(ex), self.api_key)}"
                last_code = "network"
                logger.warning("Attempt %d/%d exception: %s", attempt + 1, attempts, last_error)
                break

        latency_ms = round((time.time() - start_time) * 1000, 1)
        return self._failure(last_error or f"Unknown {who} failure", latency_ms, last_code)


class OpenAIProvider(OpenAICompatibleProvider):
    """OpenAI Chat Completions. A PAID API: used only when "openai" is listed in LLM_PROVIDER_ORDER."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        timeout: float = LLM_TIMEOUT_SECONDS,
        max_retries: int = LLM_MAX_RETRIES,
    ):
        super().__init__(
            name="openai",
            display_name="OpenAI",
            api_key=api_key if api_key is not None else OPENAI_API_KEY,
            model=model or OPENAI_MODEL,
            base_url=OPENAI_BASE_URL,
            timeout=timeout,
            max_retries=max_retries,
            max_completion_tokens=LLM_MAX_OUTPUT_TOKENS,
            key_setting="OPENAI_API_KEY",
        )


class GroqProvider(OpenAICompatibleProvider):
    """Groq (free plan, no card) through its OpenAI-compatible API; default model openai/gpt-oss-120b.
    Sends reasoning_effort (GROQ_REASONING_EFFORT) with include_reasoning=false, so no reasoning text comes
    back, and parallel_tool_calls=false (gpt-oss makes one tool call at a time).
    GROQ_REASONING_EFFORT=none sends neither reasoning field, for Groq models without reasoning support.
    max_completion_tokens is min(LLM_MAX_OUTPUT_TOKENS, GROQ_MAX_COMPLETION_TOKENS): the free plan allows
    8K tokens per minute across all requests."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        timeout: float = LLM_TIMEOUT_SECONDS,
        max_retries: int = LLM_MAX_RETRIES,
        base_url: Optional[str] = None,
        reasoning_effort: Optional[str] = None,
    ):
        effort = GROQ_REASONING_EFFORT if reasoning_effort is None else reasoning_effort
        super().__init__(
            name="groq",
            display_name="Groq",
            api_key=api_key if api_key is not None else GROQ_API_KEY,
            model=model or GROQ_MODEL,
            base_url=base_url or GROQ_BASE_URL,
            timeout=timeout,
            max_retries=max_retries,
            max_completion_tokens=min(LLM_MAX_OUTPUT_TOKENS, GROQ_MAX_COMPLETION_TOKENS),
            extra_body={"reasoning_effort": effort, "include_reasoning": False} if effort else {},
            tool_body={"parallel_tool_calls": False},
            key_setting="GROQ_API_KEY",
        )


_PROVIDER_FACTORIES = {"groq": GroqProvider, "gemini": GeminiProvider, "openai": OpenAIProvider}


class LLMService:
    """
    Ordered multi-provider access. The chain comes from LLM_PROVIDER_ORDER (default "groq,gemini"):
    groq and gemini are free tiers; openai is a paid API and is in the chain only when it is listed.
    providers_in_order() returns the providers with a usable key, in that order, minus any provider in a
    rate-limit cooldown. A cooldown only removes providers, so it can never bring in a paid one.
    LLMService(primary_provider, fallback_provider) and LLMService(providers=[...]) build a chain directly.
    """

    def __init__(
        self,
        primary_provider: Optional[BaseLLMProvider] = None,
        fallback_provider: Optional[BaseLLMProvider] = None,
        providers: Optional[List[BaseLLMProvider]] = None,
        order: Optional[List[str]] = None,
    ):
        self.unknown_names: List[str] = []
        if providers is not None:
            self.providers: List[BaseLLMProvider] = [p for p in providers if p is not None]
        elif primary_provider is not None:
            self.providers = [p for p in (primary_provider, fallback_provider) if p is not None]
        else:
            self.providers = []
            names = LLM_PROVIDER_ORDER if order is None else order
            for name in dict.fromkeys(str(n).strip().lower() for n in names if str(n).strip()):
                factory = _PROVIDER_FACTORIES.get(name)
                if factory is None:
                    self.unknown_names.append(name)
                else:
                    self.providers.append(factory())

    def get_status(self) -> Dict[str, Any]:
        """Provider chain and readiness for the startup log: names, models and key state, never keys."""
        return {
            "order": [p.name for p in self.providers],
            "providers": [
                {
                    "name": p.name,
                    "display_name": p.display_name,
                    "model": p.model,
                    "configured": p.is_configured(),
                    "key_state": p.key_state(),  # ok | missing | placeholder
                    "paid": p.name not in FREE_PROVIDERS,
                    "cooldown_seconds": round(p.cooldown_remaining(), 1),
                }
                for p in self.providers
            ],
            "known_names": list(_PROVIDER_FACTORIES),
            "unknown_names": list(self.unknown_names),
            "ignored_legacy_settings": list(LEGACY_LLM_SETTINGS_PRESENT),
        }

    def providers_in_order(self) -> List[BaseLLMProvider]:
        """Providers with a usable key, in chain order, without those in a rate-limit cooldown."""
        return [p for p in self.providers if p.is_configured() and p.cooldown_remaining() <= 0]

    def cooling_down(self) -> List[Tuple[BaseLLMProvider, float]]:
        """(provider, seconds left) for each provider with a usable key that is skipped for a cooldown."""
        cooling: List[Tuple[BaseLLMProvider, float]] = []
        for p in self.providers:
            remaining = p.cooldown_remaining() if p.is_configured() else 0.0
            if remaining > 0:
                cooling.append((p, remaining))
        return cooling

    def generate(
        self,
        messages: List[Dict[str, Any]],
        system_prompt: str = "",
        temperature: float = 0.2,
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_mode: str = "auto",
        deadline: Optional[float] = None,
    ) -> LLMResponse:
        """
        Tries the available providers in order until one succeeds. `deadline` (optional time.time() value)
        bounds the whole chain: no further provider is started after it.
        """
        available = self.providers_in_order()
        if not available:
            cooling = self.cooling_down()
            if cooling:
                first, remaining = cooling[0]
                return LLMResponse(
                    content="", provider=first.name, model=first.model, success=False,
                    error=f"Every configured LLM provider is in a rate-limit cooldown ({remaining:.0f} s left).",
                    error_code="cooling_down",
                )
            if self.providers:
                # Nothing configured: the first provider reports which key setting is missing
                return self.providers[0].generate(messages, system_prompt, temperature, tools, tool_mode,
                                                  deadline=deadline)
            return LLMResponse(content="", provider="none", model="none", success=False,
                               error="No LLM provider is configured (LLM_PROVIDER_ORDER lists none).",
                               error_code="not_configured")

        failures: List[LLMResponse] = []
        for provider in available:
            if failures:
                if deadline is not None and time.time() >= deadline:
                    break
                logger.warning("LLM provider '%s' failed (%s). Trying '%s'",
                               failures[-1].provider, failures[-1].error, provider.name)
            resp = provider.generate(messages, system_prompt, temperature, tools, tool_mode, deadline=deadline)
            if resp.success:
                return resp
            failures.append(resp)

        if len(failures) == 1:
            return failures[0]
        logger.error("All LLM providers failed: %s", ", ".join(r.provider for r in failures))
        return LLMResponse(
            content="",
            provider="none",
            model="none",
            success=False,
            error="; ".join(f"{provider_display_name(r.provider)} failed: {r.error}" for r in failures),
            latency_ms=round(sum(r.latency_ms for r in failures), 1),
            error_code=failures[-1].error_code,
        )


# Singleton LLM Service instance
llm_service = LLMService()
