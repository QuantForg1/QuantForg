"""Broker wallet: balance, deposits and withdrawals, in practice money only.

No payment provider is connected and the database refuses any mode other than
"practice", so this can never take or send real client money. Opening it for
real needs a licensed entity, a payment provider and a new migration.

Money moves only inside the database functions, one client at a time, each
with a balanced double-entry record (see the 20270101150000 migration).
"""

from __future__ import annotations

from collections.abc import Callable
from decimal import Decimal, InvalidOperation
from typing import Any
from uuid import UUID

from core.logging import get_logger

logger = get_logger(__name__)

Fetch = Callable[..., list[dict[str, Any]]]

METHODS: dict[str, str] = {
    "mtn_momo": "MTN MoMo",
    "airtel_money": "Airtel Money",
    "bank": "Bank transfer",
    "card": "Card",
    "usdt": "USDT (TRC20)",
}
MIN_AMOUNT = Decimal("10")
MAX_AMOUNT = Decimal("10000")
MAX_PENDING_WITHDRAWALS = 3

_MESSAGES: dict[str, tuple[int, str]] = {
    "AMOUNT": (422, f"Enter an amount from ${MIN_AMOUNT} to ${MAX_AMOUNT:,}."),
    "METHOD": (422, "Choose a payment method."),
    "NOT_ENOUGH_BALANCE": (409, "Your available balance is lower than this amount."),
    "USE_DEPOSIT_METHOD": (
        409,
        "Withdraw to a method you have already deposited with.",
    ),
    "TOO_MANY_PENDING": (
        409,
        f"You have {MAX_PENDING_WITHDRAWALS} withdrawals in review. "
        "Wait for one to finish, or cancel one.",
    ),
    "KEY_REUSED": (409, "This request was already sent with other details."),
    "NOT_FOUND": (404, "This request was not found."),
    "ALREADY_DECIDED": (409, "This request was already finished."),
}


class WalletError(Exception):
    def __init__(self, code: str) -> None:
        self.code = code
        self.status, self.message = _MESSAGES.get(
            code, (503, "The wallet is not available right now. Try again shortly.")
        )
        super().__init__(code)


def _db(fetch: Fetch | None) -> Fetch:
    if fetch is not None:
        return fetch
    from app.infrastructure.persistence.direct_postgres import fetch as direct

    return direct


def _call(fetch: Fetch | None, sql: str, *args: Any) -> list[dict[str, Any]]:
    try:
        return _db(fetch)(sql, *args)
    except Exception as exc:
        text = str(getattr(exc, "message", "") or exc)
        code = text.split("WALLET:", 1)[1].split()[0] if "WALLET:" in text else ""
        if not code:
            logger.warning("broker_wallet_failed", error_type=type(exc).__name__)
        raise WalletError(code or "UNAVAILABLE") from exc


def parse_amount(value: Any) -> Decimal:
    try:
        amount = Decimal(str(value))
    except InvalidOperation as exc:
        raise WalletError("AMOUNT") from exc
    if not amount.is_finite() or not MIN_AMOUNT <= amount <= MAX_AMOUNT:
        raise WalletError("AMOUNT")
    if amount != amount.quantize(Decimal("0.01")):
        raise WalletError("AMOUNT")
    return amount


def _money(value: Any) -> str:
    return f"{Decimal(str(value or 0)):.2f}"


def _request(row: dict[str, Any]) -> dict[str, Any]:
    decided = row.get("decided_at")
    out = {
        "id": str(row["id"]),
        "reference": row["reference"],
        "kind": row["kind"],
        "method": row["method"],
        "method_label": METHODS.get(str(row["method"]), str(row["method"])),
        "amount": _money(row["amount"]),
        "status": row["status"],
        "note": row.get("note") or "",
        "created_at": row["created_at"].isoformat(),
        "decided_at": decided.isoformat() if decided else None,
    }
    if "email" in row:
        out["email"] = row["email"] or ""
    return out


