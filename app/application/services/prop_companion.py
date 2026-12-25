"""Prop firm companion: watch a linked MT5 account against challenge rules.

The customer enters the rules of their challenge (presets are editable
starting points, not a statement of any firm's current terms). On every
Connect sync the account is checked; at 50%, 80% and 100% of the daily or
maximum loss, and when the target is reached, the customer gets one phone
notification (and a Telegram message when linked). Read-only: nothing here
can close or open trades.
"""

from __future__ import annotations

import json
import os
from datetime import UTC, date, datetime
from typing import Any
from uuid import uuid4

from core.logging import get_logger

logger = get_logger(__name__)

MAX_CHALLENGES_PER_USER = 10
THRESHOLDS = (50, 80, 100)

PRESETS: list[dict[str, Any]] = [
    {
        "id": "two-step-phase-1",
        "name": "2-step challenge, phase 1",
        "target_pct": 10,
        "daily_loss_pct": 5,
        "max_loss_pct": 10,
        "drawdown": "static",
        "min_days": 4,
    },
    {
        "id": "two-step-phase-2",
        "name": "2-step challenge, phase 2",
        "target_pct": 5,
        "daily_loss_pct": 5,
        "max_loss_pct": 10,
        "drawdown": "static",
        "min_days": 4,
    },
    {
        "id": "one-step",
        "name": "1-step challenge",
        "target_pct": 10,
        "daily_loss_pct": 3,
        "max_loss_pct": 6,
        "drawdown": "trailing",
        "min_days": 0,
    },
    {
        "id": "eight-percent",
        "name": "8% target, 5% daily, 10% max",
        "target_pct": 8,
        "daily_loss_pct": 5,
        "max_loss_pct": 10,
        "drawdown": "static",
        "min_days": 0,
    },
    {
        "id": "funded",
        "name": "Funded account (no target)",
        "target_pct": 0,
        "daily_loss_pct": 5,
        "max_loss_pct": 10,
        "drawdown": "static",
        "min_days": 0,
    },
]

_CREATE = """
CREATE TABLE IF NOT EXISTS public.prop_challenges (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    account_id TEXT NOT NULL,
    name TEXT NOT NULL,
    size NUMERIC NOT NULL,
    target_pct NUMERIC NOT NULL DEFAULT 0,
    daily_loss_pct NUMERIC NOT NULL,
    max_loss_pct NUMERIC NOT NULL,
    drawdown TEXT NOT NULL DEFAULT 'static',
    min_days INTEGER NOT NULL DEFAULT 0,
    start_date DATE NOT NULL,
    alerts JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS prop_challenges_account
    ON public.prop_challenges (account_id);
ALTER TABLE public.prop_challenges ENABLE ROW LEVEL SECURITY
"""
_MEM: dict[str, dict[str, Any]] = {}
_schema_ready = False


class PropError(ValueError):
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
    _MEM.clear()


def _f(v: Any) -> float:
    return float(v) if v is not None else 0.0


def _row(r: dict[str, Any]) -> dict[str, Any]:
    alerts = r.get("alerts") or {}
    if isinstance(alerts, str):
        try:
            alerts = json.loads(alerts)
        except ValueError:
            alerts = {}
    sd = r["start_date"]
    return {
        "id": r["id"],
        "account_id": r["account_id"],
        "name": r["name"],
        "size": _f(r["size"]),
        "target_pct": _f(r["target_pct"]),
        "daily_loss_pct": _f(r["daily_loss_pct"]),
        "max_loss_pct": _f(r["max_loss_pct"]),
        "drawdown": r.get("drawdown") or "static",
        "min_days": int(r.get("min_days") or 0),
        "start_date": sd.isoformat() if hasattr(sd, "isoformat") else str(sd),
        "alerts": alerts,
    }


def list_challenges(user_id: str) -> list[dict[str, Any]]:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT * FROM public.prop_challenges WHERE user_id = $1 "
            "ORDER BY created_at",
            user_id,
        )
    else:
        rows = [r for r in _MEM.values() if r["user_id"] == user_id]
    return [_row(dict(r)) for r in rows]


def _for_account(account_id: str) -> list[dict[str, Any]]:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT * FROM public.prop_challenges WHERE account_id = $1", account_id
        )
    else:
        rows = [r for r in _MEM.values() if r["account_id"] == account_id]
    return [dict(r) for r in rows]


