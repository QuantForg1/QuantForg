"""QuantForg Telegram mini app.

Telegram opens https://www.quantforg.com/tg inside the chat and passes signed
``initData``. We verify the signature with the bot token (Telegram's
WebApp algorithm), find the QuantForg customer who linked this Telegram
account, and return a short-lived, read-only session token that works only
for the mini app summary endpoint. It is never a full login.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from datetime import UTC, datetime
from typing import Any
from urllib.parse import parse_qsl

from core.logging import get_logger

logger = get_logger(__name__)

INIT_MAX_AGE_S = 24 * 3600
SESSION_TTL_S = 2 * 3600
MINIAPP_URL = "https://www.quantforg.com/tg"


class WebAppAuthError(ValueError):
    pass


def bot_token() -> str:
    try:
        from core.config.settings import get_settings

        secret = getattr(get_settings(), "telegram_bot_token", None)
        if secret is not None:
            value = (
                secret.get_secret_value()
                if hasattr(secret, "get_secret_value")
                else str(secret)
            )
            if value:
                return value
    except Exception as exc:
        logger.debug("miniapp_settings_token_unavailable", error=type(exc).__name__)
    return os.environ.get("TELEGRAM_BOT_TOKEN", "")


def verify_init_data(
    init_data: str, token: str, *, now: float | None = None
) -> dict[str, Any]:
    """Return the Telegram user dict when the signature and age are valid."""
    if not init_data or not token:
        raise WebAppAuthError("missing init data")
    pairs = dict(parse_qsl(init_data, keep_blank_values=True, strict_parsing=False))
    received = pairs.pop("hash", "")
    if not received:
        raise WebAppAuthError("missing hash")
    check = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    expected = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, received):
        raise WebAppAuthError("bad signature")
    try:
        auth_date = int(pairs.get("auth_date", "0"))
    except ValueError as exc:
        raise WebAppAuthError("bad auth_date") from exc
    if (now or time.time()) - auth_date > INIT_MAX_AGE_S:
        raise WebAppAuthError("init data expired")
    try:
        user = json.loads(pairs.get("user", "{}"))
    except ValueError as exc:
        raise WebAppAuthError("bad user") from exc
    if not isinstance(user, dict) or not isinstance(user.get("id"), int):
        raise WebAppAuthError("no user")
    return user


def _session_key(token: str) -> bytes:
    return hmac.new(b"QuantForgMiniAppSession", token.encode(), hashlib.sha256).digest()


def sign_session(
    user_id: str, telegram_id: int, token: str, *, now: float | None = None
) -> str:
    exp = int((now or time.time()) + SESSION_TTL_S)
    body = f"v1.{user_id}.{telegram_id}.{exp}"
    sig = hmac.new(_session_key(token), body.encode(), hashlib.sha256).hexdigest()[:40]
    return f"{body}.{sig}"


def verify_session(value: str, token: str, *, now: float | None = None) -> str:
    """Return the QuantForg user id of a valid mini app session."""
    parts = (value or "").split(".")
    if len(parts) != 5 or parts[0] != "v1":
        raise WebAppAuthError("bad session")
    body = ".".join(parts[:4])
    sig = hmac.new(_session_key(token), body.encode(), hashlib.sha256).hexdigest()[:40]
    if not hmac.compare_digest(sig, parts[4]):
        raise WebAppAuthError("bad session")
    if int(parts[3]) < (now or time.time()):
        raise WebAppAuthError("session expired")
    return parts[1]


def linked_user(telegram_id: int) -> str | None:
    """QuantForg user who linked this Telegram account (private chat id == user id)."""
    from app.application.services import customer_telegram as ct

    if ct._db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT user_id FROM public.customer_telegram_links WHERE chat_id = $1",
            int(telegram_id),
        )
        return str(rows[0]["user_id"]) if rows else None
    for uid, link in ct._LINKS.items():
        if int(link.get("chat_id", 0)) == int(telegram_id):
            return str(uid)
    return None


def summary(user_id: str) -> dict[str, Any]:
    """Read-only overview for the mini app. Each part is best effort."""
    out: dict[str, Any] = {}
    try:
        from app.application.services import qf_connect as qc

        trades = qc.list_trades(user_id, days=30)
        s = qc.stats(trades)
        accounts = qc.list_accounts(user_id)
        out["journal"] = {
            "trades_30d": s.get("trades", 0),
            "net_30d": s.get("net"),
            "win_rate_30d": s.get("win_rate"),
            "currency": next(
                (a["currency"] for a in accounts if a.get("currency")), "USD"
            ),
            "accounts": [
                {
                    "label": a["label"],
                    "equity": a["equity"],
                    "currency": a["currency"],
                    "online": a["online"],
                    "trade_mode": a["trade_mode"],
                }
                for a in accounts[:5]
            ],
        }
    except Exception as exc:
        logger.warning("miniapp_journal_failed", error=type(exc).__name__)
    try:
        from app.application.services import prop_companion as pc

        out["prop"] = [
            {
                "name": c["name"],
                "state": c["status"].get("state"),
                "daily_used_pct": c["status"].get("daily_used_pct"),
                "max_used_pct": c["status"].get("max_used_pct"),
                "target_pct_done": c["status"].get("target_pct_done"),
            }
            for c in pc.status_for_user(user_id)[:5]
        ]
    except Exception as exc:
        logger.warning("miniapp_prop_failed", error=type(exc).__name__)
    try:
        from app.application.services.news_alerts import upcoming_events

        cutoff = datetime.now(UTC).isoformat()
        out["news"] = [
            {
                "title": e["title"],
                "country": e["country"],
                "scheduled_at": e["scheduled_at"],
            }
            for e in upcoming_events(days=3, high_only=True)
            if e["scheduled_at"] >= cutoff
        ][:6]
    except Exception as exc:
        logger.warning("miniapp_news_failed", error=type(exc).__name__)
    try:
        from app.application.services.demo_trial import status as trial_status

        out["trial"] = trial_status(user_id)
    except Exception as exc:
        logger.warning("miniapp_trial_failed", error=type(exc).__name__)
    return out


def set_menu_button(*, post: Any = None) -> bool:
    """Point the bot's menu button at the mini app (idempotent)."""
    token = bot_token()
    if not token:
        return False
    body = {
        "menu_button": {
            "type": "web_app",
            "text": "QuantForg",
            "web_app": {"url": MINIAPP_URL},
        }
    }
    try:
        if post is None:
            import httpx

            with httpx.Client(timeout=8.0) as client:
                resp = client.post(
                    f"https://api.telegram.org/bot{token}/setChatMenuButton", json=body
                )
        else:
            resp = post(
                f"https://api.telegram.org/bot{token}/setChatMenuButton", json=body
            )
        ok = bool(resp.status_code == 200 and resp.json().get("ok"))
    except Exception as exc:
        logger.warning("miniapp_menu_button_failed", error=type(exc).__name__)
        return False
    logger.info("miniapp_menu_button", ok=ok)
    return ok
