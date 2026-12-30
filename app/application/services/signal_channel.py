"""Telegram channel for the public gold signal.

Posts each new signal of the Signal board (the same closed-bar trend rules the
robot trades), then replies in the same thread when the trade should move to
breakeven (+1R) and when it reaches its target or its stop. One open signal
is shown at a time so the channel stays readable. QuantForg only: this never
publishes anywhere else.

Owner switch: ``QF_SIGNAL_CHANNEL`` (default on). Uses the Telegram bot token
and chat id; independent of the robot's operator notices (TELEGRAM_ENABLED).
"""

from __future__ import annotations

import asyncio
import os
from datetime import UTC, datetime, timedelta
from typing import Any

import structlog

logger = structlog.get_logger(__name__)

FRESH_MINUTES = 45
SITE = "quantforg.com/signals"


def _fmt(v: float) -> str:
    return f"{v:,.2f}"


def format_new(sig: dict[str, Any]) -> str:
    buy = sig["side"] == "BUY"
    head = "🟢 GOLD BUY SIGNAL" if buy else "🔴 GOLD SELL SIGNAL"
    rr = sig["target_pips"] / sig["risk_pips"] if sig["risk_pips"] else 2.0
    why = [
        f"{sig['timeframe']} {'up' if buy else 'down'}-trend (EMA 50/200)",
        f"closed {'above' if buy else 'below'} the 20-bar "
        f"{'high' if buy else 'low'} {_fmt(sig.get('breakout_level') or 0)}",
        "stop = 2 x ATR",
    ]
    if sig.get("confirmed_by_h1"):
        why.insert(1, "confirmed by the H1 trend")
    return "\n".join(
        [
            head,
            f"XAUUSD · {sig['timeframe']} trend breakout",
            "",
            f"📍 Entry: {_fmt(sig['entry'])}",
            f"🛑 Stop loss: {_fmt(sig['stop_loss'])} ({sig['risk_pips']:.0f} pips)",
            f"🎯 Take profit: {_fmt(sig['take_profit'])} "
            f"({sig['target_pips']:.0f} pips · 1:{rr:.1f})",
            "",
            "Why: " + " · ".join(why),
            "",
            "Risk a small, fixed % per trade. Education, not financial advice.",
            f"Live status: {SITE}",
        ]
    )


def format_breakeven(sig: dict[str, Any]) -> str:
    return "\n".join(
        [
            "🛡 MOVE STOP TO BREAKEVEN",
            f"XAUUSD {sig['side']} is +1R ({sig['risk_pips']:.0f} pips) in profit.",
            f"Stop loss → entry {_fmt(sig['entry'])}. The trade can no longer lose.",
        ]
    )


def format_result(sig: dict[str, Any]) -> str:
    pips = sig.get("result_pips") or 0.0
    r = sig.get("result_r") or 0.0
    if sig["status"] == "WIN":
        head = "✅ TAKE PROFIT HIT"
    elif pips >= 0:
        head = "⚪ CLOSED AT BREAKEVEN"
    else:
        head = "❌ STOP LOSS HIT"
    return "\n".join(
        [
            head,
            f"XAUUSD {sig['side']} · {sig['timeframe']}",
            f"Result: {pips:+.0f} pips ({r:+.2f}R)",
            f"Exit: {_fmt(sig.get('exit_price') or 0)}",
        ]
    )


def _enabled() -> bool:
    raw = (os.environ.get("QF_SIGNAL_CHANNEL") or "on").strip().lower()
    return raw not in {"off", "false", "0"}


def _telegram() -> tuple[str, str] | None:
    from core.config.settings import get_settings

    s = get_settings()
    tok = getattr(s, "telegram_bot_token", None)
    token = tok.get_secret_value().strip() if tok is not None else ""
    chat = str(getattr(s, "telegram_chat_id", "") or "").strip()
    return (token, chat) if token and chat else None


