"""QuantForg AI inside the customer's private Telegram chat.

Linked customers can type or send a voice note; QuantForg AI answers in the
language they used (Kinyarwanda, Swahili, French, English...). Commands:
/score, /report, /week, /help. Advice only: nothing here can place orders.
"""

from __future__ import annotations

import asyncio
import os
from typing import Any

import httpx

from core.logging import get_logger

logger = get_logger(__name__)

MAX_VOICE_S = 120
MAX_VOICE_BYTES = 8 * 1024 * 1024
_TASKS: set[asyncio.Task[Any]] = set()

HELP = (
    "QuantForg AI is here. Ask anything about gold or your trading, by text or "
    "voice note, in Kinyarwanda, Swahili, French or English.\n\n"
    "/score  today's discipline score and streak\n"
    "/report  today's report\n"
    "/week  this week's report\n"
    "/help  this message\n\n"
    "Education only: QuantForg AI never places trades."
)

NOT_LINKED = (
    "Link this Telegram to your QuantForg account first: open QuantForg > "
    "Notifications and press 'Connect Telegram'."
)


def _token() -> str:
    from app.application.services.customer_telegram import _token as tok

    return tok()


def _send(chat_id: int, text: str) -> None:
    from app.application.services import customer_telegram as ct

    for i in range(0, max(1, len(text)), 3900):
        ct.send_message(chat_id, text[i : i + 3900])


def _typing(chat_id: int) -> None:
    token = _token()
    if not token:
        return
    try:
        httpx.post(
            f"https://api.telegram.org/bot{token}/sendChatAction",
            json={"chat_id": chat_id, "action": "typing"},
            timeout=5.0,
        )
    except Exception:
        logger.debug("telegram_typing_failed")


def _spawn(coro: Any) -> None:
    try:
        task = asyncio.get_running_loop().create_task(coro)
    except RuntimeError:
        asyncio.run(coro)
        return
    _TASKS.add(task)
    task.add_done_callback(_TASKS.discard)


def handle_private_message(message: dict[str, Any]) -> bool:
    """True when the message was a customer's private chat (handled here)."""
    chat = message.get("chat")
    if not isinstance(chat, dict) or chat.get("type") != "private":
        return False
    sender = message.get("from")
    if isinstance(sender, dict) and sender.get("is_bot"):
        return True
    chat_id = int(chat.get("id") or 0)
    if not chat_id:
        return True
    text = str(message.get("text") or "").strip()
    voice = message.get("voice") or message.get("audio")
    if not text and not isinstance(voice, dict):
        return True
    from app.application.services.telegram_webapp import linked_user

    user_id = linked_user(chat_id)
    if user_id is None:
        _send(chat_id, NOT_LINKED)
        return True
    cmd = text.split()[0].split("@")[0].lower() if text.startswith("/") else ""
    if cmd in ("/help", "/start"):
        _send(chat_id, HELP)
    elif cmd == "/score":
        _spawn(_score(chat_id, user_id))
    elif cmd in ("/report", "/week"):
        _spawn(_report(chat_id, user_id, "daily" if cmd == "/report" else "weekly"))
    elif cmd:
        _send(chat_id, HELP)
    else:
        _spawn(_answer(chat_id, user_id, text, voice if not text else None))
    return True


async def _score(chat_id: int, user_id: str) -> None:
    from app.application.services import trader_habits as th

    try:
        o = await asyncio.to_thread(th.overview, user_id)
    except Exception:
        _send(chat_id, "Your score could not be loaded. Please try again.")
        return
    if not o["linked"]:
        _send(chat_id, "Link your MT5 account in QuantForg > My journal first.")
        return
    t = o["today"]
    lines = [
        (
            f"Today: {t['score']}/100 from {t['trades']} trades"
            if t
            else "No trades closed today."
        ),
        f"Streak: {o['streak']} day(s) · best {o['best_streak']}",
    ]
    if t and t["broken"]:
        lines.append("To fix: " + "; ".join(b["text"] for b in t["broken"]))
    _send(chat_id, "\n".join(lines))


async def _report(chat_id: int, user_id: str, kind: str) -> None:
    from app.application.services import trader_reports as tr

    report = await tr.generate(user_id, kind, send=False)
    if report is None:
        _send(
            chat_id,
            (
                "No closed trades yet for this period."
                if kind == "daily"
                else "No closed trades in the last 7 days."
            ),
        )
        return
    text = tr.facts_text(report)
    if report.get("coach"):
        text += "\n\n" + str(report["coach"])
    _send(chat_id, text)


