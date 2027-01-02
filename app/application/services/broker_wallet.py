"""Broker wallet: deposits, withdrawals and balance.

Crypto goes through the same payment provider as billing; Binance Pay through
its own merchant account. A deposit is credited
only from what the provider's own API answers, never from the browser or from
the notification alone. Withdrawals are paid by staff and need a transaction id.

Who may deposit: staff, and clients once two locks are open: the server setting
WALLET_DEPOSITS_OPEN, and ``broker_wallet_access.public_open``, which the database
refuses without the licence details.

Money moves only inside the database functions, one client at a time, each with
a balanced double-entry record (see the 20270101190000 migration).
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any, NamedTuple, Protocol
from uuid import UUID

from app.application.services.wallet_address import valid_address
from app.domain.billing.binance_pay import trade_no
from core.logging import get_logger

logger = get_logger(__name__)

Fetch = Callable[..., list[dict[str, Any]]]


class Coin(NamedTuple):
    label: str
    symbol: str
    network_name: str
    network: str


# Keys are the provider's currency codes.
COINS: dict[str, Coin] = {
    "btc": Coin("Bitcoin", "BTC", "Bitcoin", "bitcoin"),
    "usdttrc20": Coin("Tether", "USDT", "TRON (TRC20)", "tron"),
    "usdtbsc": Coin("Tether", "USDT", "BNB Smart Chain (BEP20)", "evm"),
    "usdterc20": Coin("Tether", "USDT", "Ethereum (ERC20)", "evm"),
    "eth": Coin("Ethereum", "ETH", "Ethereum", "evm"),
    "sol": Coin("Solana", "SOL", "Solana", "solana"),
}


# One USDT counts as one dollar.
BINANCE = "binance_pay"
# Shown on the payment page. A method is ready only when a provider that takes
# it is connected; the page never lets a client start one that is not.
METHODS = ("crypto", BINANCE)
MIN_AMOUNT = Decimal("20")
MAX_AMOUNT = Decimal("10000")
MAX_OPEN = 3
RECHECK_SECONDS = 15
# The provider closes an unpaid payment after seven days.
WATCH_DAYS = 8

_MESSAGES: dict[str, tuple[int, str]] = {
    "AMOUNT": (422, f"Enter an amount from ${MIN_AMOUNT} to ${MAX_AMOUNT:,}."),
    "METHOD": (422, "Choose a payment method."),
    "NOT_READY": (409, "This payment method is not available yet."),
    "ADDRESS": (422, "This address or Binance ID is not valid for the chosen method."),
    "TXID": (422, "Enter the transaction ID of the payment."),
    "TXID_USED": (409, "This transaction ID already paid for another deposit."),
    "NEVER_OPENED": (409, "This payment was never opened, so nobody could pay it."),
    "OWN_DEPOSIT": (403, "Another admin must approve your own deposit."),
    "NOTE": (422, "Write the reason the client will see."),
    "VERIFY_FIRST": (403, "Verify your account before you use your wallet."),
    "NOT_OPEN": (403, "Deposits are not open yet."),
    "NOT_ENOUGH_BALANCE": (409, "Your available balance is lower than this amount."),
    "USE_DEPOSIT_METHOD": (
        409,
        "Withdraw to a method you have already deposited with.",
    ),
    "TOO_MANY_PENDING": (
        409,
        f"You already have {MAX_OPEN} withdrawals in progress. "
        "Wait for one to finish, or cancel one.",
    ),
    "TOO_MANY_DEPOSITS": (
        409,
        f"You already opened {MAX_OPEN} deposits in the last hour. "
        "Pay one of them from your history, or try again later.",
    ),
    "KEY_REUSED": (409, "This request was already sent with other details."),
    "NOT_FOUND": (404, "This request was not found."),
    "ALREADY_DECIDED": (409, "This request has already moved on. Refresh the page."),
    "PROVIDER": (
        502,
        "We could not open this payment. Try a higher amount or another method.",
    ),
}


class WalletError(Exception):
    def __init__(self, code: str) -> None:
        self.code = code
        self.status, self.message = _MESSAGES.get(
            code, (503, "The wallet is not available right now. Try again shortly.")
        )
        super().__init__(code)


class Provider(Protocol):
    def create_payment(self, body: dict[str, Any]) -> dict[str, Any]: ...

    def get_payment(self, payment_id: str) -> dict[str, Any]: ...


class OrderProvider(Protocol):
    def open_order(
        self, *, reference: str, usdt: Decimal, return_url: str, webhook_url: str
    ) -> str: ...

    def find_order(self, reference: str) -> dict[str, Any]: ...


@dataclass(frozen=True)
class Providers:
    crypto: Provider | None = None
    binance: OrderProvider | None = None

    def ready(self, method: str) -> bool:
        return (self.binance if method == BINANCE else self.crypto) is not None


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


def _one(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        raise WalletError("UNAVAILABLE")
    return rows[0]


def _decimal(value: Any) -> Decimal:
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        return Decimal(0)
    return number if number.is_finite() else Decimal(0)


def parse_amount(value: Any, *, minimum: Decimal = MIN_AMOUNT) -> Decimal:
    amount = _decimal(value)
    if not minimum <= amount <= MAX_AMOUNT or amount != amount.quantize(
        Decimal("0.01")
    ):
        raise WalletError("AMOUNT")
    return amount


def _money(value: Any) -> str:
    return f"{Decimal(str(value or 0)):.2f}"


def _iso(value: Any) -> str | None:
    return value.isoformat() if value else None


def _request(row: dict[str, Any]) -> dict[str, Any]:
    coin = COINS.get(str(row["method"]))
    binance = row["method"] == BINANCE
    link = binance and row["kind"] == "deposit"
    address = row.get("address") or ""
    symbol = coin.symbol if coin else "USDT"
    credited = row.get("credited")
    out = {
        "id": str(row["id"]),
        "reference": row["reference"],
        "kind": row["kind"],
        "method": row["method"],
        "group": BINANCE if binance else "crypto",
        "symbol": symbol,
        "network": coin.network_name if coin else "Binance Pay",
        "amount": _money(row["amount"]),
        "credited": None if credited is None else _money(credited),
        "status": row["status"],
        "provider_status": row.get("provider_status") or "",
        "address": "" if link else address,
        "checkout_url": address if link else "",
        "extra_id": row.get("extra_id") or "",
        "pay_amount": row.get("pay_amount") or "",
        "paid_amount": row.get("paid_amount") or "",
        "txid": row.get("txid") or "",
        "note": row.get("note") or "",
        "created_at": _iso(row["created_at"]),
        "expires_at": _iso(row.get("expires_at")),
        "decided_at": _iso(row.get("decided_at")),
    }
    if "email" in row:
        out["email"] = row["email"] or ""
        out["provider_payment_id"] = row.get("provider_payment_id") or ""
        out["decided_by"] = row.get("decided_by_email") or ""
        out["can_mark_paid"] = (
            row["kind"] == "deposit"
            and row["status"] in ("waiting", "review", "expired", "failed")
            and bool(row.get("provider_payment_id"))
        )
    return out


def _access(fetch: Fetch | None) -> dict[str, Any]:
    rows = _call(fetch, "SELECT * FROM public.broker_wallet_access")
    return rows[0] if rows else {}


def _license(access: dict[str, Any]) -> dict[str, Any] | None:
    if not access.get("licence_number"):
        return None
    keys = ("licensed_entity", "regulator", "licence_number", "register_url")
    return {k: access.get(k) or "" for k in keys}


def overview(
    user_id: UUID,
    *,
    providers: Providers,
    staff: bool = False,
    switch_on: bool = False,
    fetch: Fetch | None = None,
) -> dict[str, Any]:
    access = _access(fetch)
    wallet = _call(
        fetch,
        "SELECT available, held, currency FROM public.broker_wallets "
        "WHERE user_id = $1::uuid",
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
    public_open = switch_on and access.get("public_open") is True
    return {
        "public_open": public_open,
        "can_deposit": public_open or staff,
        "methods": [{"id": m, "ready": providers.ready(m)} for m in METHODS],
        "licence": _license(access),
        "currency": str(row.get("currency") or "USD"),
        "balance": _money(available + held),
        "available": _money(available),
        "held": _money(held),
        "coins": [
            {
                "id": key,
                "group": "crypto",
                "label": c.label,
                "symbol": c.symbol,
                "network": c.network_name,
                "can_withdraw": key in withdraw_to,
            }
            for key, c in COINS.items()
        ]
        + [
            {
                "id": BINANCE,
                "group": BINANCE,
                "label": "Binance Pay",
                "symbol": "USDT",
                "network": "Binance Pay",
                "can_withdraw": BINANCE in withdraw_to,
            }
        ],
        "limits": {"min": _money(MIN_AMOUNT), "max": _money(MAX_AMOUNT)},
        "requests": [_request(r) for r in requests],
    }


def _create(
    fetch: Fetch | None,
    user_id: UUID,
    kind: str,
    coin: str,
    amount: Decimal,
    address: str,
    key: str,
    staff: bool,
) -> dict[str, Any]:
    return _one(
        _call(
            fetch,
            "SELECT * FROM public.broker_wallet_request("
            "$1::uuid, $2, $3, $4::numeric, $5, $6, $7::boolean, $8::int)",
            str(user_id),
            kind,
            coin,
            amount,
            address,
            key,
            staff,
            MAX_OPEN,
        )
    )


def _settle(
    fetch: Fetch | None,
    request_id: Any,
    status: str,
    *,
    credit: Decimal | None = None,
    provider_status: str = "",
    paid: str = "",
    actor_id: UUID | None = None,
    note: str = "",
) -> dict[str, Any]:
    return _one(
        _call(
            fetch,
            "SELECT * FROM public.broker_wallet_settle("
            "$1::uuid, $2, $3::numeric, $4, $5, $6::uuid, $7)",
            str(request_id),
            status,
            credit,
            provider_status,
            paid,
            str(actor_id) if actor_id else None,
            note,
        )
    )


def plain_amount(value: Any) -> str:
    """Coin amount without an exponent, so it can be pasted into a wallet."""
    number = _decimal(value)
    if number >= Decimal("0.001"):  # drops float noise like 100.03999999999999
        number = round(number, 8)
    text = f"{number:f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


class CoinPayment(NamedTuple):
    payment_id: str
    address: str
    extra_id: str
    pay_amount: str
    expires: datetime | None


def open_coin_payment(
    provider: Provider,
    *,
    coin: str,
    usd: Decimal,
    reference: str,
    description: str,
    callback_url: str,
) -> CoinPayment:
    payment = provider.create_payment(
        {
            "price_amount": float(usd),
            "price_currency": "usd",
            "pay_currency": coin,
            "order_id": reference,
            "order_description": description,
            "ipn_callback_url": callback_url,
        }
    )
    payment_id = str(payment.get("payment_id") or "")
    address = str(payment.get("pay_address") or "")
    pay_amount = plain_amount(payment.get("pay_amount"))
    # The client is told this coin and network: never show another one.
    if (
        not payment_id
        or not address
        or _decimal(pay_amount) <= 0
        or str(payment.get("pay_currency") or "").lower() != coin
        or not valid_address(COINS[coin].network, address)
    ):
        raise RuntimeError("incomplete payment")
    raw = str(payment.get("expiration_estimate_date") or "")
    try:
        expires = datetime.fromisoformat(raw.replace("Z", "+00:00")) if raw else None
    except ValueError:
        expires = None
    extra = str(payment.get("payin_extra_id") or "")
    return CoinPayment(payment_id, address, extra, pay_amount, expires)


def create_deposit(
    user_id: UUID,
    *,
    coin: str,
    amount: Any,
    idempotency_key: str,
    staff: bool,
    providers: Providers,
    callback_url: str,
    switch_on: bool = False,
    return_url: str = "",
    order_url: str = "",
    fetch: Fetch | None = None,
) -> dict[str, Any]:
    if coin not in COINS and coin != BINANCE:
        raise WalletError("METHOD")
    usd = parse_amount(amount)
    provider = providers.crypto
    if not providers.ready(coin):
        raise WalletError("NOT_READY")
    if not (staff or switch_on):
        raise WalletError("NOT_OPEN")
    row = _create(fetch, user_id, "deposit", coin, usd, "", idempotency_key, staff)
    if row.get("address") or row["status"] != "waiting":
        return _request(row)
    if coin == BINANCE:
        return _open_order(row, providers, return_url, order_url, fetch)
    assert provider is not None
    try:
        paid = open_coin_payment(
            provider,
            coin=coin,
            usd=usd,
            reference=str(row["reference"]),
            description="QuantForg wallet deposit",
            callback_url=callback_url,
        )
    except (RuntimeError, ValueError) as exc:
        logger.warning("broker_wallet_provider_failed", coin=coin, error=str(exc)[:200])
        _settle(fetch, row["id"], "failed", provider_status="not_created")
        raise WalletError("PROVIDER") from exc
    return _opened(
        fetch,
        row,
        payment_id=paid.payment_id,
        address=paid.address,
        extra_id=paid.extra_id,
        pay_amount=paid.pay_amount,
        expires=paid.expires,
    )


def _open_order(
    row: dict[str, Any],
    providers: Providers,
    return_url: str,
    order_url: str,
    fetch: Fetch | None,
) -> dict[str, Any]:
    assert providers.binance is not None
    usdt = Decimal(str(row["amount"]))
    try:
        link = providers.binance.open_order(
            reference=str(row["reference"]),
            usdt=usdt,
            return_url=f"{return_url}?payment={row['id']}",
            webhook_url=order_url,
        )
    except (RuntimeError, ValueError) as exc:
        logger.warning("broker_wallet_order_failed", error=str(exc)[:200])
        _settle(fetch, row["id"], "failed", provider_status="not_created")
        raise WalletError("PROVIDER") from exc
    return _opened(
        fetch,
        row,
        payment_id=f"bpay:{row['reference']}",
        address=link,
        extra_id="",
        pay_amount=plain_amount(usdt),
        expires=None,
    )


def _opened(
    fetch: Fetch | None,
    row: dict[str, Any],
    *,
    payment_id: str,
    address: str,
    extra_id: str,
    pay_amount: str,
    expires: datetime | None,
) -> dict[str, Any]:
    saved = _call(
        fetch,
        "UPDATE public.broker_wallet_requests SET provider_payment_id = $2, "
        "address = $3, extra_id = $4, pay_amount = $5, expires_at = $6, "
        "provider_status = 'waiting', checked_at = now() "
        "WHERE id = $1::uuid AND provider_payment_id IS NULL RETURNING *",
        str(row["id"]),
        payment_id,
        address,
        extra_id,
        pay_amount,
        expires,
    )
    if not saved:  # the same click arrived twice; keep the first address
        saved = _call(
            fetch,
            "SELECT * FROM public.broker_wallet_requests WHERE id = $1::uuid",
            str(row["id"]),
        )
    return _request(_one(saved))


def _sync_order(
    row: dict[str, Any], binance: OrderProvider, fetch: Fetch | None
) -> Any:
    try:
        order = binance.find_order(str(row["reference"]))
    except RuntimeError:
        return row  # the next check tries again
    if str(order.get("merchantTradeNo") or "") != trade_no(str(row["reference"])):
        logger.error("broker_wallet_payment_mismatch", reference=row["reference"])
        return row
    state = str(order.get("status") or "").upper()
    amount = plain_amount(order.get("orderAmount"))
    status, credit, paid = str(row["status"]), None, ""
    if state == "PAID":
        paid = amount
        exact = order.get("currency") == "USDT" and (
            _decimal(amount) == _decimal(row["pay_amount"]) > 0
        )
        status = "completed" if exact else "review"
        credit = Decimal(str(row["amount"])) if exact else None
    elif "REFUND" in state:
        status = "review"
    elif state == "EXPIRED":
        status = "expired"
    elif state in ("CANCELED", "ERROR"):
        status = "failed"
    return _record(fetch, row, status, credit, state.lower(), paid)


def _record(
    fetch: Fetch | None,
    row: dict[str, Any],
    status: str,
    credit: Decimal | None,
    state: str,
    paid: str,
) -> dict[str, Any]:
    saved = _settle(
        fetch, row["id"], status, credit=credit, provider_status=state, paid=paid
    )
    if saved["status"] != row["status"]:
        logger.info(
            "broker_wallet_deposit", reference=row["reference"], status=saved["status"]
        )
    return saved


def _sync(row: dict[str, Any], providers: Providers, fetch: Fetch | None) -> Any:
    """Ask the provider about one deposit and record the answer."""
    payment_id = str(row.get("provider_payment_id") or "")
    if (
        row["kind"] != "deposit"
        or not payment_id
        or row["status"]
        in (
            "completed",
            "rejected",
            "review",
        )
    ):
        return row
    if row["method"] == BINANCE:
        pay = providers.binance
        return _sync_order(row, pay, fetch) if pay else row
    provider = providers.crypto
    if provider is None:
        return row
    try:
        payment = provider.get_payment(payment_id)
    except RuntimeError:
        return row  # the next check tries again
    if (
        str(payment.get("order_id") or "") != row["reference"]
        or str(payment.get("price_currency") or "").lower() != "usd"
        or _decimal(payment.get("price_amount")) != Decimal(str(row["amount"]))
    ):
        logger.error("broker_wallet_payment_mismatch", reference=row["reference"])
        return row
    state = str(payment.get("payment_status") or "").lower()
    paid = plain_amount(payment.get("actually_paid"))
    due = _decimal(row["pay_amount"])
    status, credit = str(row["status"]), None
    if state == "finished":
        # Anything but the exact coin and amount goes to a person.
        share = _decimal(paid) / due if due > 0 else Decimal(0)
        exact = str(payment.get("pay_currency") or "").lower() == row["method"]
        if exact and Decimal("0.99") <= share <= Decimal("1.01"):
            status, credit = "completed", Decimal(str(row["amount"]))
        else:
            status = "review"
    elif state == "partially_paid":
        status = "review"
    elif state == "expired":
        status = "expired"
    elif state in ("failed", "refunded"):
        status = "failed"
    return _record(fetch, row, status, credit, state, paid)


def _due(row: dict[str, Any], seconds: int) -> bool:
    checked = row.get("checked_at")
    limit = timedelta(seconds=seconds)
    return not checked or bool(datetime.now(UTC) - checked >= limit)


def get_request(
    user_id: UUID,
    request_id: UUID,
    *,
    providers: Providers,
    fetch: Fetch | None = None,
) -> dict[str, Any]:
    rows = _call(
        fetch,
        "SELECT * FROM public.broker_wallet_requests "
        "WHERE id = $1::uuid AND user_id = $2::uuid",
        str(request_id),
        str(user_id),
    )
    if not rows:
        raise WalletError("NOT_FOUND")
    row = rows[0]
    if row["status"] == "waiting" and _due(row, RECHECK_SECONDS):
        row = _sync(row, providers, fetch)
    return _request(row)


def check_open_deposits(
    *, providers: Providers, user_id: UUID | None = None, fetch: Fetch | None = None
) -> None:
    """Catch payments whose notification never arrived."""
    rows = _call(
        fetch,
        "SELECT * FROM public.broker_wallet_requests WHERE kind = 'deposit' "
        "AND status = 'waiting' AND provider_payment_id IS NOT NULL "
        "AND ($1::uuid IS NULL OR user_id = $1::uuid) "
        "AND created_at > now() - make_interval(days => $2::int) "
        "AND (checked_at IS NULL OR checked_at < now() - interval '60 seconds') "
        "ORDER BY checked_at NULLS FIRST LIMIT 5",
        str(user_id) if user_id else None,
        WATCH_DAYS,
    )
    for row in rows:
        _sync(row, providers, fetch)


def handle_notification(
    payload: dict[str, Any], *, providers: Providers, fetch: Fetch | None = None
) -> dict[str, Any]:
    """A signed notification only says "look again"; the provider's API decides."""
    payment_id = str(payload.get("payment_id") or "")
    parent_id = str(payload.get("parent_payment_id") or "")
    find = "SELECT * FROM public.broker_wallet_requests WHERE provider_payment_id = $1"
    rows = _call(fetch, find, payment_id) if payment_id else []
    if rows:
        return {"ok": True, "status": _sync(rows[0], providers, fetch)["status"]}
    parents = _call(fetch, find, parent_id) if parent_id else []
    state = str(payload.get("payment_status") or "").lower()
    if parents and payment_id and state in ("finished", "partially_paid"):
        # Sent again to an old address: real money, so a person must look at it.
        parent = parents[0]
        _call(
            fetch,
            "INSERT INTO public.broker_wallet_requests (reference, user_id, kind, "
            "method, amount, status, idempotency_key, address, pay_amount, "
            "paid_amount, provider_payment_id, provider_status, note) "
            "VALUES ($1, $2::uuid, 'deposit', $3, $4::numeric, 'review', $5, $6, "
            "'', $7, $8, $9, 'Extra payment to an earlier address') "
            "ON CONFLICT DO NOTHING",
            f"D-X{payment_id}",
            str(parent["user_id"]),
            parent["method"],
            parent["amount"],
            f"provider-{payment_id}",
            parent["address"],
            plain_amount(payload.get("actually_paid")),
            payment_id,
            state,
        )
        return {"ok": True, "status": "review"}
    logger.warning("broker_wallet_unknown_payment", payment_id=payment_id[:40])
    return {"ok": True, "status": "unknown"}


