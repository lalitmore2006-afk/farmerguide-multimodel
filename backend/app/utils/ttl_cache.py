"""
AgriMind AI — TTL Cache
A small thread-safe in-memory cache with expiry and a size cap, for responses from free external APIs
(weather, mandi prices), so repeated page loads don't spend their rate limits. Per process.
"""

import threading
import time
from collections import OrderedDict
from typing import Any, Hashable, Optional


class TTLCache:
    def __init__(self, ttl_seconds: float, max_items: int = 512, clock=time.monotonic):
        self.ttl = float(ttl_seconds)
        self.max_items = max_items
        self._clock = clock
        self._items: "OrderedDict[Hashable, tuple[float, Any]]" = OrderedDict()
        self._lock = threading.Lock()

    def get(self, key: Hashable) -> Optional[Any]:
        """The cached value, or None if it is missing or expired."""
        if self.ttl <= 0:
            return None
        with self._lock:
            item = self._items.get(key)
            if item is None:
                return None
            expires_at, value = item
            if expires_at <= self._clock():
                del self._items[key]
                return None
            self._items.move_to_end(key)
            return value

    def set(self, key: Hashable, value: Any) -> None:
        if self.ttl <= 0:
            return
        with self._lock:
            self._items[key] = (self._clock() + self.ttl, value)
            self._items.move_to_end(key)
            while len(self._items) > self.max_items:
                self._items.popitem(last=False)  # least recently used

    def clear(self) -> None:
        with self._lock:
            self._items.clear()
