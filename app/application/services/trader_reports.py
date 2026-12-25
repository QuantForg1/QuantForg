"""Daily and weekly trading reports.

Each report has a fixed, factual part (numbers from the journal and the
discipline score) and, when the AI is available, three short coaching lines
written in the trader's language. Sent to Telegram and as a phone
notification, and kept for the in-app history.
"""

from __future__ import annotations

import asyncio
import json
import os
import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from app.application.services import trader_habits as th
from core.logging import get_logger

logger = get_logger(__name__)

LANGUAGES = {
    "en": "English",
    "rw": "Kinyarwanda",
    "sw": "Swahili",
    "fr": "French",
}

_CREATE = """
CREATE TABLE IF NOT EXISTS public.report_prefs (
    user_id TEXT PRIMARY KEY,
    daily BOOLEAN NOT NULL DEFAULT TRUE,
    weekly BOOLEAN NOT NULL DEFAULT TRUE,
    language TEXT NOT NULL DEFAULT 'en',
    hour INT NOT NULL DEFAULT 21,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.report_prefs ENABLE ROW LEVEL SECURITY;
CREATE TABLE IF NOT EXISTS public.trader_reports (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    period TEXT NOT NULL,
    body JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, kind, period)
);
CREATE INDEX IF NOT EXISTS trader_reports_user_time
    ON public.trader_reports (user_id, created_at DESC);
ALTER TABLE public.trader_reports ENABLE ROW LEVEL SECURITY
"""
DEFAULT_PREFS = {"daily": True, "weekly": True, "language": "en", "hour": 21}
_MEM_PREFS: dict[str, dict[str, Any]] = {}
_MEM_REPORTS: dict[str, dict[str, Any]] = {}
_schema_ready = False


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
    _MEM_PREFS.clear()
    _MEM_REPORTS.clear()


# ------------------------------------------------------------------ prefs


def get_prefs(user_id: str) -> dict[str, Any]:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT daily, weekly, language, hour FROM public.report_prefs "
            "WHERE user_id = $1",
            user_id,
        )
        if rows:
            r = rows[0]
            return {
                "daily": bool(r["daily"]),
                "weekly": bool(r["weekly"]),
                "language": str(r["language"]),
                "hour": int(r["hour"]),
            }
        return dict(DEFAULT_PREFS)
    return dict(_MEM_PREFS.get(user_id) or DEFAULT_PREFS)


def save_prefs(user_id: str, raw: dict[str, Any]) -> dict[str, Any]:
    p = get_prefs(user_id)
    if "daily" in raw:
        p["daily"] = bool(raw["daily"])
    if "weekly" in raw:
        p["weekly"] = bool(raw["weekly"])
    if "language" in raw:
        lang = str(raw["language"])
        if lang not in LANGUAGES:
            raise ValueError("Unknown language")
        p["language"] = lang
    if "hour" in raw:
        h = int(raw["hour"])
        if not 0 <= h <= 23:
            raise ValueError("Hour must be 0 to 23")
        p["hour"] = h
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "INSERT INTO public.report_prefs (user_id, daily, weekly, language, "
            "hour, updated_at) VALUES ($1, $2, $3, $4, $5, NOW()) "
            "ON CONFLICT (user_id) DO UPDATE SET daily = EXCLUDED.daily, "
            "weekly = EXCLUDED.weekly, language = EXCLUDED.language, "
            "hour = EXCLUDED.hour, updated_at = NOW()",
            user_id,
            p["daily"],
            p["weekly"],
            p["language"],
            p["hour"],
        )
    else:
        _MEM_PREFS[user_id] = dict(p)
    return p


# ---------------------------------------------------------------- reports


def _stats(trades: list[dict[str, Any]]) -> dict[str, Any]:
    nets = [float(t.get("net") or 0) for t in trades]
    wins = [n for n in nets if n > 0]
    losses = [n for n in nets if n < 0]
    by_symbol: dict[str, float] = {}
    for t in trades:
        s = str(t.get("symbol") or "?")
        by_symbol[s] = by_symbol.get(s, 0.0) + float(t.get("net") or 0)
    best = max(nets) if nets else None
    worst = min(nets) if nets else None
    return {
        "trades": len(nets),
        "net": round(sum(nets), 2),
        "win_rate": round(100 * len(wins) / len(nets)) if nets else None,
        "avg_win": round(sum(wins) / len(wins), 2) if wins else None,
        "avg_loss": round(sum(losses) / len(losses), 2) if losses else None,
        "best": round(best, 2) if best is not None else None,
        "worst": round(worst, 2) if worst is not None else None,
        "by_symbol": {k: round(v, 2) for k, v in sorted(by_symbol.items())},
    }


