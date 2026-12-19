"""Basic in-memory cache: a plain Python dict with time-based expiry."""
import copy
import os
import threading
import time
from typing import Any, Dict, Optional, Tuple


class TTLCache:
    def __init__(self, ttl_seconds: float = 60, time_func=time.time):
        self.ttl_seconds = ttl_seconds
        self._time = time_func
        self._store: Dict[str, Tuple[float, Any]] = {}  # key -> (expires_at, value)
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[Any]:
        """Return a copy of the cached value, or None if missing/expired."""
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            expires_at, value = entry
            if self._time() >= expires_at:  # expired -> drop it
                del self._store[key]
                return None
            return copy.deepcopy(value)

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            self._store[key] = (self._time() + self.ttl_seconds, copy.deepcopy(value))

    def delete(self, key: str) -> bool:
        with self._lock:
            return self._store.pop(key, None) is not None

    def clear(self) -> None:
        with self._lock:
            self._store.clear()

    def __contains__(self, key: str) -> bool:
        return self.get(key) is not None


def ticket_list_key(user_id: int) -> str:
    """Per-user cache key, so one user's data can never be served to another."""
    return f"tickets:user:{user_id}"


ticket_cache = TTLCache(ttl_seconds=float(os.getenv("CACHE_TTL_SECONDS", "60")))
