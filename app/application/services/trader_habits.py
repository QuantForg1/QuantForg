"""Discipline score, streaks and badges.

The score rewards following the trader's own plan, never trading more or
winning more: a day with three trades that respect every rule scores 100, a
profitable day that broke the daily stop does not. Days without trades are
neutral (they neither add to nor break a streak).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from core.logging import get_logger

logger = get_logger(__name__)

STREAK_MIN_SCORE = 80
DEFAULT_TZ = "Africa/Kigali"

DEFAULT_PLAN: dict[str, Any] = {
    "max_risk_pct": 1.0,
    "max_trades_per_day": 3,
    "daily_stop_pct": 3.0,
    "require_sl": True,
    "cooldown_min": 15,
}

_LIMITS = {
    "max_risk_pct": (0.1, 10.0),
    "max_trades_per_day": (1, 50),
    "daily_stop_pct": (0.5, 20.0),
    "cooldown_min": (0, 240),
}

# What each broken rule costs. Total is capped at 100.
_PENALTY = {
    "daily_stop": 40,
    "risk": 25,
    "too_many": 20,
    "no_sl": 20,
    "revenge": 15,
}

RULE_TEXT = {
    "daily_stop": "Went past the daily stop",
    "risk": "Lost more than the planned risk on a trade",
    "too_many": "More trades than the daily limit",
    "no_sl": "Trades closed without a stop loss",
    "revenge": "Opened a trade right after a loss",
}

BADGES: list[dict[str, str]] = [
    {"id": "plan_set", "name": "Plan written", "hint": "Saved your trading plan"},
    {"id": "linked", "name": "Connected", "hint": "Linked an MT5 account"},
    {
        "id": "first_clean",
        "name": "First clean day",
        "hint": "A day with a score of 100",
    },
    {
        "id": "streak_3",
        "name": "3-day streak",
        "hint": "3 disciplined trading days in a row",
    },
    {
        "id": "streak_7",
        "name": "7-day streak",
        "hint": "7 disciplined trading days in a row",
    },
    {
        "id": "streak_30",
        "name": "30-day streak",
        "hint": "30 disciplined trading days in a row",
    },
    {
        "id": "trades_50",
        "name": "50 trades journaled",
        "hint": "50 trades in your journal",
    },
    {
        "id": "trades_250",
        "name": "250 trades journaled",
        "hint": "250 trades in your journal",
    },
    {"id": "week_90", "name": "Steady week", "hint": "A week averaging 90 or more"},
]

_CREATE = """
CREATE TABLE IF NOT EXISTS public.trading_plans (
    user_id TEXT PRIMARY KEY,
    max_risk_pct NUMERIC NOT NULL,
    max_trades_per_day INT NOT NULL,
    daily_stop_pct NUMERIC NOT NULL,
    require_sl BOOLEAN NOT NULL DEFAULT TRUE,
    cooldown_min INT NOT NULL DEFAULT 15,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.trading_plans ENABLE ROW LEVEL SECURITY
"""
_MEM_PLANS: dict[str, dict[str, Any]] = {}
_schema_ready = False


class PlanError(ValueError):
    pass


def _db() -> bool:
    global _schema_ready
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return False
    from app.infrastructure.persistence.direct_postgres import (
        direct_postgres_available,
        execute,
    )

    if not direct_postgres_available():
        return False
    if not _schema_ready:
        for stmt in _CREATE.strip().split(";"):
            if stmt.strip():
                execute(stmt)
        _schema_ready = True
    return True


def reset_for_tests() -> None:
    _MEM_PLANS.clear()


# ------------------------------------------------------------------ plan


def get_plan(user_id: str) -> dict[str, Any] | None:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT max_risk_pct, max_trades_per_day, daily_stop_pct, require_sl, "
            "cooldown_min FROM public.trading_plans WHERE user_id = $1",
            user_id,
        )
        if not rows:
            return None
        r = rows[0]
        return {
            "max_risk_pct": float(r["max_risk_pct"]),
            "max_trades_per_day": int(r["max_trades_per_day"]),
            "daily_stop_pct": float(r["daily_stop_pct"]),
            "require_sl": bool(r["require_sl"]),
            "cooldown_min": int(r["cooldown_min"]),
        }
    p = _MEM_PLANS.get(user_id)
    return dict(p) if p else None


def clean_plan(raw: dict[str, Any]) -> dict[str, Any]:
    plan = dict(DEFAULT_PLAN)
    for key, (lo, hi) in _LIMITS.items():
        if key not in raw or raw[key] is None:
            continue
        try:
            v = float(raw[key])
        except (TypeError, ValueError) as exc:
            raise PlanError(f"{key} must be a number") from exc
        if not lo <= v <= hi:
            raise PlanError(f"{key} must be between {lo:g} and {hi:g}")
        plan[key] = int(v) if key in ("max_trades_per_day", "cooldown_min") else v
    if "require_sl" in raw:
        plan["require_sl"] = bool(raw["require_sl"])
    return plan


def save_plan(user_id: str, raw: dict[str, Any]) -> dict[str, Any]:
    plan = clean_plan(raw)
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "INSERT INTO public.trading_plans (user_id, max_risk_pct, "
            "max_trades_per_day, daily_stop_pct, require_sl, cooldown_min, "
            "updated_at) VALUES ($1, $2, $3, $4, $5, $6, NOW()) "
            "ON CONFLICT (user_id) DO UPDATE SET "
            "max_risk_pct = EXCLUDED.max_risk_pct, "
            "max_trades_per_day = EXCLUDED.max_trades_per_day, "
            "daily_stop_pct = EXCLUDED.daily_stop_pct, "
            "require_sl = EXCLUDED.require_sl, "
            "cooldown_min = EXCLUDED.cooldown_min, updated_at = NOW()",
            user_id,
            plan["max_risk_pct"],
            plan["max_trades_per_day"],
            plan["daily_stop_pct"],
            plan["require_sl"],
            plan["cooldown_min"],
        )
    else:
        _MEM_PLANS[user_id] = dict(plan)
    return plan


def user_timezone(user_id: str) -> str:
    if _db():
        try:
            from app.infrastructure.persistence.direct_postgres import fetch

            rows = fetch(
                "SELECT timezone FROM user_profiles WHERE user_id::text = $1",
                user_id,
            )
            tz = str(rows[0]["timezone"]) if rows and rows[0]["timezone"] else ""
            if tz and tz != "UTC":
                ZoneInfo(tz)
                return tz
        except Exception as exc:
            logger.debug("habits_tz_lookup_failed", error=type(exc).__name__)
    return DEFAULT_TZ


# ----------------------------------------------------------------- scoring


def _dt(v: Any) -> datetime:
    d = v if isinstance(v, datetime) else datetime.fromisoformat(str(v))
    return d if d.tzinfo else d.replace(tzinfo=UTC)


@dataclass
class DayScore:
    day: date
    trades: int
    net: float
    wins: int
    score: int
    broken: list[str]

    def public(self) -> dict[str, Any]:
        return {
            "date": self.day.isoformat(),
            "trades": self.trades,
            "net": round(self.net, 2),
            "wins": self.wins,
            "score": self.score,
            "broken": [{"id": b, "text": RULE_TEXT[b]} for b in self.broken],
        }


def score_day(
    day: date,
    trades: list[dict[str, Any]],
    plan: dict[str, Any],
    balance: float | None,
) -> DayScore:
    """Score one trading day. ``trades`` are that day's closed trades."""
    ordered = sorted(trades, key=lambda t: _dt(t["open_time"]))
    net = sum(float(t.get("net") or 0) for t in ordered)
    wins = sum(1 for t in ordered if float(t.get("net") or 0) > 0)
    broken: list[str] = []
    if len(ordered) > int(plan["max_trades_per_day"]):
        broken.append("too_many")
    if balance and balance > 0:
        if net < 0 and -net > balance * float(plan["daily_stop_pct"]) / 100:
            broken.append("daily_stop")
        # Losses are the visible part of risk; 25% tolerance for slippage.
        limit = balance * float(plan["max_risk_pct"]) / 100 * 1.25
        if any(float(t.get("net") or 0) < -limit for t in ordered):
            broken.append("risk")
    if plan.get("require_sl") and any(
        t.get("sl") is not None and float(t["sl"]) == 0 for t in ordered
    ):
        broken.append("no_sl")
    cooldown = timedelta(minutes=int(plan.get("cooldown_min") or 0))
    if cooldown:
        losses = [_dt(t["close_time"]) for t in ordered if float(t.get("net") or 0) < 0]
        for t in ordered:
            opened = _dt(t["open_time"])
            if any(c <= opened < c + cooldown for c in losses):
                broken.append("revenge")
                break
    score = max(0, 100 - sum(_PENALTY[b] for b in broken))
    return DayScore(day, len(ordered), net, wins, score, broken)


def daily_scores(
    trades: list[dict[str, Any]],
    plan: dict[str, Any],
    balance: float | None,
    tz: str,
) -> list[DayScore]:
    """Scores for every day that had trades, oldest first."""
    zone = ZoneInfo(tz)
    by_day: dict[date, list[dict[str, Any]]] = {}
    for t in trades:
        by_day.setdefault(_dt(t["close_time"]).astimezone(zone).date(), []).append(t)
    return [score_day(d, by_day[d], plan, balance) for d in sorted(by_day)]


def streaks(days: list[DayScore]) -> tuple[int, int]:
    """(current, best) runs of trading days scoring at least STREAK_MIN_SCORE."""
    best = run = 0
    for d in days:
        run = run + 1 if d.score >= STREAK_MIN_SCORE else 0
        best = max(best, run)
    return run, best


def earned_badges(
    *,
    plan_saved: bool,
    linked: bool,
    days: list[DayScore],
    total_trades: int,
) -> list[str]:
    _current, best = streaks(days)
    out: list[str] = []
    if plan_saved:
        out.append("plan_set")
    if linked:
        out.append("linked")
    if any(d.score == 100 for d in days):
        out.append("first_clean")
    for n in (3, 7, 30):
        if best >= n:
            out.append(f"streak_{n}")
    if total_trades >= 50:
        out.append("trades_50")
    if total_trades >= 250:
        out.append("trades_250")
    for i in range(len(days)):
        week = [d for d in days[i:] if (d.day - days[i].day).days < 7]
        if len(week) >= 3 and sum(d.score for d in week) / len(week) >= 90:
            out.append("week_90")
            break
    return out


def _balance(accounts: list[dict[str, Any]]) -> float | None:
    vals = [float(a["balance"]) for a in accounts if a.get("balance")]
    return max(vals) if vals else None


def overview(user_id: str, *, now: datetime | None = None) -> dict[str, Any]:
    from app.application.services import qf_connect as qc

    now = now or datetime.now(UTC)
    tz = user_timezone(user_id)
    saved = get_plan(user_id)
    plan = saved or dict(DEFAULT_PLAN)
    accounts = qc.list_accounts(user_id)
    trades = qc.list_trades(user_id, days=120)
    days = daily_scores(trades, plan, _balance(accounts), tz)
    current, best = streaks(days)
    today = now.astimezone(ZoneInfo(tz)).date()
    today_score = next((d for d in days if d.day == today), None)
    recent = [d for d in days if (today - d.day).days < 30]
    earned = set(
        earned_badges(
            plan_saved=saved is not None,
            linked=bool(accounts),
            days=days,
            total_trades=len(trades),
        )
    )
    avg = round(sum(d.score for d in recent) / len(recent)) if recent else None
    return {
        "timezone": tz,
        "plan": plan,
        "plan_saved": saved is not None,
        "linked": any(a["sync_status"] != qc.DISCONNECTED for a in accounts),
        "today": today_score.public() if today_score else None,
        "streak": current,
        "best_streak": best,
        "average_30d": avg,
        "days": [d.public() for d in recent],
        "badges": [dict(b, earned=b["id"] in earned) for b in BADGES],
        "streak_min_score": STREAK_MIN_SCORE,
    }
