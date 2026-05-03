"""TTL caches for snapshot (30s) and suggest (60s)."""

from __future__ import annotations

import time
from typing import Any, Optional


class TTLCache:
    """Simple monotonic-clock TTL cache. Not LRU-bounded — fine for small key sets."""

    def __init__(self, ttl_seconds: float) -> None:
        self.ttl = ttl_seconds
        self._store: dict[Any, tuple[float, Any]] = {}

    def get(self, key: Any) -> Optional[Any]:
        entry = self._store.get(key)
        if entry is None:
            return None
        ts, value = entry
        if (time.monotonic() - ts) > self.ttl:
            self._store.pop(key, None)
            return None
        return value

    def set(self, key: Any, value: Any) -> None:
        self._store[key] = (time.monotonic(), value)

    def clear(self) -> None:
        self._store.clear()


# Module-level instances reused across requests
SNAPSHOT_CACHE = TTLCache(ttl_seconds=30.0)
SUGGEST_CACHE = TTLCache(ttl_seconds=60.0)


def snapshot_cache_key(server: str, connector: str, pair: str) -> tuple[str, str, str]:
    return (server, connector, pair)


CAPITAL_BUCKETS: list[tuple[float, str]] = [
    (100.0, "le_100"),
    (500.0, "le_500"),
    (1_000.0, "le_1k"),
    (10_000.0, "le_10k"),
    (100_000.0, "le_100k"),
]


def capital_bucket(capital_quote: float) -> str:
    for limit, label in CAPITAL_BUCKETS:
        if capital_quote <= limit:
            return label
    return "le_inf"


def suggest_cache_key(
    controller_type: str,
    controller_name: str,
    connector: str,
    pair: str,
    capital_quote: float,
    mode: str,
) -> tuple[str, str, str, str, str, str]:
    return (
        controller_type,
        controller_name,
        connector,
        pair,
        capital_bucket(capital_quote),
        mode,
    )