def create_challenge(user_id: str, body: dict[str, Any]) -> dict[str, Any]:
    from app.application.services.qf_connect import get_account

    account_id = str(body.get("account_id") or "")
    if get_account(user_id, account_id) is None:
        raise PropError("Choose one of your linked accounts.")
    if len(list_challenges(user_id)) >= MAX_CHALLENGES_PER_USER:
        raise PropError(f"You can track up to {MAX_CHALLENGES_PER_USER} challenges.")

    def num(key: str, lo: float, hi: float) -> float:
        try:
            v = float(body.get(key))  # type: ignore[arg-type]
        except (TypeError, ValueError) as exc:
            raise PropError(f"{key} must be a number") from exc
        if not lo <= v <= hi:
            raise PropError(f"{key} must be between {lo:g} and {hi:g}")
        return v

    size = num("size", 100, 10_000_000)
    target = num("target_pct", 0, 100)
    daily = num("daily_loss_pct", 0.1, 50)
    max_loss = num("max_loss_pct", 0.1, 90)
    if daily > max_loss:
        raise PropError("The daily loss limit cannot be larger than the maximum loss.")
    min_days = int(num("min_days", 0, 60))
    drawdown = "trailing" if body.get("drawdown") == "trailing" else "static"
    try:
        start = date.fromisoformat(
            str(body.get("start_date") or datetime.now(UTC).date().isoformat())
        )
    except ValueError as exc:
        raise PropError("start_date must be YYYY-MM-DD") from exc
    name = " ".join(str(body.get("name") or "Prop challenge").split())[:60]
    row: dict[str, Any] = {
        "id": uuid4().hex,
        "user_id": user_id,
        "account_id": account_id,
        "name": name,
        "size": size,
        "target_pct": target,
        "daily_loss_pct": daily,
        "max_loss_pct": max_loss,
        "drawdown": drawdown,
        "min_days": min_days,
        "start_date": start,
        "alerts": {},
        "created_at": datetime.now(UTC),
    }
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "INSERT INTO public.prop_challenges (id, user_id, account_id, name, "
            "size, target_pct, "
            "daily_loss_pct, max_loss_pct, drawdown, min_days, start_date) "
            "VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11)",
            row["id"],
            user_id,
            account_id,
            name,
            size,
            target,
            daily,
            max_loss,
            drawdown,
            min_days,
            start,
        )
    else:
        _MEM[row["id"]] = row
    return _row(row)


def delete_challenge(user_id: str, challenge_id: str) -> None:
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "DELETE FROM public.prop_challenges WHERE id = $1 AND user_id = $2",
            challenge_id,
            user_id,
        )
        return
    r = _MEM.get(challenge_id)
    if r and r["user_id"] == user_id:
        _MEM.pop(challenge_id)


def evaluate(
    ch: dict[str, Any],
    account: dict[str, Any],
    trades: list[dict[str, Any]],
    peak_balance: float | None = None,
) -> dict[str, Any]:
    """Live status of one challenge (pure; numbers in the account currency)."""
    size = _f(ch["size"])
    balance = account.get("balance")
    equity = account.get("equity")
    if balance is None or equity is None:
        return {
            "state": "waiting",
            "message": "Waiting for the first sync from this account.",
        }
    balance, equity = float(balance), float(equity)
    day_start = account.get("day_start_balance")
    day_start = float(day_start) if day_start is not None else balance
    daily_limit = size * _f(ch["daily_loss_pct"]) / 100
    max_limit = size * _f(ch["max_loss_pct"]) / 100
    peak = max(size, float(peak_balance or 0), balance)
    floor = (
        (min(peak, size + max_limit) - max_limit)
        if ch.get("drawdown") == "trailing"
        else size - max_limit
    )
    daily_used = max(0.0, day_start - equity)
    max_used = max(0.0, (floor + max_limit) - equity)
    target_money = size * _f(ch["target_pct"]) / 100
    profit = balance - size
    start = str(ch["start_date"])
    days = sorted(
        {
            str(t["close_time"])[:10]
            for t in trades
            if str(t["close_time"])[:10] >= start
        }
    )
    daily_pct = 100 * daily_used / daily_limit if daily_limit else 0.0
    max_pct = 100 * max_used / max_limit if max_limit else 0.0
    if equity <= day_start - daily_limit + 1e-9:
        state = "breached_daily"
    elif equity <= floor + 1e-9:
        state = "breached_max"
    elif (
        target_money > 0
        and profit >= target_money
        and len(days) >= int(ch.get("min_days") or 0)
    ):
        state = "passed"
    elif target_money > 0 and profit >= target_money:
        state = "target_reached_need_days"
    else:
        state = "active"
    return {
        "state": state,
        "balance": round(balance, 2),
        "equity": round(equity, 2),
        "day_start_balance": round(day_start, 2),
        "daily_limit": round(daily_limit, 2),
        "daily_used": round(daily_used, 2),
        "daily_used_pct": round(min(daily_pct, 999), 1),
        "daily_room": round(max(0.0, daily_limit - daily_used), 2),
        "max_limit": round(max_limit, 2),
        "max_floor": round(floor, 2),
        "max_used": round(max_used, 2),
        "max_used_pct": round(min(max_pct, 999), 1),
        "max_room": round(max(0.0, equity - floor), 2),
        "target": round(target_money, 2),
        "profit": round(profit, 2),
        "target_pct_done": (
            round(100 * profit / target_money, 1) if target_money > 0 else None
        ),
        "trading_days": len(days),
        "min_days": int(ch.get("min_days") or 0),
    }


