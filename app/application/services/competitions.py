"""Monthly demo trading competition.

• One competition per calendar month (UTC). Customers join with an account
  linked through QuantForg Connect that MT5 reports as demo or contest.
• Score = (net result of trades closed since joining + open profit) as a
  percentage of the equity at the moment of joining. Deposits and resets on
  the demo account therefore do not change the score.
• Risk rule: an entry whose equity falls 30% below its highest point since
  joining is disqualified. At least 5 closed trades are needed to be ranked.
• Results are frozen once the month ends. Prizes are granted by the owner.
"""

from __future__ import annotations

import os
import re
from datetime import UTC, datetime, timedelta
from typing import Any

from core.logging import get_logger

logger = get_logger(__name__)

MIN_TRADES = 5
MAX_DRAWDOWN_PCT = 30.0
JOIN_CLOSES_DAYS_BEFORE_END = 7
STALE_SYNC = timedelta(minutes=15)

_CREATE = """
CREATE TABLE IF NOT EXISTS public.competition_entries (
    month TEXT NOT NULL,
    user_id TEXT NOT NULL,
    account_id TEXT NOT NULL,
    display_name TEXT NOT NULL,
    start_equity NUMERIC NOT NULL,
    joined_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (month, user_id)
);
ALTER TABLE public.competition_entries ENABLE ROW LEVEL SECURITY;
CREATE TABLE IF NOT EXISTS public.competition_results (
    month TEXT NOT NULL,
    user_id TEXT NOT NULL,
    rank INTEGER,
    display_name TEXT NOT NULL,
    return_pct NUMERIC NOT NULL,
    trades INTEGER NOT NULL,
    max_drawdown_pct NUMERIC NOT NULL,
    status TEXT NOT NULL,
    finalized_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (month, user_id)
);
ALTER TABLE public.competition_results ENABLE ROW LEVEL SECURITY
"""
_ENTRIES: dict[tuple[str, str], dict[str, Any]] = {}
_RESULTS: dict[str, list[dict[str, Any]]] = {}
_schema_ready = False


class CompetitionError(ValueError):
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
    _ENTRIES.clear()
    _RESULTS.clear()


def enabled() -> bool:
    try:
        from app.application.services.trend_settings_store import trend_setting

        raw = trend_setting("QF_COMPETITIONS")
    except Exception:
        raw = os.environ.get("QF_COMPETITIONS")
    return str(raw if raw is not None else "on").strip().lower() not in {
        "0",
        "false",
        "off",
        "no",
    }


def month_of(now: datetime) -> str:
    return now.astimezone(UTC).strftime("%Y-%m")


def bounds(month: str) -> tuple[datetime, datetime]:
    y, m = (int(x) for x in month.split("-"))
    start = datetime(y, m, 1, tzinfo=UTC)
    end = datetime(y + (m == 12), 1 if m == 12 else m + 1, 1, tzinfo=UTC)
    return start, end


def clean_name(raw: str) -> str:
    name = re.sub(r"[^\w .\-]", "", " ".join(str(raw or "").split()), flags=re.UNICODE)
    name = name.strip(" .-")[:24]
    if len(name) < 3:
        raise CompetitionError("Choose a display name of 3 to 24 letters or digits.")
    return name


def _entries(month: str) -> list[dict[str, Any]]:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT * FROM public.competition_entries WHERE month = $1 "
            "ORDER BY joined_at",
            month,
        )
        return [dict(r) for r in rows]
    return [dict(e) for (m, _u), e in _ENTRIES.items() if m == month]


def my_entry(user_id: str, month: str) -> dict[str, Any] | None:
    return next((e for e in _entries(month) if e["user_id"] == user_id), None)


