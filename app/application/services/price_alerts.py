"""Customer gold price alerts: 'tell me when XAUUSD reaches 4,300'.

Checked every 30 seconds against the public live price. A triggered alert
fires once: an in-app notification row and, when linked, a Telegram message.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from core.logging import get_logger

logger = get_logger(__name__)

MAX_ACTIVE_PER_USER = 10
_CREATE = """
CREATE TABLE IF NOT EXISTS public.price_alerts (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    symbol TEXT NOT NULL DEFAULT 'XAUUSD',
    direction TEXT NOT NULL CHECK (direction IN ('above', 'below')),
    level NUMERIC NOT NULL,
    note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    triggered_at TIMESTAMPTZ,
    triggered_price NUMERIC
);
CREATE INDEX IF NOT EXISTS price_alerts_active ON public.price_alerts (triggered_at)
    WHERE triggered_at IS NULL;
ALTER TABLE public.price_alerts ENABLE ROW LEVEL SECURITY
"""
_MEMORY: dict[str, dict[str, Any]] = {}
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
    _MEMORY.clear()


def _row(r: dict[str, Any]) -> dict[str, Any]:
    def iso(v: Any) -> Any:
        return v.isoformat() if hasattr(v, "isoformat") else v

    return {
        "id": r["id"],
        "symbol": r.get("symbol", "XAUUSD"),
        "direction": r["direction"],
        "level": float(r["level"]),
        "note": r.get("note"),
        "created_at": iso(r.get("created_at")),
        "triggered_at": iso(r.get("triggered_at")),
        "triggered_price": (
            float(r["triggered_price"])
            if r.get("triggered_price") is not None
            else None
        ),
    }


def list_for(user_id: str) -> list[dict[str, Any]]:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT * FROM public.price_alerts WHERE user_id = $1 "
            "ORDER BY triggered_at IS NOT NULL, created_at DESC LIMIT 50",
            user_id,
        )
        return [_row(dict(r)) for r in rows]
    return [
        _row(r)
        for r in sorted(
            _MEMORY.values(), key=lambda x: str(x["created_at"]), reverse=True
        )
        if r["user_id"] == user_id
    ]


def create(
    user_id: str, *, direction: str, level: float, note: str | None = None
) -> dict[str, Any]:
    if direction not in {"above", "below"}:
        raise ValueError("direction must be above or below")
    if not 100 <= level <= 100_000:
        raise ValueError("level out of range")
    active = [a for a in list_for(user_id) if not a["triggered_at"]]
    if len(active) >= MAX_ACTIVE_PER_USER:
        raise ValueError(f"at most {MAX_ACTIVE_PER_USER} active alerts")
    row: dict[str, Any] = {
        "id": uuid4().hex,
        "user_id": user_id,
        "symbol": "XAUUSD",
        "direction": direction,
        "level": round(float(level), 2),
        "note": (note or "")[:120] or None,
        "created_at": datetime.now(UTC),
        "triggered_at": None,
        "triggered_price": None,
    }
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "INSERT INTO public.price_alerts (id, user_id, direction, level, note) "
            "VALUES ($1, $2, $3, $4, $5)",
            row["id"],
            user_id,
            direction,
            row["level"],
            row["note"],
        )
    else:
        _MEMORY[str(row["id"])] = row
    return _row(row)


def delete(user_id: str, alert_id: str) -> None:
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "DELETE FROM public.price_alerts WHERE id = $1 AND user_id = $2",
            alert_id,
            user_id,
        )
    elif _MEMORY.get(alert_id, {}).get("user_id") == user_id:
        _MEMORY.pop(alert_id, None)


def crossed(direction: str, level: float, price: float) -> bool:
    return price >= level if direction == "above" else price <= level


def check(price: float, *, now: datetime | None = None) -> list[dict[str, Any]]:
    """Trigger every active alert the price has reached. Returns them."""
    now = now or datetime.now(UTC)
    fired: list[dict[str, Any]] = []
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "UPDATE public.price_alerts SET triggered_at = $2, triggered_price = $1 "
            "WHERE triggered_at IS NULL AND ((direction = 'above' AND level <= $1) "
            "OR (direction = 'below' AND level >= $1)) RETURNING *",
            price,
            now,
        )
        fired = [dict(r) for r in rows]
    else:
        for r in _MEMORY.values():
            if r["triggered_at"] is None and crossed(r["direction"], r["level"], price):
                r["triggered_at"], r["triggered_price"] = now, price
                fired.append(r)
    for r in fired:
        _notify(r, price)
    return [_row(r) for r in fired]


def _notify(r: dict[str, Any], price: float) -> None:
    text = (
        f"Gold alert: XAUUSD is {'above' if r['direction'] == 'above' else 'below'} "
        f"{float(r['level']):,.2f} (now {price:,.2f})."
        + (f" Note: {r['note']}" if r.get("note") else "")
    )
    try:
        from app.application.services import customer_telegram as ct

        st = ct.status(str(r["user_id"]))
        if st.get("linked") and st.get("alerts_enabled"):
            for user_id, chat_id in _linked_chat(str(r["user_id"])):
                if user_id == str(r["user_id"]):
                    ct.send_message(chat_id, text)
    except Exception as exc:
        logger.warning("price_alert_telegram_failed", error=type(exc).__name__)
    try:
        from app.application.services.web_push_service import push_to_user

        push_to_user(str(r["user_id"]), "Gold price alert", text, "/signals")
    except Exception as exc:
        logger.warning("price_alert_push_failed", error=type(exc).__name__)
    logger.info("price_alert_triggered", alert=r["id"])


def _linked_chat(user_id: str) -> list[tuple[str, int]]:
    from app.application.services import customer_telegram as ct

    if ct._db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT chat_id FROM public.customer_telegram_links WHERE user_id = $1",
            user_id,
        )
        return [(user_id, int(rows[0]["chat_id"]))] if rows else []
    link = ct._LINKS.get(user_id)
    return [(user_id, int(link["chat_id"]))] if link else []


async def alerts_loop() -> None:
    import asyncio

    await asyncio.sleep(120)
    while True:
        try:
            price = await _live_price()
            if price:
                await asyncio.to_thread(check, price)
        except Exception as exc:
            logger.warning("price_alerts_loop_failed", error=type(exc).__name__)
        await asyncio.sleep(30)


async def _live_price() -> float | None:
    from app.application.services.public_market_feed import PublicMarketFeedService
    from app.presentation.dependencies.mt5 import get_mt5_market_data

    feed = PublicMarketFeedService(market_data=get_mt5_market_data())
    bundle = await feed.tick(symbol="XAUUSD")
    tick = getattr(bundle, "tick", None)
    bid, ask = getattr(tick, "bid", None), getattr(tick, "ask", None)
    if bid is None or ask is None:
        return None
    return (float(bid) + float(ask)) / 2