def build_report(
    user_id: str,
    kind: str,
    *,
    now: datetime | None = None,
    trades: list[dict[str, Any]] | None = None,
) -> dict[str, Any] | None:
    """Facts for today's (daily) or the last 7 days' (weekly) report."""
    from app.application.services import qf_connect as qc

    now = now or datetime.now(UTC)
    tz = th.user_timezone(user_id)
    zone = ZoneInfo(tz)
    today = now.astimezone(zone).date()
    plan = th.get_plan(user_id) or dict(th.DEFAULT_PLAN)
    accounts = qc.list_accounts(user_id)
    balance = th._balance(accounts)
    all_trades = trades if trades is not None else qc.list_trades(user_id, days=60)
    start = today if kind == "daily" else today - timedelta(days=6)
    period_trades = [
        t
        for t in all_trades
        if start <= th._dt(t["close_time"]).astimezone(zone).date() <= today
    ]
    if not period_trades:
        return None
    days = th.daily_scores(all_trades, plan, balance, tz)
    period_days = [d for d in days if start <= d.day <= today]
    current, best = th.streaks(days)
    broken: dict[str, int] = {}
    for d in period_days:
        for b in d.broken:
            broken[b] = broken.get(b, 0) + 1
    score = (
        round(sum(d.score for d in period_days) / len(period_days))
        if period_days
        else None
    )
    currency = next((a["currency"] for a in accounts if a.get("currency")), "USD")
    return {
        "kind": kind,
        "period": today.isoformat() if kind == "daily" else f"{start}..{today}",
        "from": start.isoformat(),
        "to": today.isoformat(),
        "timezone": tz,
        "currency": currency,
        "stats": _stats(period_trades),
        "score": score,
        "streak": current,
        "best_streak": best,
        "broken": [
            {"id": k, "text": th.RULE_TEXT[k], "days": v}
            for k, v in sorted(broken.items(), key=lambda x: -x[1])
        ],
        "days": [d.public() for d in period_days],
    }


def _money(v: float | None, cur: str) -> str:
    if v is None:
        return "-"
    return f"{'+' if v > 0 else ''}{v:,.2f} {cur}"


def facts_text(r: dict[str, Any]) -> str:
    s = r["stats"]
    cur = r["currency"]
    title = "Today" if r["kind"] == "daily" else "This week"
    lines = [
        f"QuantForg {'daily' if r['kind'] == 'daily' else 'weekly'} report",
        f"{title}: {s['trades']} trade{'s' if s['trades'] != 1 else ''}, "
        f"{_money(s['net'], cur)}"
        + (f", {s['win_rate']}% won" if s["win_rate"] is not None else ""),
    ]
    if r["score"] is not None:
        lines.append(
            f"Discipline score: {r['score']}/100 · streak {r['streak']} day"
            f"{'s' if r['streak'] != 1 else ''}"
        )
    if r["broken"]:
        lines.append("Rules broken: " + "; ".join(b["text"] for b in r["broken"]))
    else:
        lines.append("Every rule in your plan was respected.")
    return "\n".join(lines)


_COACH_INSTRUCTIONS = (
    "You are QuantForg's trading coach. You receive the facts of a trader's "
    "own closed trades and their discipline score against their own plan. "
    "Write exactly three short lines in {language}: 1) what went well, "
    "2) the one mistake that cost the most (or the biggest risk if none), "
    "3) one concrete thing to do in the next session. Under 60 words in total. "
    "Use only the numbers given. Never predict prices, never promise profits, "
    "never tell them to trade more. Plain text, no markdown, no emoji."
)


async def coach_lines(
    report: dict[str, Any], language: str, *, client: Any = None
) -> str | None:
    """Three AI coaching lines, or None when the AI is unavailable."""
    from app.infrastructure.ai.openai_responses import extract_output_text

    if client is None:
        try:
            from app.application.services.market_assistant import assistant_client
            from core.config.settings import get_settings

            client = assistant_client(get_settings())
        except Exception:
            client = None
    if client is None:
        return None
    facts = {k: report[k] for k in ("kind", "currency", "stats", "score", "broken")}
    try:
        payload = await client.create_response(
            input_text=json.dumps(facts, default=str),
            instructions=_COACH_INSTRUCTIONS.format(
                language=LANGUAGES.get(language, "English")
            ),
            timeout_seconds=40.0,
            max_output_tokens=400,
        )
        text = extract_output_text(payload).strip()
        return text[:800] or None
    except Exception as exc:
        logger.warning("report_coach_failed", error=type(exc).__name__)
        return None


