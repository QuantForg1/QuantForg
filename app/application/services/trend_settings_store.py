"""Admin-editable trend strategy settings, persisted in Postgres.

Each setting overrides the Railway env variable of the same name, so the
Admin Portal can tune the robot without a redeploy and the values survive
restarts. An unset (or deleted) setting falls back to the env variable.

Only tunables are here. Switching live execution on or off is deliberately
NOT a setting: that stays with ``QF_LIVE_STRATEGY`` and the Live Trading
control.
"""

from __future__ import annotations

import os
import re
import time
from collections.abc import Callable
from threading import Lock
from typing import Any

from core.logging import get_logger

logger = get_logger(__name__)

_CREATE = """
CREATE TABLE IF NOT EXISTS public.trend_strategy_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_by TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
)
"""

_LOCKDOWN = """
DO $lock$
BEGIN
  EXECUTE 'ALTER TABLE public.trend_strategy_settings ENABLE ROW LEVEL SECURITY';
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
    EXECUTE 'REVOKE ALL ON TABLE public.trend_strategy_settings FROM anon';
  END IF;
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
    EXECUTE 'REVOKE ALL ON TABLE public.trend_strategy_settings FROM authenticated';
  END IF;
END
$lock$;
"""

_HOURS = re.compile(
    r"^\s*\d{1,2}(\s*-\s*\d{1,2})?(\s*,\s*\d{1,2}(\s*-\s*\d{1,2})?)*\s*$"
)


def _tf_list(v: str) -> bool:
    parts = [p.strip().upper() for p in v.split(",") if p.strip()]
    return bool(parts) and all(p in {"H1", "M30", "M15", "M5"} for p in parts)


def _num(lo: float, hi: float) -> Callable[[str], bool]:
    def check(v: str) -> bool:
        try:
            x = float(v)
        except ValueError:
            return False
        return lo <= x <= hi

    return check


def _num_or_off(lo: float, hi: float) -> Callable[[str], bool]:
    inner = _num(lo, hi)

    def check(v: str) -> bool:
        return v.strip().lower() == "off" or inner(v)

    return check


def _verified_url(v: str) -> bool:
    from urllib.parse import urlparse

    u = urlparse(v.strip())
    host = (u.hostname or "").lower()
    allowed = ("myfxbook.com", "fxblue.com", "mql5.com", "fxbook.com")
    return u.scheme == "https" and any(
        host == h or host.endswith("." + h) for h in allowed
    )


def _onoff(v: str) -> bool:
    return v.strip().lower() in {"on", "off", "true", "false", "1", "0"}