def join(
    user_id: str, account_id: str, display_name: str, *, now: datetime | None = None
) -> dict[str, Any]:
    from app.application.services.qf_connect import LIVE_SOURCES, get_account

    if not enabled():
        raise CompetitionError("The competition is closed right now.")
    now = now or datetime.now(UTC)
    month = month_of(now)
    _start, end = bounds(month)
    if end - now < timedelta(days=JOIN_CLOSES_DAYS_BEFORE_END):
        raise CompetitionError(
            "Entries for this month are closed. Join again on the 1st of next month."
        )
    if my_entry(user_id, month):
        raise CompetitionError("You have already joined this month's competition.")
    name = clean_name(display_name)
    if any(e["display_name"].lower() == name.lower() for e in _entries(month)):
        raise CompetitionError("That display name is taken this month.")
    acc = get_account(user_id, account_id)
    if acc is None:
        raise CompetitionError("Choose one of your linked accounts.")
    if acc["source"] not in LIVE_SOURCES:
        raise CompetitionError("Join with an account connected on the Broker page.")
    if acc["trade_mode"] not in ("demo", "contest"):
        raise CompetitionError("Competitions are for demo accounts only.")
    last = acc.get("last_sync_at")
    if not last or now - datetime.fromisoformat(str(last)) > STALE_SYNC:
        raise CompetitionError(
            "We have not read this account recently. Wait a few minutes and try again."
        )
    equity = float(acc.get("equity") or 0)
    if equity <= 0:
        raise CompetitionError("The account has no equity.")
    row = {
        "month": month,
        "user_id": user_id,
        "account_id": account_id,
        "display_name": name,
        "start_equity": equity,
        "joined_at": now,
    }
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        ok = fetch(
            "INSERT INTO public.competition_entries "
            "(month, user_id, account_id, display_name, start_equity, joined_at) "
            "VALUES ($1, $2, $3, $4, $5, $6) ON CONFLICT DO NOTHING RETURNING user_id",
            month,
            user_id,
            account_id,
            name,
            equity,
            now,
        )
        if not ok:
            raise CompetitionError("You have already joined this month's competition.")
    else:
        _ENTRIES[(month, user_id)] = row
    return row


def leave(user_id: str, *, now: datetime | None = None) -> None:
    month = month_of(now or datetime.now(UTC))
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "DELETE FROM public.competition_entries WHERE month = $1 AND user_id = $2",
            month,
            user_id,
        )
    else:
        _ENTRIES.pop((month, user_id), None)


def _score(entry: dict[str, Any], until: datetime) -> dict[str, Any]:
    from app.application.services.qf_connect import _raw_account, list_trades, snapshots

    joined = entry["joined_at"]
    joined = (
        joined if isinstance(joined, datetime) else datetime.fromisoformat(str(joined))
    )
    start_eq = float(entry["start_equity"])
    acc = _raw_account(entry["account_id"])
    trades = [
        t
        for t in list_trades(entry["user_id"], account_id=entry["account_id"], days=40)
        if joined <= datetime.fromisoformat(str(t["close_time"])) < until
    ]
    floating = float(acc.get("floating") or 0) if acc else 0.0
    pnl = sum(float(t["net"]) for t in trades) + floating
    equity_path = [start_eq] + [
        float(s["equity"])
        for s in snapshots(entry["account_id"], since=joined)
        if datetime.fromisoformat(str(s["at"])) < until
    ]
    # Drawdown on the deposit-neutral path: start + cumulative net.
    cum = start_eq
    peak = start_eq
    max_dd = 0.0
    for t in sorted(trades, key=lambda x: str(x["close_time"])):
        cum += float(t["net"])
        peak = max(peak, cum)
        max_dd = max(max_dd, 100 * (peak - cum) / peak if peak > 0 else 0.0)
    if equity_path and len(trades) == 0:
        low = min(equity_path)
        max_dd = max(max_dd, 100 * (start_eq - low) / start_eq if start_eq > 0 else 0.0)
    status = "ranked"
    if acc is None:
        status = "account_removed"
    elif acc.get("trade_mode") not in ("demo", "contest"):
        status = "not_demo"
    elif max_dd >= MAX_DRAWDOWN_PCT:
        status = "disqualified_drawdown"
    elif len(trades) < MIN_TRADES:
        status = "needs_trades"
    return {
        "user_id": entry["user_id"],
        "display_name": entry["display_name"],
        "return_pct": round(100 * pnl / start_eq, 2) if start_eq > 0 else 0.0,
        "trades": len(trades),
        "max_drawdown_pct": round(max_dd, 2),
        "status": status,
    }


