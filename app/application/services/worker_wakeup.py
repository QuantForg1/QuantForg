"""Wake the VPS worker at once instead of letting it ask every few seconds.

The worker holds one request open (``GET /mt5-workers/slots/{host}?wait=20``).
A new broker account, a disconnect or a customer order calls :func:`wake`, the
open request returns, and the worker acts within a second. Quiet hours cost a few
requests a minute. The API runs as one process, so a counter is enough; the
worker also looks by itself after every wait.
"""

from __future__ import annotations

import asyncio
import threading
import uuid

_BOOT = uuid.uuid4().hex[:8]
_STEP_SECONDS = 0.3
_lock = threading.Lock()
_count = 0


def wake() -> None:
    global _count
    with _lock:
        _count += 1


def version() -> str:
    """Changes with every wake and with every API restart."""
    return f"{_BOOT}-{_count}"


async def wait_for_change(seen: str, seconds: float) -> None:
    """Return when something changed after ``seen``, or when the time is up."""
    loop = asyncio.get_running_loop()
    deadline = loop.time() + seconds
    # A counter, not an asyncio.Event: wake() is also called from worker threads.
    while version() == seen and loop.time() < deadline:  # noqa: ASYNC110
        await asyncio.sleep(_STEP_SECONDS)