SETTINGS: dict[str, dict[str, Any]] = {
    "QF_TREND_ENTRIES_SUSPENDED": {
        "help": (
            "On = the trend strategy opens no new trades (open trades keep "
            "their stop and target). Use it to suspend the strategy by hand."
        ),
        "label": "Suspend new trend entries",
        "check": _onoff,
    },
    "QF_TREND_EXTRA_TIMEFRAMES": {
        "help": (
            "Which charts may open trades. H1 is the tested core; M30 and M15 add "
            "trades; M5 trades often but loses most of it to the spread."
        ),
        "label": "Timeframes (H1, M30, M15, M5)",
        "check": _tf_list,
    },
    "QF_TREND_GATEWAY_TRADE_RISK_PCT": {
        "help": (
            "The per-trade risk cap set on the VPS gateway (default 15). The robot "
            "skips trades the gateway would refuse. This never raises your limits."
        ),
        "label": "VPS gateway cap per trade (%)",
        "check": _num(0.1, 20),
    },
    "QF_TREND_GATEWAY_BOOK_RISK_PCT": {
        "help": (
            "The cap for all open trades together set on the VPS gateway (default "
            "20). This never raises your limits."
        ),
        "label": "VPS gateway cap, all trades (%)",
        "check": _num(0.1, 30),
    },
    "QF_TREND_TRADING_HOURS_UTC": {
        "help": (
            "Hours (UTC) when new trades may open. Empty = all hours, which gave "
            "the most total R in the 2-year test."
        ),
        "label": "Trading hours UTC (empty = all), e.g. 7-17",
        "check": lambda v: bool(_HOURS.match(v)),
    },
    "QF_TREND_TRAIL_ATR": {
        "help": (
            "Moves the H1 stop behind price by this many ATR. Raises R per winner "
            "but lowered total R in tests."
        ),
        "label": "H1 trailing stop in ATR (0 = off)",
        "check": _num(0, 10),
    },
    "QF_TREND_LOSS_PAUSE": {
        "help": ("After 3 losing trades in a row, no new trades for 12 hours."),
        "label": "Pause 12h after 3 losses in a row",
        "check": _onoff,
    },
    "QF_TREND_EQUITY_MA": {
        "help": (
            "When the strategy's results fall below their 30-trade average, risk "
            "per trade is halved."
        ),
        "label": "Halve risk below the 30-trade equity average",
        "check": _onoff,
    },
    "QF_TREND_MIN_LOT_FLOOR": {
        "help": (
            "Off = when a protection reduces risk and one 0.01 lot costs more than "
            "the reduced amount, the trade is skipped. On = take one 0.01 lot only "
            "if it fits your full maximum risk per trade."
        ),
        "label": "Min-lot floor (alternative risk policy, default off)",
        "check": _onoff,
    },
    "QF_TREND_BREAKEVEN_R": {
        "help": (
            "M15/M5: at this profit (in R) the stop moves to entry. Default 1. "
            "'off' keeps the original stop (H1 always moves at 1R)."
        ),
        "label": "Breakeven for M15/M5 (R, default 1)",
        "check": _num_or_off(0.3, 3),
    },
    "QF_TREND_LOCK_AT_R": {
        "help": (
            "At this profit (in R) the stop locks in profit. "
            "Default 1.5; 'off' disables."
        ),
        "label": "Profit lock trigger (R, default 1.5)",
        "check": _num_or_off(0.5, 5),
    },
    "QF_TREND_LOCK_R": {
        "help": "Profit kept by the stop after the lock trigger, in R. Default 0.5.",
        "label": "Profit kept after lock (R, default 0.5)",
        "check": _num(0.1, 4),
    },
    "QF_TREND_STRUCTURE_EXIT": {
        "help": (
            "On = NEW trades aim for 4R instead of 2R and, from +1R, the stop "
            "follows the last confirmed swing (at +2R it is at least at "
            "breakeven). Trades already open keep their plan. Tested on "
            "2025-26: more total R than the current exits, fewer wins. "
            "Default off."
        ),
        "label": "Structure trailing stop (new trades)",
        "check": _onoff,
    },
    "QF_TREND_TARGET_TOUCH_CLOSE": {
        "help": (
            "On = close at market when the chart price touches the target "
            "(a SELL target fills on the ask, so the broker can miss it by the spread)."
        ),
        "label": "Close when the chart touches the target",
        "check": _onoff,
    },
    "QF_SMALL_ACCOUNT_MIN_LOT": {
        "help": (
            "Off = on small standard accounts (about $100) a trade is skipped when "
            "one 0.01 lot loses more than the risk per trade. On = take ONE 0.01 lot "
            "when nothing else is open and its loss at the stop stays within the "
            "small-account limit below. Higher risk: one loss can cost 8-15%."
        ),
        "label": "Small-account minimum lot (owner-approved, higher risk)",
        "check": _onoff,
    },
    "QF_SMALL_ACCOUNT_MAX_RISK_PCT": {
        "help": (
            "Largest loss, in % of equity, one minimum-lot trade may risk when the "
            "small-account minimum lot is on. Default 15, maximum 20."
        ),
        "label": "Small-account limit per trade (%, default 15)",
        "check": _num(1, 20),
    },
    "QF_TREND_HEALTH_COOLDOWN_DAYS": {
        "help": (
            "Days a strategy stays suspended by Strategy Health before it may trade "
            "again at half risk (probation)."
        ),
        "label": "Strategy Health pause before probation (days, default 5)",
        "check": _num(1, 20),
    },
    "QF_TREND_SPREAD_AWARE": {
        "help": (
            "Wait while the spread is more than twice the median our last "
            "entries paid (needs 20 trades). Default on."
        ),
        "label": "Spread-aware entries",
        "check": _onoff,
    },
    "QF_CUSTOMER_RISK_SIZING": {
        "help": (
            "Customer accounts: the lot is worked out at order time from the "
            "account's equity, the customer's risk % and the stop, in the "
            "account's own currency (cent accounts included). A minimum lot "
            "that would risk more than the budget is skipped. The max-lot "
            "setting stays the ceiling. Default on."
        ),
        "label": "Customer lot size from equity and risk %",
        "check": _onoff,
    },
    "QF_TREND_M15_QUALITY": {
        "help": (
            "M15 entries also need the H4 trend to agree and the close to break "
            "2 of the 20/40/55-bar channels. 2-year study with costs: PF 1.26 "
            "-> 1.50 and max drawdown 24% -> 13% on the test year, about 37 "
            "trades a month instead of 58. Default on."
        ),
        "label": "M15 quality filter (H4 trend + channel vote)",
        "check": _onoff,
    },
    "QF_TREND_ADAPTIVE_SEGMENTS": {
        "help": (
            "Skip a session or H1 trend strength whose own live results are "
            "clearly negative (30+ trades, whole 95% interval below zero). "
            "Default on."
        ),
        "label": "Adaptive sessions and regimes",
        "check": _onoff,
    },
    "QF_CUSTOMER_TRADE_ALERTS": {
        "help": (
            "On = customers who linked Telegram and have an active plan get a "
            "message when the robot opens or closes a trade. Default off."
        ),
        "label": "Customer Telegram trade alerts",
        "check": _onoff,
    },
    "QF_WEEKLY_EMAIL": {
        "help": (
            "On = every Monday, customers with an active plan get a short email "
            "with the robot's week and a link to their dashboard. Default off."
        ),
        "label": "Weekly customer email",
        "check": _onoff,
    },
    "QF_VERIFIED_TRACK_URL": {
        "help": (
            "https link to the account's independent verification page "
            "(Myfxbook, FXBlue or MQL5 Signals). Shown on the Track record page."
        ),
        "label": "Independent verification link",
        "check": _verified_url,
    },
    "QF_MORNING_BRIEF_TELEGRAM": {
        "help": (
            "On = the daily QuantForg AI morning brief (06:30 UTC, weekdays) is "
            "also sent to customers who linked Telegram. It always appears on "
            "the dashboard. Default off."
        ),
        "label": "Send the morning brief (Telegram + phone)",
        "check": _onoff,
    },
    "QF_DEMO_TRIAL": {
        "help": (
            "On = each customer can start one free 3-day robot trial that works "
            "only on accounts MT5 reports as demo. Off = no new trials and "
            "running trials stop. Default on."
        ),
        "label": "Free 3-day demo trial",
        "check": _onoff,
    },
    "QF_LIFECYCLE_EMAILS": {
        "help": (
            "On = new customers get three onboarding emails (day 1, 3 and 7) "
            "that name their next first step. Customers can switch them off. "
            "Default on."
        ),
        "label": "First-week onboarding emails",
        "check": _onoff,
    },
    "QF_COMPETITIONS": {
        "help": (
            "On = the monthly demo competition is open for entries and its "
            "leaderboard is public. Default on."
        ),
        "label": "Monthly demo competition",
        "check": _onoff,
    },
    "QF_AFFILIATE_RATE_PCT": {
        "help": (
            "Commission paid to affiliates on each confirmed payment by a "
            "customer they referred, in percent (0 = commissions off). "
            "Payouts are approved and sent by the owner. Default 20."
        ),
        "label": "Affiliate commission (%)",
        "check": _num(0, 50),
    },
    "QF_TREND_REDUCE_AFTER_LOSSES": {
        "help": (
            "After this many losses in a row, risk per trade is halved until a win. "
            "0 = off."
        ),
        "label": "Halve risk after N losses in a row (0 = off)",
        "check": _num(0, 20),
    },
}

