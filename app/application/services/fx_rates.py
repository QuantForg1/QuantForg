"""Reference exchange rates (USD base) for showing prices in a visitor's currency
and for the free trader calculators.

Source: open.er-api.com (free daily reference rates, no key). Cached for six
hours; the last good copy is kept when a refresh fails. When no copy was ever
fetched the endpoint says so (``available: false``) instead of guessing.
These are reference rates, not dealing prices.
"""

from __future__ import annotations

import time
from threading import Lock
from typing import Any

import httpx

from core.logging import get_logger

logger = get_logger(__name__)

SOURCE_URL = "https://open.er-api.com/v6/latest/USD"
SOURCE_NAME = "open.er-api.com"
TTL_SECONDS = 6 * 3600

# Currencies the site shows. Kept small on purpose: the visitor's own and the
# majors the calculators need.
CURRENCIES = (
    "USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NZD", "CNY",
    "RWF", "KES", "UGX", "TZS", "BIF", "CDF", "ETB", "NGN", "GHS", "ZAR",
    "XOF", "XAF", "MAD", "EGP", "ZMW", "MWK", "MZN", "BWP", "NAD", "AED",
    "SAR", "INR", "PKR", "BRL", "MXN", "TRY", "SGD", "HKD",
)  # fmt: skip

_lock = Lock()
_cache: dict[str, Any] = {"at": 0.0, "data": None}


def _fetch(client: Any = None) -> dict[str, Any] | None:
    own = client is None
    c = client or httpx.Client(timeout=8.0)
    try:
        resp = c.get(SOURCE_URL)
        resp.raise_for_status()
        payload = resp.json()
    except Exception as exc:
        logger.warning("fx_rates_fetch_failed", error=type(exc).__name__)
        return None
    finally:
        if own:
            c.close()
    rates = payload.get("rates") if isinstance(payload, dict) else None
    if payload.get("result") != "success" or not isinstance(rates, dict):
        return None
    kept = {
        k: float(v)
        for k, v in rates.items()
        if k in CURRENCIES and isinstance(v, (int, float)) and v > 0
    }
    if "USD" not in kept:
        return None
    return {
        "base": "USD",
        "rates": kept,
        "updated": payload.get("time_last_update_utc"),
        "source": SOURCE_NAME,
    }


def rates(*, client: Any = None, now: float | None = None) -> dict[str, Any]:
    now = now if now is not None else time.time()
    with _lock:
        data = _cache["data"]
        fresh = data is not None and now - float(_cache["at"]) < TTL_SECONDS
    if not fresh:
        got = _fetch(client)
        if got is not None:
            with _lock:
                _cache["data"], _cache["at"] = got, now
            data = got
    if data is None:
        return {"available": False, "base": "USD", "rates": {}, "source": SOURCE_NAME}
    return {"available": True, **data}


def reset_for_tests() -> None:
    with _lock:
        _cache["data"], _cache["at"] = None, 0.0