def _store(user_id: str, report: dict[str, Any]) -> bool:
    """Save once per (user, kind, period). False when it already existed."""
    rid = str(uuid.uuid4())
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "INSERT INTO public.trader_reports (id, user_id, kind, period, body) "
            "VALUES ($1, $2, $3, $4, $5::jsonb) "
            "ON CONFLICT (user_id, kind, period) DO NOTHING RETURNING id",
            rid,
            user_id,
            report["kind"],
            report["period"],
            json.dumps(report, default=str),
        )
        return bool(rows)
    key = f"{user_id}|{report['kind']}|{report['period']}"
    if key in _MEM_REPORTS:
        return False
    _MEM_REPORTS[key] = dict(report, id=rid, created_at=datetime.now(UTC).isoformat())
    return True


def _exists(user_id: str, kind: str, period: str) -> bool:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        return bool(
            fetch(
                "SELECT 1 FROM public.trader_reports "
                "WHERE user_id = $1 AND kind = $2 AND period = $3",
                user_id,
                kind,
                period,
            )
        )
    return f"{user_id}|{kind}|{period}" in _MEM_REPORTS


def list_reports(user_id: str, limit: int = 30) -> list[dict[str, Any]]:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT id, body, created_at FROM public.trader_reports "
            "WHERE user_id = $1 ORDER BY created_at DESC LIMIT $2",
            user_id,
            limit,
        )
        out = []
        for r in rows:
            body = r["body"] if isinstance(r["body"], dict) else json.loads(r["body"])
            out.append(dict(body, id=r["id"], created_at=r["created_at"].isoformat()))
        return out
    items = [v for k, v in _MEM_REPORTS.items() if k.startswith(f"{user_id}|")]
    return sorted(items, key=lambda r: r["created_at"], reverse=True)[:limit]


def deliver(user_id: str, report: dict[str, Any]) -> None:
    text = facts_text(report)
    if report.get("coach"):
        text += "\n\n" + str(report["coach"])
    try:
        from app.application.services.web_push_service import push_to_user

        title = "Your daily report" if report["kind"] == "daily" else "Your week"
        push_to_user(user_id, title, text.split("\n", 1)[1][:180], "/discipline")
    except Exception as exc:
        logger.warning("report_push_failed", error=type(exc).__name__)
    try:
        from app.application.services import customer_telegram as ct
        from app.application.services.price_alerts import _linked_chat

        st = ct.status(user_id)
        if st.get("linked") and st.get("alerts_enabled"):
            for _uid, chat_id in _linked_chat(user_id):
                ct.send_message(chat_id, text)
    except Exception as exc:
        logger.warning("report_telegram_failed", error=type(exc).__name__)


async def generate(
    user_id: str,
    kind: str,
    *,
    now: datetime | None = None,
    send: bool = True,
    client: Any = None,
) -> dict[str, Any] | None:
    report = await asyncio.to_thread(build_report, user_id, kind, now=now)
    if report is None:
        return None
    if send and await asyncio.to_thread(
        _exists, user_id, report["kind"], report["period"]
    ):
        return None  # already sent; do not pay for the AI again
    prefs = await asyncio.to_thread(get_prefs, user_id)
    report["language"] = prefs["language"]
    report["coach"] = await coach_lines(report, prefs["language"], client=client)
    is_new = await asyncio.to_thread(_store, user_id, report)
    if send and is_new:
        await asyncio.to_thread(deliver, user_id, report)
    return report


# ------------------------------------------------------------------- loop


def _candidates() -> list[str]:
    """Users with a linked journal account."""
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        return [
            str(r["user_id"])
            for r in fetch("SELECT DISTINCT user_id FROM public.connect_accounts")
        ]
    from app.application.services import qf_connect as qc

    return sorted({str(a["user_id"]) for a in qc._ACCOUNTS.values()})


def due_kinds(prefs: dict[str, Any], local_now: datetime) -> list[str]:
    """Reports due in this local hour. Weekly goes out on Sunday."""
    if local_now.hour != int(prefs["hour"]):
        return []
    kinds = ["daily"] if prefs["daily"] else []
    if prefs["weekly"] and local_now.weekday() == 6:
        kinds.append("weekly")
    return kinds


async def run_once(*, now: datetime | None = None) -> int:
    now = now or datetime.now(UTC)
    sent = 0
    for user_id in await asyncio.to_thread(_candidates):
        try:
            prefs = await asyncio.to_thread(get_prefs, user_id)
            tz = await asyncio.to_thread(th.user_timezone, user_id)
            for kind in due_kinds(prefs, now.astimezone(ZoneInfo(tz))):
                if await generate(user_id, kind, now=now):
                    sent += 1
        except Exception as exc:
            logger.warning("report_user_failed", error=type(exc).__name__)
    return sent


async def report_loop(interval_s: float = 600.0) -> None:
    """Every 10 minutes; each report is stored once, so repeats are harmless."""
    while True:
        try:
            n = await run_once()
            if n:
                logger.info("reports_sent", count=n)
        except Exception:
            logger.exception("report_loop_failed")
        await asyncio.sleep(interval_s)


def period_label(d: date) -> str:
    return d.strftime("%a %d %b")
