"""Demo trading accounts a customer opens from QuantForg.

Every login comes from a broker's MT5 server. When that server does not answer
with one, the request is marked failed; nothing is ever made up. Real accounts
are opened by the customer at a broker, so they are not handled here.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any, Protocol
from uuid import UUID

from app.domain.trading_accounts.demo_opener import OpenedAccount
from core.logging import get_logger

logger = get_logger(__name__)

Fetch = Callable[..., list[dict[str, Any]]]

BALANCES = (500, 1000, 5000, 10000, 50000)
LEVERAGES = (50, 100, 200, 500)
# The broker limits demo accounts too, and each request costs a little.
MAX_OPEN = 3
WINDOW_DAYS = 30
MAX_TRIES_PER_DAY = 6

_MESSAGES: dict[str, tuple[int, str]] = {
    "NOT_READY": (503, "Instant demo accounts are not open yet."),
    "CHOICE": (422, "Choose a balance and leverage from the list."),
    "NAME": (422, "Enter your full name."),
    "PHONE": (422, "Enter your phone number with the country code, like +250…"),
    "TOO_MANY": (
        429,
        f"You can open {MAX_OPEN} demo accounts every {WINDOW_DAYS} days. "
        "You can keep using the ones you have.",
    ),
    "TRIES": (429, "That is enough tries for today. Please try again tomorrow."),
    "OPENING": (409, "Your account is already being opened. Wait a minute."),
    "BROKER": (
        502,
        "The broker did not open the account. Check your details and try again.",
    ),
    "NOT_FOUND": (404, "This account was not found."),
}


class AccountError(Exception):
    def __init__(self, code: str) -> None:
        self.code = code
        self.status, self.message = _MESSAGES.get(
            code, (503, "Accounts are not available right now. Try again shortly.")
        )
        super().__init__(code)


class Opener(Protocol):
    server: str
    company: str

    def open(
        self, *, name: str, email: str, phone: str, balance: int, leverage: int
    ) -> OpenedAccount: ...


def _db(fetch: Fetch | None) -> Fetch:
    if fetch is not None:
        return fetch
    from app.infrastructure.persistence.direct_postgres import fetch as direct

    return direct


def _call(fetch: Fetch | None, sql: str, *args: Any) -> list[dict[str, Any]]:
    try:
        return _db(fetch)(sql, *args)
    except Exception as exc:
        logger.warning("trading_accounts_store_failed", error_type=type(exc).__name__)
        raise AccountError("UNAVAILABLE") from exc


def _key() -> str:
    from core.config.settings import get_settings

    return f"{get_settings().secret_key.get_secret_value()}|qf-demo-account-v1"


def _seal(text: str) -> str:
    from core.security.credential_encryption import encrypt_aes256_gcm

    return encrypt_aes256_gcm(text, secret_key=_key()) if text else ""


def _unseal(token: str) -> str:
    from core.security.credential_encryption import decrypt_aes256_gcm

    return decrypt_aes256_gcm(token, secret_key=_key()) if token else ""


def _view(row: dict[str, Any]) -> dict[str, Any]:
    created = row.get("created_at")
    return {
        "id": str(row["id"]),
        "environment": "demo",
        "platform": "MetaTrader 5",
        "company": row["company"],
        "server": row["server"],
        "login": row["login"],
        "start_balance": f"{row['balance']:.2f}",
        "leverage": int(row["leverage"]),
        "created_at": created.isoformat() if created else None,
    }


def overview(
    user_id: UUID, *, opener: Opener | None, fetch: Fetch | None = None
) -> dict[str, Any]:
    rows = _call(
        fetch,
        "SELECT * FROM public.demo_trading_accounts WHERE user_id = $1::uuid "
        "AND status = 'open' ORDER BY created_at DESC LIMIT 50",
        str(user_id),
    )
    return {
        "demo": {
            "ready": opener is not None,
            "company": opener.company if opener else "",
            "balances": list(BALANCES),
            "leverages": list(LEVERAGES),
        },
        "accounts": [_view(r) for r in rows],
    }


def open_demo(
    user_id: UUID,
    *,
    email: str,
    name: str,
    phone: str,
    balance: int,
    leverage: int,
    opener: Opener | None,
    fetch: Fetch | None = None,
) -> dict[str, Any]:
    if opener is None:
        raise AccountError("NOT_READY")
    if balance not in BALANCES or leverage not in LEVERAGES:
        raise AccountError("CHOICE")
    name = " ".join(name.split())
    if not 3 <= len(name) <= 80:
        raise AccountError("NAME")
    phone = re.sub(r"[\s().-]", "", phone)
    if not re.fullmatch(r"\+[1-9]\d{7,14}", phone):
        raise AccountError("PHONE")
    # A request cut short by a restart must not block the person for ever.
    _call(
        fetch,
        "UPDATE public.demo_trading_accounts SET status = 'failed' "
        "WHERE user_id = $1::uuid AND status = 'opening' "
        "AND created_at < now() - interval '3 minutes' RETURNING id",
        str(user_id),
    )
    used = _call(
        fetch,
        "SELECT count(*) FILTER (WHERE status = 'open') AS opened, "
        "count(*) FILTER (WHERE created_at > now() - interval '1 day') AS tries "
        "FROM public.demo_trading_accounts WHERE user_id = $1::uuid "
        "AND created_at > now() - make_interval(days => $2::int)",
        str(user_id),
        WINDOW_DAYS,
    )[0]
    if int(used["opened"]) >= MAX_OPEN:
        raise AccountError("TOO_MANY")
    if int(used["tries"]) >= MAX_TRIES_PER_DAY:
        raise AccountError("TRIES")
    started = _call(
        fetch,
        "INSERT INTO public.demo_trading_accounts "
        "(user_id, company, server, balance, leverage) "
        "VALUES ($1::uuid, $2, $3, $4::int, $5::int) "
        "ON CONFLICT DO NOTHING RETURNING id",
        str(user_id),
        opener.company,
        opener.server,
        balance,
        leverage,
    )
    if not started:
        raise AccountError("OPENING")
    request_id = str(started[0]["id"])
    try:
        account = opener.open(
            name=name, email=email, phone=phone, balance=balance, leverage=leverage
        )
    except RuntimeError as exc:
        logger.warning("demo_account_not_opened", error=str(exc)[:80])
        _call(
            fetch,
            "UPDATE public.demo_trading_accounts SET status = 'failed' "
            "WHERE id = $1::uuid RETURNING id",
            request_id,
        )
        raise AccountError("BROKER") from exc
    saved = _call(
        fetch,
        "UPDATE public.demo_trading_accounts SET status = 'open', login = $2, "
        "server = $3, password_sealed = $4, investor_sealed = $5 "
        "WHERE id = $1::uuid RETURNING *",
        request_id,
        account.login,
        account.server,
        _seal(account.password),
        _seal(account.investor_password),
    )
    if not saved:
        raise AccountError("UNAVAILABLE")
    return _view(saved[0])


def credentials(
    user_id: UUID, account_id: UUID, *, fetch: Fetch | None = None
) -> dict[str, Any]:
    """Only for the owner of the account."""
    rows = _call(
        fetch,
        "SELECT * FROM public.demo_trading_accounts WHERE id = $1::uuid "
        "AND user_id = $2::uuid AND status = 'open'",
        str(account_id),
        str(user_id),
    )
    if not rows:
        raise AccountError("NOT_FOUND")
    return {
        **_view(rows[0]),
        "password": _unseal(rows[0]["password_sealed"]),
        "investor_password": _unseal(rows[0]["investor_sealed"]),
    }
