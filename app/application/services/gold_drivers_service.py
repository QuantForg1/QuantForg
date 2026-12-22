"""Gold drivers: institutional positioning, real yields and the dollar.

Sources (public, no key except Twelve Data, which is already configured):

* CFTC Commitments of Traders, disaggregated futures, COMEX gold (088691):
  managed money (hedge funds / CTAs) long, short, net, weekly change and the
  net's rank in the last 52 weeks; swap dealers (bank) net.
* US Treasury daily par REAL yield curve (10Y TIPS) and nominal 10Y: the
  opportunity cost of holding gold.
* EUR/USD from Twelve Data as the dollar gauge (EUR is ~58% of DXY).

Every fetch is cached and never raises; a missing source is reported as
unavailable. The output is context for the AI analysis and the dashboard; it
does not change the robot's entry rules (no backtested edge yet).
"""

from __future__ import annotations

import csv
import io
import os
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import httpx

from core.logging import get_logger

logger = get_logger(__name__)

COT_URL = "https://publicreporting.cftc.gov/resource/72hh-3qpy.json"
GOLD_CODE = "088691"
TREASURY_URL = (
    "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
    "daily-treasury-rates.csv/{year}/all"
)
_TTL = {"cot": 6 * 3600, "real": 3 * 3600, "nominal": 3 * 3600, "usd": 3600}


def drivers_enabled() -> bool:
    """Off in unit tests (no network) or with QF_GOLD_DRIVERS=off."""
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return False
    return (os.environ.get("QF_GOLD_DRIVERS") or "on").strip().lower() != "off"


def _num(value: Any) -> float | None:
    try:
        return float(str(value).replace(",", ""))
    except (TypeError, ValueError):
        return None