def _peak(account_id: str) -> float | None:
    from app.application.services.qf_connect import snapshots

    snaps = snapshots(account_id, since=datetime(2000, 1, 1, tzinfo=UTC))
    return max((s["balance"] or 0 for s in snaps), default=None)


def status_for_user(user_id: str) -> list[dict[str, Any]]:
    from app.application.services.qf_connect import get_account, list_trades

    out = []
    for ch in list_challenges(user_id):
        acc = get_account(user_id, ch["account_id"])
        if acc is None:
            out.append({**ch, "status": {"state": "account_removed"}, "account": None})
            continue
        trades = list_trades(user_id, account_id=ch["account_id"], days=400)
        peak = _peak(ch["account_id"]) if ch["drawdown"] == "trailing" else None
        out.append({**ch, "status": evaluate(ch, acc, trades, peak), "account": acc})
    return out


def _alert_keys(status: dict[str, Any], today: str) -> list[tuple[str, str, str]]:
    """(key, title, body) for every threshold crossed by this status."""
    keys: list[tuple[str, str, str]] = []
    for th in THRESHOLDS:
        if status.get("daily_used_pct", 0) >= th:
            keys.append(
                (
                    f"daily-{th}-{today}",
                    "Daily loss limit " + ("reached" if th == 100 else f"{th}% used"),
                    f"Used {status['daily_used']:,.2f} of {status['daily_limit']:,.2f} "
                    f"today. Room left: {status['daily_room']:,.2f}.",
                )
            )
        if status.get("max_used_pct", 0) >= th:
            keys.append(
                (
                    f"max-{th}",
                    "Maximum loss " + ("reached" if th == 100 else f"{th}% used"),
                    f"Equity {status['equity']:,.2f}; the account fails at "
                    f"{status['max_floor']:,.2f}.",
                )
            )
    if status.get("state") == "passed":
        keys.append(
            (
                "passed",
                "Challenge target reached",
                f"Profit {status['profit']:,.2f} with {status['trading_days']} trading "
                "days. Check your firm's dashboard to confirm.",
            )
        )
    return keys


def check_account(user_id: str, account_id: str, *, now: datetime | None = None) -> int:
    """Send any new threshold alerts for challenges on this account."""
    from app.application.services.qf_connect import get_account, list_trades

    challenges = _for_account(account_id)
    if not challenges:
        return 0
    acc = get_account(user_id, account_id)
    if acc is None:
        return 0
    trades = list_trades(user_id, account_id=account_id, days=400)
    today = (now or datetime.now(UTC)).date().isoformat()
    sent = 0
    for raw in challenges:
        ch = _row(raw)
        peak = _peak(account_id) if ch["drawdown"] == "trailing" else None
        status = evaluate(ch, acc, trades, peak)
        done = dict(ch["alerts"])
        new = [(k, t, b) for k, t, b in _alert_keys(status, today) if k not in done]
        if not new:
            continue
        # One message per sync: the most serious new alert.
        _key, title, body = new[-1]
        for k, _t, _b in new:
            done[k] = today
        _deliver(user_id, f"{ch['name']}: {title}", body)
        sent += 1
        if _db():
            from app.infrastructure.persistence.direct_postgres import execute

            execute(
                "UPDATE public.prop_challenges SET alerts = $1::jsonb WHERE id = $2",
                json.dumps(done),
                ch["id"],
            )
        else:
            _MEM[ch["id"]]["alerts"] = done
    return sent


def _deliver(user_id: str, title: str, body: str) -> None:
    try:
        from app.application.services.web_push_service import push_to_user

        push_to_user(user_id, title, body, "/prop-companion")
    except Exception as exc:
        logger.warning("prop_alert_push_failed", error=type(exc).__name__)
    try:
        from app.application.services import customer_telegram as ct
        from app.application.services.price_alerts import _linked_chat

        st = ct.status(user_id)
        if st.get("linked") and st.get("alerts_enabled"):
            for _uid, chat_id in _linked_chat(user_id):
                ct.send_message(chat_id, f"{title}\n{body}")
    except Exception as exc:
        logger.warning("prop_alert_telegram_failed", error=type(exc).__name__)