_TTL_SECONDS = 30.0


class TrendSettingsStore:
    def __init__(self, *, memory_only: bool | None = None) -> None:
        self._lock = Lock()
        self._memory: dict[str, dict[str, Any]] = {}
        self._schema_ready = False
        self._cache: dict[str, dict[str, Any]] | None = None
        self._cache_at = 0.0
        if memory_only is None:
            memory_only = bool(os.environ.get("PYTEST_CURRENT_TEST"))
        self._memory_only = memory_only

    def _db(self) -> bool:
        if self._memory_only:
            return False
        from app.infrastructure.persistence.direct_postgres import (
            direct_postgres_available,
            execute,
        )

        if not direct_postgres_available():
            return False
        if not self._schema_ready:
            execute(_CREATE)
            execute(_LOCKDOWN)
            self._schema_ready = True
        return True

    def all(self) -> dict[str, dict[str, Any]]:
        now = time.monotonic()
        if self._cache is not None and now - self._cache_at < _TTL_SECONDS:
            return self._cache
        rows: dict[str, dict[str, Any]] = {}
        try:
            if self._db():
                from app.infrastructure.persistence.direct_postgres import fetch

                for r in fetch(
                    "SELECT key, value, updated_by, updated_at "
                    "FROM public.trend_strategy_settings"
                ):
                    rows[str(r["key"])] = {
                        "value": str(r["value"]),
                        "updated_by": r.get("updated_by"),
                        "updated_at": (
                            r["updated_at"].isoformat() if r.get("updated_at") else None
                        ),
                    }
            else:
                with self._lock:
                    rows = dict(self._memory)
        except Exception as exc:  # keep trading on env values
            logger.warning("trend settings read failed: %s", exc)
            return self._cache or {}
        self._cache, self._cache_at = rows, now
        return rows

    def set(self, key: str, value: str | None, *, by: str | None) -> None:
        if key not in SETTINGS:
            raise ValueError(f"unknown setting {key}")
        if value is not None:
            value = value.strip()
            if value == "" and key == "QF_TREND_TRADING_HOURS_UTC":
                value = None  # empty hours = all hours = env fallback
            elif not SETTINGS[key]["check"](value):
                raise ValueError(f"invalid value for {key}")
        if self._db():
            from app.infrastructure.persistence.direct_postgres import execute

            if value is None:
                execute(
                    "DELETE FROM public.trend_strategy_settings WHERE key = $1", key
                )
            else:
                execute(
                    "INSERT INTO public.trend_strategy_settings (key, value, "
                    "updated_by, updated_at) VALUES ($1,$2,$3,NOW()) ON CONFLICT "
                    "(key) DO UPDATE SET value = EXCLUDED.value, updated_by = "
                    "EXCLUDED.updated_by, updated_at = NOW()",
                    key,
                    value,
                    by,
                )
        else:
            with self._lock:
                if value is None:
                    self._memory.pop(key, None)
                else:
                    self._memory[key] = {"value": value, "updated_by": by}
        self._cache = None

    def describe(self) -> list[dict[str, Any]]:
        stored = self.all()
        out = []
        for key, meta in SETTINGS.items():
            row = stored.get(key)
            out.append(
                {
                    "key": key,
                    "label": meta["label"],
                    "help": meta.get("help", ""),
                    "value": row["value"] if row else None,
                    "env_value": os.environ.get(key),
                    "effective": trend_setting(key),
                    "source": "admin" if row else "env",
                    "updated_by": row.get("updated_by") if row else None,
                    "updated_at": row.get("updated_at") if row else None,
                }
            )
        return out


_STORE: TrendSettingsStore | None = None


def get_trend_settings_store() -> TrendSettingsStore:
    global _STORE
    if _STORE is None:
        _STORE = TrendSettingsStore()
    return _STORE


def reset_trend_settings_store_for_tests() -> None:
    global _STORE
    _STORE = None


def trend_setting(name: str) -> str | None:
    """Admin value when set, else the env variable of the same name."""
    if name in SETTINGS:
        row = get_trend_settings_store().all().get(name)
        if row is not None:
            return str(row["value"])
    return os.environ.get(name)