def overview(user_id: UUID, *, fetch: Fetch | None = None) -> dict[str, Any]:
    wallet = _call(
        fetch,
        "SELECT available, held, currency FROM public.broker_wallets "
        "WHERE user_id = $1::uuid AND mode = 'practice'",
        str(user_id),
    )
    requests = _call(
        fetch,
        "SELECT * FROM public.broker_wallet_requests WHERE user_id = $1::uuid "
        "ORDER BY created_at DESC LIMIT 50",
        str(user_id),
    )
    used = _call(
        fetch,
        "SELECT DISTINCT method FROM public.broker_wallet_requests "
        "WHERE user_id = $1::uuid AND kind = 'deposit' AND status = 'completed'",
        str(user_id),
    )
    row = wallet[0] if wallet else {}
    available = Decimal(str(row.get("available") or 0))
    held = Decimal(str(row.get("held") or 0))
    withdraw_to = {str(u["method"]) for u in used}
    return {
        "mode": "practice",
        "real_money": False,
        "currency": str(row.get("currency") or "USD"),
        "balance": _money(available + held),
        "available": _money(available),
        "held": _money(held),
        "methods": [
            {"id": key, "label": label, "can_withdraw": key in withdraw_to}
            for key, label in METHODS.items()
        ],
        "limits": {"min": _money(MIN_AMOUNT), "max": _money(MAX_AMOUNT)},
        "requests": [_request(r) for r in requests],
    }


def create_request(
    user_id: UUID,
    *,
    kind: str,
    method: str,
    amount: Any,
    idempotency_key: str,
    fetch: Fetch | None = None,
) -> dict[str, Any]:
    if method not in METHODS:
        raise WalletError("METHOD")
    rows = _call(
        fetch,
        "SELECT * FROM public.broker_wallet_request("
        "$1::uuid, $2, $3, $4::numeric, $5, $6::int)",
        str(user_id),
        kind,
        method,
        parse_amount(amount),
        idempotency_key,
        MAX_PENDING_WITHDRAWALS,
    )
    if not rows:
        raise WalletError("UNAVAILABLE")
    return _request(rows[0])


def decide(
    request_id: UUID,
    *,
    status: str,
    actor_id: UUID,
    note: str = "",
    own_only: bool = False,
    fetch: Fetch | None = None,
) -> dict[str, Any]:
    rows = _call(
        fetch,
        "SELECT * FROM public.broker_wallet_decide("
        "$1::uuid, $2, $3::uuid, $4, $5::uuid)",
        str(request_id),
        status,
        str(actor_id),
        note,
        str(actor_id) if own_only else None,
    )
    if not rows:
        raise WalletError("UNAVAILABLE")
    logger.info("broker_wallet_decided", request_id=str(request_id), status=status)
    return _request(rows[0])


def desk(*, fetch: Fetch | None = None) -> dict[str, Any]:
    """What the finance desk sees: waiting requests, history and the books."""
    sql = (
        "SELECT r.*, u.email FROM public.broker_wallet_requests r "
        "LEFT JOIN public.users u ON u.id = r.user_id "
    )
    pending = _call(
        fetch, sql + "WHERE r.status = 'pending' ORDER BY r.created_at LIMIT 200"
    )
    recent = _call(
        fetch, sql + "WHERE r.status <> 'pending' ORDER BY r.created_at DESC LIMIT 50"
    )
    books = _call(
        fetch,
        "SELECT (SELECT coalesce(sum(available + held), 0) "
        "FROM public.broker_wallets) AS clients, "
        "(SELECT coalesce(sum(held), 0) FROM public.broker_wallets) AS held, "
        "(SELECT count(*) FROM public.broker_wallets) AS wallets, "
        "(SELECT coalesce(sum(amount), 0) FROM public.broker_wallet_entries) AS net, "
        "(SELECT coalesce(sum(amount), 0) FROM public.broker_wallet_entries "
        "WHERE account IN ('client_available', 'client_held')) AS ledger",
    )
    book = books[0] if books else {}
    clients = Decimal(str(book.get("clients") or 0))
    return {
        "mode": "practice",
        "real_money": False,
        "pending": [_request(r) for r in pending],
        "recent": [_request(r) for r in recent],
        "totals": {
            "clients": _money(clients),
            "held": _money(book.get("held")),
            "wallets": int(book.get("wallets") or 0),
            # Every move is balanced, and the balances match the record.
            "balanced": Decimal(str(book.get("net") or 0)) == 0
            and Decimal(str(book.get("ledger") or 0)) == clients,
        },
    }