async def _send(text: str, reply_to: int | None = None) -> int | None:
    creds = _telegram()
    if creds is None:
        return None
    import httpx

    token, chat = creds
    payload: dict[str, Any] = {
        "chat_id": chat,
        "text": text,
        "disable_web_page_preview": True,
    }
    if reply_to:
        payload["reply_to_message_id"] = int(reply_to)
        payload["allow_sending_without_reply"] = True
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                f"https://api.telegram.org/bot{token}/sendMessage", json=payload
            )
        if resp.status_code // 100 != 2:
            logger.warning("signal_channel_send_failed", status=resp.status_code)
            return None
        mid = (resp.json().get("result") or {}).get("message_id")
        return int(mid) if mid else None
    except Exception as exc:
        logger.warning("signal_channel_send_error", error=type(exc).__name__)
        return None


def _db() -> tuple[Any, Any]:
    from app.infrastructure.persistence.direct_postgres import execute, fetch

    return fetch, execute


def plan_actions(
    board: dict[str, Any], posts: dict[str, dict[str, Any]], now: datetime
) -> list[tuple[str, dict[str, Any]]]:
    """What to send now: ('new'|'breakeven'|'result', signal)."""
    history = {s["id"]: s for s in board.get("history") or []}
    out: list[tuple[str, dict[str, Any]]] = []
    open_posts = [p for p in posts.values() if p["status"] == "RUNNING"]
    for post in open_posts:
        sig = history.get(post["signal_id"])
        if sig is None:
            continue
        if sig["status"] in {"WIN", "LOSS"}:
            out.append(("result", sig))
        elif not post["breakeven_sent"] and (
            sig.get("max_favourable_pips", 0) >= sig.get("risk_pips", 1e9)
        ):
            out.append(("breakeven", sig))
    if not open_posts:
        fresh = [
            s
            for s in board.get("history") or []
            if s["status"] == "RUNNING"
            and s["id"] not in posts
            and now - datetime.fromisoformat(s["published_at"])
            <= timedelta(minutes=FRESH_MINUTES)
        ]
        if fresh:
            out.append(("new", fresh[0]))  # newest first
    return out


async def run_once(now: datetime | None = None) -> list[str]:
    from app.application.services.signal_board import cached_signal_board

    now = now or datetime.now(UTC)
    fetch, execute = _db()
    board = await asyncio.to_thread(cached_signal_board)
    rows = await asyncio.to_thread(
        fetch,
        "SELECT signal_id, message_id, status, breakeven_sent "
        "FROM public.signal_channel_posts "
        "WHERE posted_at > now() - interval '14 days'",
    )
    posts = {str(r["signal_id"]): dict(r) for r in rows}
    done: list[str] = []
    for kind, sig in plan_actions(board, posts, now):
        if kind == "new":
            mid = await _send(format_new(sig))
            if mid is None:
                continue
            await asyncio.to_thread(
                execute,
                "INSERT INTO public.signal_channel_posts "
                "(signal_id, message_id, side, timeframe) VALUES ($1, $2, $3, $4) "
                "ON CONFLICT (signal_id) DO NOTHING",
                sig["id"],
                mid,
                sig["side"],
                sig["timeframe"],
            )
        elif kind == "breakeven":
            await _send(format_breakeven(sig), posts[sig["id"]]["message_id"])
            await asyncio.to_thread(
                execute,
                "UPDATE public.signal_channel_posts SET breakeven_sent = true "
                "WHERE signal_id = $1",
                sig["id"],
            )
        else:
            await _send(format_result(sig), posts[sig["id"]]["message_id"])
            await asyncio.to_thread(
                execute,
                "UPDATE public.signal_channel_posts SET status = $2, "
                "closed_at = now() WHERE signal_id = $1",
                sig["id"],
                sig["status"],
            )
        done.append(f"{kind}:{sig['id']}")
    # A posted signal that left the board window is closed quietly.
    await asyncio.to_thread(
        execute,
        "UPDATE public.signal_channel_posts SET status = 'EXPIRED', closed_at = now() "
        "WHERE status = 'RUNNING' AND posted_at < now() - interval '13 days'",
    )
    return done


async def channel_loop() -> None:
    await asyncio.sleep(90)
    while True:
        if _enabled() and _telegram() is not None:
            try:
                sent = await run_once()
                if sent:
                    logger.info("signal_channel_sent", items=sent)
            except Exception as exc:
                logger.warning("signal_channel_loop_failed", error=type(exc).__name__)
        await asyncio.sleep(60)