def summarize_cot(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Rows newest first (CFTC field names)."""
    if not rows:
        return {"available": False}
    nets: list[float] = []
    for r in rows:
        lng = _num(r.get("m_money_positions_long_all"))
        sht = _num(r.get("m_money_positions_short_all"))
        if lng is not None and sht is not None:
            nets.append(lng - sht)
    first = rows[0]
    long_ = _num(first.get("m_money_positions_long_all")) or 0.0
    short = _num(first.get("m_money_positions_short_all")) or 0.0
    net = long_ - short
    d_long = _num(first.get("change_in_m_money_long_all")) or 0.0
    d_short = _num(first.get("change_in_m_money_short_all")) or 0.0
    swap_net = (_num(first.get("swap_positions_long_all")) or 0.0) - (
        _num(first.get("swap__positions_short_all")) or 0.0
    )
    oi = _num(first.get("open_interest_all")) or 0.0
    rank = None
    if len(nets) >= 10:
        lo, hi = min(nets), max(nets)
        rank = round(100 * (net - lo) / (hi - lo)) if hi > lo else 50
    if rank is None:
        crowding = "unknown"
    elif rank >= 85:
        crowding = "crowded long (near 52-week high)"
    elif rank <= 15:
        crowding = "light long / near 52-week low"
    else:
        crowding = "mid-range"
    return {
        "available": True,
        "report_date": str(first.get("report_date_as_yyyy_mm_dd", ""))[:10],
        "managed_money_long": int(long_),
        "managed_money_short": int(short),
        "managed_money_net": int(net),
        "managed_money_net_change_week": int(d_long - d_short),
        "managed_money_net_pct_open_interest": (
            round(100 * net / oi, 1) if oi else None
        ),
        "managed_money_net_rank_52w_pct": rank,
        "positioning": crowding,
        "swap_dealers_net": int(swap_net),
        "open_interest": int(oi),
        "source": "CFTC Commitments of Traders (disaggregated, COMEX gold)",
    }


def summarize_yields(csv_text: str, column: str) -> dict[str, Any]:
    """Latest value of ``column`` with 1-day and 5-day changes (percent points)."""
    reader = csv.DictReader(io.StringIO(csv_text))
    key = next((f for f in reader.fieldnames or [] if f.strip() == column), None)
    if key is None:
        return {"available": False}
    rows = []
    for r in reader:
        v = _num(r.get(key))
        if v is not None:
            rows.append((str(r.get("Date", "")), v))
    if not rows:
        return {"available": False}
    latest_date, latest = rows[0]
    out: dict[str, Any] = {"available": True, "date": latest_date, "value": latest}
    if len(rows) > 1:
        out["change_1d"] = round(latest - rows[1][1], 3)
    if len(rows) > 5:
        out["change_5d"] = round(latest - rows[5][1], 3)
    return out


def summarize_usd(closes: list[float]) -> dict[str, Any]:
    """Dollar strength from EUR/USD closes (oldest first): USD up = EURUSD down."""
    if len(closes) < 2:
        return {"available": False}
    last = closes[-1]

    def usd_change(n: int) -> float | None:
        if len(closes) <= n:
            return None
        return round(-100 * (last / closes[-1 - n] - 1), 2)

    return {
        "available": True,
        "eurusd": round(last, 5),
        "usd_change_pct_1d": usd_change(1),
        "usd_change_pct_5d": usd_change(5),
        "source": "EUR/USD (Twelve Data), inverted as a dollar gauge",
    }


def read_drivers(drivers: dict[str, Any]) -> list[str]:
    """Plain, factual one-liners (no forecast)."""
    notes: list[str] = []
    real = drivers.get("us_real_yield_10y") or {}
    if real.get("available") and real.get("change_5d") is not None:
        ch = real["change_5d"]
        word = "fell" if ch < 0 else "rose" if ch > 0 else "was flat"
        tilt = (
            "a tailwind for gold"
            if ch < 0
            else "a headwind for gold" if ch > 0 else "neutral for gold"
        )
        notes.append(
            f"US 10Y real yield {word} {abs(ch):.2f} pts over 5 days to "
            f"{real['value']:.2f}% ({tilt})."
        )
    usd = drivers.get("usd") or {}
    if usd.get("available") and usd.get("usd_change_pct_5d") is not None:
        ch = usd["usd_change_pct_5d"]
        word = "strengthened" if ch > 0 else "weakened" if ch < 0 else "was flat"
        tilt = (
            "a headwind for gold"
            if ch > 0
            else "a tailwind for gold" if ch < 0 else "neutral"
        )
        notes.append(f"The dollar {word} {abs(ch):.2f}% over 5 days ({tilt}).")
    cot = drivers.get("cot") or {}
    if cot.get("available"):
        ch = cot["managed_money_net_change_week"]
        verb = "added" if ch > 0 else "cut" if ch < 0 else "kept"
        notes.append(
            f"Hedge funds {verb} {abs(ch):,} net long contracts in the week to "
            f"{cot['report_date']}; net {cot['managed_money_net']:,} "
            f"({cot['positioning']})."
        )
    return notes


class GoldDriversService:
    def __init__(
        self,
        *,
        http_get: Callable[[str, dict[str, Any] | None], httpx.Response] | None = None,
        twelve_closes: Callable[[], list[float]] | None = None,
    ) -> None:
        self._get = http_get or self._default_get
        self._twelve = twelve_closes or self._default_twelve
        self._cache: dict[str, tuple[float, dict[str, Any]]] = {}
        self._lock = threading.Lock()

    @staticmethod
    def _default_get(url: str, params: dict[str, Any] | None) -> httpx.Response:
        with httpx.Client(
            timeout=12.0,
            headers={"User-Agent": "QuantForg/1.0 (gold research)"},
            follow_redirects=True,
        ) as client:
            response = client.get(url, params=params)
            response.raise_for_status()
            return response

    @staticmethod
    def _default_twelve() -> list[float]:
        from core.config.settings import get_settings

        key = (getattr(get_settings(), "twelvedata_api_key", "") or "").strip()
        if not key:
            return []
        with httpx.Client(timeout=10.0) as client:
            data = client.get(
                "https://api.twelvedata.com/time_series",
                params={
                    "symbol": "EUR/USD",
                    "interval": "1day",
                    "outputsize": "10",
                    "order": "ASC",
                    "apikey": key,
                },
            ).json()
        return [float(v["close"]) for v in data.get("values") or []]

    def _cached(self, key: str, build: Callable[[], dict[str, Any]]) -> dict[str, Any]:
        now = time.monotonic()
        hit = self._cache.get(key)
        if hit and now - hit[0] < _TTL[key]:
            return hit[1]
        try:
            value = build()
        except Exception as exc:
            logger.warning(
                "gold_driver_fetch_failed", source=key, error=type(exc).__name__
            )
            value = {"available": False}
            if hit:  # keep the last good value, marked stale
                value = {**hit[1], "stale": True}
        self._cache[key] = (now, value)
        return value

    def _cot(self) -> dict[str, Any]:
        rows = self._get(
            COT_URL,
            {
                "cftc_contract_market_code": GOLD_CODE,
                "$order": "report_date_as_yyyy_mm_dd DESC",
                "$limit": "52",
            },
        ).json()
        return summarize_cot(rows if isinstance(rows, list) else [])

    def _treasury(self, curve: str, column: str) -> dict[str, Any]:
        year = datetime.now(UTC).year
        params = {"type": curve, "field_tdr_date_value": str(year), "_format": "csv"}
        text = self._get(TREASURY_URL.format(year=year), params).text
        out = summarize_yields(text, column)
        if not out.get("available"):  # early January: use last year too
            text = self._get(
                TREASURY_URL.format(year=year - 1),
                {**params, "field_tdr_date_value": str(year - 1)},
            ).text
            out = summarize_yields(text, column)
        return out

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            drivers: dict[str, Any] = {
                "cot": self._cached("cot", self._cot),
                "us_real_yield_10y": self._cached(
                    "real",
                    lambda: self._treasury("daily_treasury_real_yield_curve", "10 YR"),
                ),
                "us_nominal_yield_10y": self._cached(
                    "nominal",
                    lambda: self._treasury("daily_treasury_yield_curve", "10 Yr"),
                ),
                "usd": self._cached("usd", lambda: summarize_usd(self._twelve())),
            }
        drivers["read"] = read_drivers(drivers)
        drivers["as_of_utc"] = datetime.now(UTC).replace(microsecond=0).isoformat()
        return drivers


_SERVICE: GoldDriversService | None = None
_S_LOCK = threading.Lock()


def get_gold_drivers_service() -> GoldDriversService:
    global _SERVICE
    with _S_LOCK:
        if _SERVICE is None:
            _SERVICE = GoldDriversService()
        return _SERVICE