def trade_number(payload: dict[str, Any]) -> str:
    """The order number inside a Binance Pay call, empty when it is not one."""
    data = payload.get("data")
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except ValueError:
            return ""
    number = str(data.get("merchantTradeNo") or "") if isinstance(data, dict) else ""
    return number if number.isalnum() and len(number) <= 32 else ""


def handle_order_notification(
    payload: dict[str, Any], *, providers: Providers, fetch: Fetch | None = None
) -> None:
    """Only a hint: nothing in it is trusted, the order is asked for again."""
    number = trade_number(payload)
    if not number.startswith("D"):
        return
    rows = _call(
        fetch,
        "SELECT * FROM public.broker_wallet_requests WHERE provider_payment_id = $1",
        f"bpay:{number[:1]}-{number[1:]}",
    )
    if rows and _due(rows[0], 2):
        _sync(rows[0], providers, fetch)


def create_withdrawal(
    user_id: UUID,
    *,
    coin: str,
    amount: Any,
    address: str,
    idempotency_key: str,
    fetch: Fetch | None = None,
) -> dict[str, Any]:
    target = address.strip()
    if coin == BINANCE:
        if not (target.isascii() and target.isdigit() and 6 <= len(target) <= 12):
            raise WalletError("ADDRESS")
    elif coin not in COINS:
        raise WalletError("METHOD")
    elif not valid_address(COINS[coin].network, target):
        raise WalletError("ADDRESS")
    return _request(
        _create(
            fetch,
            user_id,
            "withdrawal",
            coin,
            parse_amount(amount),
            target,
            idempotency_key,
            False,
        )
    )


