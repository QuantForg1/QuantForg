"""Tiny in-process TTL cache with single-flight loading.

Public, rarely-changing reads (the course catalog and course pages) are cached
for a short time so bursts of traffic (crawlers, sitemap builds, ISR) do not
exhaust the database pooler. Writes call ``clear()``.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from typing import Any


class TTLCache:
    def __init__(self, ttl_seconds: float, max_items: int = 256) -> None:
        self.ttl = ttl_seconds
        self.max_items = max_items
        self._data: dict[str, tuple[float, Any]] = {}
        self._locks: dict[str, asyncio.Lock] = {}

    def clear(self) -> None:
        self._data.clear()

    def _fresh(self, key: str) -> tuple[bool, Any]:
        hit = self._data.get(key)
        if hit and hit[0] > time.monotonic():
            return True, hit[1]
        return False, None

    async def get_or_load(self, key: str, loader: Callable[[], Awaitable[Any]]) -> Any:
        ok, value = self._fresh(key)
        if ok:
            return value
        lock = self._locks.setdefault(key, asyncio.Lock())
        async with lock:
            ok, value = self._fresh(key)  # another request may have loaded it
            if ok:
                return value
            value = await loader()
            if len(self._data) >= self.max_items:
                self._data.pop(next(iter(self._data)))
            self._data[key] = (time.monotonic() + self.ttl, value)
            return value


PUBLIC_COURSES = TTLCache(ttl_seconds=120)