def leaderboard(
    month: str | None = None, *, now: datetime | None = None
) -> dict[str, Any]:
    now = now or datetime.now(UTC)
    month = month or month_of(now)
    start, end = bounds(month)
    final = _final_results(month)
    if final is None and now >= end:
        final = finalize(month)
    if final is not None:
        rows = final
        live = False
    else:
        scored = [_score(e, min(now, end)) for e in _entries(month)]
        ranked = sorted(
            (r for r in scored if r["status"] == "ranked"),
            key=lambda r: (-r["return_pct"], r["max_drawdown_pct"]),
        )
        others = sorted(
            (r for r in scored if r["status"] != "ranked"),
            key=lambda r: -r["return_pct"],
        )
        rows = [dict(r, rank=i + 1) for i, r in enumerate(ranked)] + [
            dict(r, rank=None) for r in others
        ]
        live = True
    public = [
        {
            k: r[k]
            for k in (
                "rank",
                "display_name",
                "return_pct",
                "trades",
                "max_drawdown_pct",
                "status",
            )
        }
        for r in rows
    ]
    return {
        "month": month,
        "starts_at": start.isoformat(),
        "ends_at": end.isoformat(),
        "live": live,
        "open_for_entries": live
        and enabled()
        and end - now >= timedelta(days=JOIN_CLOSES_DAYS_BEFORE_END),
        "entries": len(rows),
        "rules": {
            "min_trades": MIN_TRADES,
            "max_drawdown_pct": MAX_DRAWDOWN_PCT,
            "join_closes_days_before_end": JOIN_CLOSES_DAYS_BEFORE_END,
        },
        "rows": public,
        "_private": rows,
    }


def _final_results(month: str) -> list[dict[str, Any]] | None:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT * FROM public.competition_results WHERE month = $1 "
            "ORDER BY rank NULLS LAST, return_pct DESC",
            month,
        )
        if not rows:
            return None
        return [
            {
                "user_id": r["user_id"],
                "rank": r["rank"],
                "display_name": r["display_name"],
                "return_pct": float(r["return_pct"]),
                "trades": int(r["trades"]),
                "max_drawdown_pct": float(r["max_drawdown_pct"]),
                "status": r["status"],
            }
            for r in rows
        ]
    return _RESULTS.get(month)


def finalize(month: str) -> list[dict[str, Any]]:
    """Freeze the results of a finished month (idempotent)."""
    _start, end = bounds(month)
    existing = _final_results(month)
    if existing is not None:
        return existing
    scored = [_score(e, end) for e in _entries(month)]
    ranked = sorted(
        (r for r in scored if r["status"] == "ranked"),
        key=lambda r: (-r["return_pct"], r["max_drawdown_pct"]),
    )
    rows = [dict(r, rank=i + 1) for i, r in enumerate(ranked)] + [
        dict(r, rank=None) for r in scored if r["status"] != "ranked"
    ]
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        for r in rows:
            execute(
                "INSERT INTO public.competition_results (month, user_id, rank, "
                "display_name, "
                "return_pct, trades, max_drawdown_pct, status) "
                "VALUES ($1,$2,$3,$4,$5,$6,$7,$8) ON CONFLICT DO NOTHING",
                month,
                r["user_id"],
                r["rank"],
                r["display_name"],
                r["return_pct"],
                r["trades"],
                r["max_drawdown_pct"],
                r["status"],
            )
    else:
        _RESULTS[month] = rows
    logger.info("competition_finalized", month=month, entries=len(rows))
    return rows


def winners_for_owner(month: str) -> list[dict[str, Any]]:
    """Top 3 of a finished month with emails, for granting prizes."""
    board = leaderboard(month)
    top = [r for r in board["_private"] if r.get("rank") in (1, 2, 3)]
    emails: dict[str, str] = {}
    if top and _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT id::text AS id, email FROM public.users "
            "WHERE id::text = ANY($1::text[])",
            [r["user_id"] for r in top],
        )
        emails = {str(r["id"]): str(r["email"]) for r in rows}
    return [dict(r, email=emails.get(r["user_id"])) for r in top]