def decide(
    request_id: UUID,
    *,
    status: str,
    actor_id: UUID,
    note: str = "",
    txid: str = "",
    own_only: bool = False,
    fetch: Fetch | None = None,
) -> dict[str, Any]:
    if status == "rejected" and len(note.strip()) < 3:
        raise WalletError("NOTE")
    row = _one(
        _call(
            fetch,
            "SELECT * FROM public.broker_wallet_decide("
            "$1::uuid, $2, $3::uuid, $4, $5, $6::uuid)",
            str(request_id),
            status,
            str(actor_id),
            note.strip(),
            txid.strip(),
            str(actor_id) if own_only else None,
        )
    )
    logger.info("broker_wallet_decided", request_id=str(request_id), status=status)
    return _request(row)


def reject_deposit(
    request_id: UUID, *, actor_id: UUID, note: str, fetch: Fetch | None = None
) -> dict[str, Any]:
    """Staff close a deposit that is in review without adding money."""
    if len(note.strip()) < 3:
        raise WalletError("NOTE")
    row = _settle(fetch, request_id, "rejected", actor_id=actor_id, note=note.strip())
    logger.info("broker_wallet_reviewed", request_id=str(request_id))
    return _request(row)


def mark_paid(
    request_id: UUID,
    *,
    amount: Any,
    txid: str,
    actor_id: UUID,
    owner: bool,
    note: str = "",
    fetch: Fetch | None = None,
) -> dict[str, Any]:
    """Staff saw the payment themselves: add it to the client's balance."""
    usd = parse_amount(amount, minimum=Decimal("0.01"))
    if len(txid.strip()) < 6:
        raise WalletError("TXID")
    row = _one(
        _call(
            fetch,
            "SELECT * FROM public.broker_wallet_mark_paid("
            "$1::uuid, $2::numeric, $3, $4::uuid, $5, $6::boolean)",
            str(request_id),
            usd,
            txid.strip(),
            str(actor_id),
            note.strip(),
            owner,
        )
    )
    logger.info("broker_wallet_marked_paid", reference=row["reference"])
    return _request(row)


def desk(*, switch_on: bool = False, fetch: Fetch | None = None) -> dict[str, Any]:
    """What the finance desk sees: waiting requests, history and the books."""
    sql = (
        "SELECT r.*, u.email, a.email AS decided_by_email "
        "FROM public.broker_wallet_requests r "
        "LEFT JOIN public.users u ON u.id = r.user_id "
        "LEFT JOIN public.users a ON a.id = r.decided_by "
    )
    todo = "r.status IN ('pending', 'processing', 'review')"
    pending = _call(fetch, sql + f"WHERE {todo} ORDER BY r.created_at LIMIT 200")
    recent = _call(
        fetch, sql + f"WHERE NOT {todo} ORDER BY r.created_at DESC LIMIT 300"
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
    access = _access(fetch)
    return {
        "public_open": switch_on and access.get("public_open") is True,
        "switch_on": switch_on,
        "licence": _license(access),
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