async def transcribe(file_id: str, *, client: httpx.AsyncClient | None = None) -> str:
    """Download a Telegram voice note and turn it into text with the AI."""
    from core.config.settings import get_settings

    token = _token()
    s = get_settings()
    secret = getattr(s, "openai_api_key", None)
    getter = getattr(secret, "get_secret_value", None)
    key = str(getter() if callable(getter) else (secret or "")).strip()
    if not token or not key:
        raise RuntimeError("voice_unavailable")
    base = (getattr(s, "openai_base_url", "") or "https://api.openai.com/v1").rstrip(
        "/"
    )
    model = os.environ.get("OPENAI_TRANSCRIBE_MODEL", "gpt-4o-mini-transcribe")
    own = client is None
    http = client or httpx.AsyncClient(timeout=60.0)
    try:
        meta = await http.get(
            f"https://api.telegram.org/bot{token}/getFile",
            params={"file_id": file_id},
        )
        path = meta.json()["result"]["file_path"]
        audio = await http.get(f"https://api.telegram.org/file/bot{token}/{path}")
        if len(audio.content) > MAX_VOICE_BYTES:
            raise RuntimeError("voice_too_long")
        r = await http.post(
            f"{base}/audio/transcriptions",
            headers={"Authorization": f"Bearer {key}"},
            data={"model": model},
            files={"file": ("voice.ogg", audio.content, "audio/ogg")},
        )
        r.raise_for_status()
        return str(r.json().get("text") or "").strip()
    finally:
        if own:
            await http.aclose()


async def _snapshot() -> dict[str, Any]:
    from app.application.services import market_assistant as ma
    from app.application.services.public_market_feed import PublicMarketFeedService
    from app.presentation.dependencies.intelligence import (
        get_news_intelligence,
        get_provider_registry,
    )
    from app.presentation.dependencies.mt5 import get_mt5_adapter, get_mt5_market_data
    from core.config.settings import get_settings

    feed = PublicMarketFeedService(market_data=get_mt5_market_data())
    news: Any = None
    try:
        news = get_news_intelligence(
            get_provider_registry(get_settings(), get_mt5_adapter())
        )
    except Exception:
        logger.debug("telegram_coach_news_unavailable")
    return await ma.cached_market_snapshot(feed=feed, news=news)


async def _answer(
    chat_id: int, user_id: str, text: str, voice: dict[str, Any] | None
) -> None:
    from app.application.services import market_assistant as ma
    from app.application.services.admin_management import feature_allowed
    from core.config.settings import get_settings

    try:
        if not await asyncio.to_thread(feature_allowed, user_id, "ai_assistant"):
            _send(chat_id, "AI Assistant access was removed for your account.")
            return
        ma.check_rate_limit(user_id)
    except ma.AssistantError as exc:
        _send(chat_id, exc.message)
        return
    except Exception:
        logger.warning("telegram_coach_access_check_failed")
    await asyncio.to_thread(_typing, chat_id)
    if voice is not None:
        if int(voice.get("duration") or 0) > MAX_VOICE_S:
            _send(chat_id, "Please keep voice notes under 2 minutes.")
            return
        try:
            text = await transcribe(str(voice.get("file_id")))
        except Exception as exc:
            logger.warning("telegram_voice_failed", error=type(exc).__name__)
            _send(
                chat_id, "I could not hear that voice note. Please try again or type."
            )
            return
        if not text:
            _send(
                chat_id, "I could not hear that voice note. Please try again or type."
            )
            return
    try:
        snapshot = await _snapshot()
        client = ma.assistant_client(get_settings())
        out = await ma.chat(
            client=client, history=[], message=text[:2000], images=[], snapshot=snapshot
        )
    except ma.AssistantError as exc:
        _send(chat_id, exc.message)
        return
    except Exception:
        logger.exception("telegram_coach_answer_failed")
        _send(chat_id, "QuantForg AI could not answer right now. Please try again.")
        return
    prefix = f'You said: "{text[:200]}"\n\n' if voice is not None else ""
    _send(chat_id, prefix + str(out["answer"]))
