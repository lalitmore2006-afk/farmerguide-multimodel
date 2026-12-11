"""
AgriMind AI — Rate Limiting
An in-memory sliding-window limiter (no extra dependency). It protects sign-in from password guessing
and the expensive endpoints (LLM chat, ViT inference) from abuse.

Limits are per process: with several worker processes each keeps its own counts, and they reset on
restart. A multi-process deployment needs a shared store (e.g. Redis) instead.
"""

import math
import threading
import time
from collections import deque

from fastapi import HTTPException, Request, status

from app.config import (
    RATE_LIMIT_CHAT, RATE_LIMIT_DISEASE, RATE_LIMIT_LIVE_DATA, RATE_LIMIT_LOGIN, RATE_LIMIT_LOGIN_IP,
    RATE_LIMIT_REGISTER, RATE_LIMIT_TRANSLATE,
)

# ─── Limiter ──────────────────────────────────────────────────────────────────

class SlidingWindowLimiter:
    """Allows at most `limit` hits per key within any `window_seconds` interval."""

    # Hard cap on tracked keys. At the cap, idle keys are pruned; if all are active, the oldest-created
    # keys are evicted (a dict keeps insertion order). Eviction can only forget hits, never block.
    MAX_KEYS = 10_000

    def __init__(self, limit: int, window_seconds: int, clock=time.monotonic):
        if limit < 1 or window_seconds < 1:
            raise ValueError("limit and window_seconds must be positive")
        self.limit = limit
        self.window = window_seconds
        self._clock = clock
        self._hits: dict[str, deque] = {}
        self._lock = threading.Lock()

    def hit(self, key: str) -> float:
        """Record a hit for `key`. Returns 0 if allowed, else the seconds until the next hit is allowed."""
        now = self._clock()
        cutoff = now - self.window
        with self._lock:
            hits = self._hits.get(key)
            if hits is None:
                if len(self._hits) >= self.MAX_KEYS:
                    self._prune(cutoff)
                hits = self._hits[key] = deque()
            while hits and hits[0] <= cutoff:
                hits.popleft()
            if len(hits) >= self.limit:
                return max(hits[0] + self.window - now, 0.001)
            hits.append(now)
            return 0.0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

    def _prune(self, cutoff: float) -> None:
        for key in [k for k, hits in self._hits.items() if not hits or hits[-1] <= cutoff]:
            del self._hits[key]
        # Prune leaves at most 90 % of the cap, so the full scan above runs at most once per ~1,000 new keys.
        excess = len(self._hits) - int(self.MAX_KEYS * 0.9)
        if excess > 0:
            for key in list(self._hits)[:excess]:
                del self._hits[key]


# ─── FastAPI helpers ──────────────────────────────────────────────────────────

def client_ip(request: Request) -> str:
    """The direct peer address. Behind a reverse proxy this is the proxy (X-Forwarded-For is not trusted)."""
    return request.client.host if request.client else "unknown"


def enforce(limiter: SlidingWindowLimiter, key: str, message: str) -> None:
    """Raise 429 with a Retry-After header when `key` is over its limit."""
    retry_after = limiter.hit(key)
    if retry_after:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=message,
            headers={"Retry-After": str(math.ceil(retry_after))},
        )


# ─── Application limiters (configured in app.config) ─────────────────────────

login_limiter = SlidingWindowLimiter(*RATE_LIMIT_LOGIN)
login_ip_limiter = SlidingWindowLimiter(*RATE_LIMIT_LOGIN_IP)
register_limiter = SlidingWindowLimiter(*RATE_LIMIT_REGISTER)
chat_limiter = SlidingWindowLimiter(*RATE_LIMIT_CHAT)
disease_limiter = SlidingWindowLimiter(*RATE_LIMIT_DISEASE)
live_data_limiter = SlidingWindowLimiter(*RATE_LIMIT_LIVE_DATA)
translate_limiter = SlidingWindowLimiter(*RATE_LIMIT_TRANSLATE)
ALL_LIMITERS = (login_limiter, login_ip_limiter, register_limiter, chat_limiter, disease_limiter, live_data_limiter)
