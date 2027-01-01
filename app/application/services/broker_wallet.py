"""Broker wallet: deposits, withdrawals and balance.

Crypto goes through the same payment provider as billing; mobile money and
cards through Flutterwave's hosted checkout. A deposit is credited
only from what the provider's own API answers, never from the browser or from
the notification alone. Withdrawals are paid by staff and need a transaction id.

Who may deposit: staff, and clients once ``broker_wallet_access.public_open`` is
true. The database refuses ``public_open`` without the licence details.

Money moves only inside the database functions, one client at a time, each with
a balanced double-entry record (see the 20270101190000 migration).
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any, NamedTuple, Protocol
from uuid import UUID

from app.application.services.wallet_address import valid_address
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


class Checkout(NamedTuple):
    """A way to pay on Flutterwave's own page, in the client's currency."""

    group: str
    label: str
    place: str
    currency: str
    option: str
    phone: str


CHECKOUTS: dict[str, Checkout] = {
    "momo_rw": Checkout(
        "mobile_money",
        "MTN, Airtel",
        "Rwanda",
        "RWF",
        "mobilemoneyrwanda",
        r"^\+2507[2389]\d{7}$",
    ),
    "momo_ke": Checkout(
        "mobile_money", "M-Pesa", "Kenya", "KES", "mpesa", r"^\+254[17]\d{8}$"
    ),
    "momo_tz": Checkout(
        "mobile_money",
        "Vodacom M-Pesa, Airtel",
        "Tanzania",
        "TZS",
        "mobilemoneytanzania",
        r"^\+255[67]\d{8}$",
    ),
    "card": Checkout("card", "Card", "Visa, Mastercard", "USD", "card", ""),
}
CARD_REFUND = "Refund to the card used"
# Shown on the payment page. A method is ready only when a provider that takes
# it is connected; the page never lets a client start one that is not.
METHODS = ("crypto", "mobile_money", "card", "binance_pay")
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
    "ADDRESS": (422, "This address or number is not valid for the chosen method."),
    "TXID": (422, "Enter the transaction ID of the payment."),
    "NOTE": (422, "Write the reason the client will see."),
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


class CheckoutProvider(Protocol):
    def price(self, usd: Decimal, currency: str) -> Decimal: ...

    def checkout(self, body: dict[str, Any]) -> str: ...

    def find(self, reference: str) -> dict[str, Any] | None: ...


@dataclass(frozen=True)
class Providers:
    crypto: Provider | None = None
    checkout: CheckoutProvider | None = None

    def ready(self, group: str) -> bool:
        if group == "crypto":
            return self.crypto is not None
        return group in ("mobile_money", "card") and self.checkout is not None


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
    way = CHECKOUTS.get(str(row["method"]))
    deposit = row["kind"] == "deposit"
    address = row.get("address") or ""
    if coin:
        symbol, network, currency = coin.symbol, coin.network_name, coin.symbol
    elif way:
        name = "Card" if way.group == "card" else "Mobile Money"
        symbol, currency = name, way.currency
        network = way.place if way.group == "card" else f"{way.label} {way.place}"
    else:
        symbol = currency = str(row["method"]).upper()
        network = ""
    credited = row.get("credited")
    out = {
        "id": str(row["id"]),
        "reference": row["reference"],
        "kind": row["kind"],
        "method": row["method"],
        "group": "crypto" if coin else (way.group if way else ""),
        "symbol": symbol,
        "network": network,
        "pay_currency": currency,
        "amount": _money(row["amount"]),
        "credited": None if credited is None else _money(credited),
        "status": row["status"],
        "provider_status": row.get("provider_status") or "",
        "address": "" if way and deposit else address,
        "checkout_url": address if way and deposit else "",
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
    public_open = access.get("public_open") is True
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
                "id": key,
                "group": w.group,
                "label": w.label,
                "symbol": "Card" if w.group == "card" else "Mobile Money",
                "network": w.place,
                "can_withdraw": key in withdraw_to,
            }
            for key, w in CHECKOUTS.items()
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


def _plain(value: Any) -> str:
    """Coin amount without an exponent, so it can be pasted into a wallet."""
    number = _decimal(value)
    if number >= Decimal("0.001"):  # drops float noise like 100.03999999999999
        number = round(number, 8)
    text = f"{number:f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


def create_deposit(
    user_id: UUID,
    *,
    coin: str,
    amount: Any,
    idempotency_key: str,
    staff: bool,
    providers: Providers,
    callback_url: str,
    return_url: str = "",
    email: str = "",
    fetch: Fetch | None = None,
) -> dict[str, Any]:
    way = CHECKOUTS.get(coin)
    if coin not in COINS and not way:
        raise WalletError("METHOD")
    usd = parse_amount(amount)
    provider = providers.crypto
    if not providers.ready(way.group if way else "crypto"):
        raise WalletError("NOT_READY")
    row = _create(fetch, user_id, "deposit", coin, usd, "", idempotency_key, staff)
    if row.get("address") or row["status"] != "waiting":
        return _request(row)
    if way:
        return _open_checkout(row, way, providers, return_url, email, fetch)
    assert provider is not None
    try:
        payment = provider.create_payment(
            {
                "price_amount": float(usd),
                "price_currency": "usd",
                "pay_currency": coin,
                "order_id": row["reference"],
                "order_description": "QuantForg wallet deposit",
                "ipn_callback_url": callback_url,
            }
        )
        payment_id = str(payment.get("payment_id") or "")
        address = str(payment.get("pay_address") or "")
        pay_amount = _plain(payment.get("pay_amount"))
        # The client is told this coin and network: never show another one.
        if (
            not payment_id
            or not address
            or _decimal(pay_amount) <= 0
            or str(payment.get("pay_currency") or "").lower() != coin
            or not valid_address(COINS[coin].network, address)
        ):
            raise RuntimeError("incomplete payment")
    except (RuntimeError, ValueError) as exc:
        logger.warning("broker_wallet_provider_failed", coin=coin, error=str(exc)[:200])
        _settle(fetch, row["id"], "failed", provider_status="not_created")
        raise WalletError("PROVIDER") from exc
    expires = None
    raw = str(payment.get("expiration_estimate_date") or "")
    try:
        expires = datetime.fromisoformat(raw.replace("Z", "+00:00")) if raw else None
    except ValueError:
        expires = None
    return _opened(
        fetch,
        row,
        payment_id=payment_id,
        address=address,
        extra_id=str(payment.get("payin_extra_id") or ""),
        pay_amount=pay_amount,
        expires=expires,
    )


def _open_checkout(
    row: dict[str, Any],
    way: Checkout,
    providers: Providers,
    return_url: str,
    email: str,
    fetch: Fetch | None,
) -> dict[str, Any]:
    flw = providers.checkout
    assert flw is not None
    try:
        cost = flw.price(Decimal(str(row["amount"])), way.currency)
        link = flw.checkout(
            {
                "tx_ref": row["reference"],
                "amount": str(cost),
                "currency": way.currency,
                "payment_options": way.option,
                "redirect_url": f"{return_url}?payment={row['id']}",
                "customer": {"email": email, "name": email.split("@")[0]},
                "customizations": {"title": "QuantForg wallet deposit"},
            }
        )
    except (RuntimeError, ArithmeticError, ValueError) as exc:
        logger.warning("broker_wallet_checkout_failed", error=str(exc)[:200])
        _settle(fetch, row["id"], "failed", provider_status="not_created")
        raise WalletError("PROVIDER") from exc
    return _opened(
        fetch,
        row,
        payment_id=f"flw:{row['reference']}",
        address=link,
        extra_id="",
        pay_amount=_plain(cost),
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


def _sync_checkout(
    row: dict[str, Any], flw: CheckoutProvider, way: Checkout, fetch: Fetch | None
) -> Any:
    try:
        tx = flw.find(str(row["reference"]))
    except RuntimeError:
        return row  # the next check tries again
    status, credit, state, paid = "waiting", None, "waiting", ""
    if tx is None:
        # The link is not used any more after a day.
        if datetime.now(UTC) - row["created_at"] > timedelta(days=1):
            status = state = "expired"
    elif str(tx.get("tx_ref") or "") != row["reference"]:
        logger.error("broker_wallet_payment_mismatch", reference=row["reference"])
        return row
    else:
        state = str(tx.get("status") or "").lower()
        paid = _plain(tx.get("amount"))
        if state == "successful":
            exact = tx.get("currency") == way.currency and (
                _decimal(paid) == _decimal(row["pay_amount"]) > 0
            )
            status = "completed" if exact else "review"
            credit = Decimal(str(row["amount"])) if exact else None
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
    way = CHECKOUTS.get(str(row["method"]))
    if way:
        flw = providers.checkout
        return _sync_checkout(row, flw, way, fetch) if flw else row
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
    paid = _plain(payment.get("actually_paid"))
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
    saved = _settle(
        fetch, row["id"], status, credit=credit, provider_status=state, paid=paid
    )
    if saved["status"] != row["status"]:
        logger.info(
            "broker_wallet_deposit", reference=row["reference"], status=saved["status"]
        )
    return saved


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
            _plain(payload.get("actually_paid")),
            payment_id,
            state,
        )
        return {"ok": True, "status": "review"}
    logger.warning("broker_wallet_unknown_payment", payment_id=payment_id[:40])
    return {"ok": True, "status": "unknown"}


def handle_checkout_notification(
    payload: dict[str, Any], *, providers: Providers, fetch: Fetch | None = None
) -> dict[str, Any]:
    data = payload.get("data")
    reference = str(data.get("tx_ref") or "") if isinstance(data, dict) else ""
    rows = _call(
        fetch,
        "SELECT * FROM public.broker_wallet_requests "
        "WHERE reference = $1 AND provider_payment_id = $2",
        reference,
        f"flw:{reference}",
    )
    if not rows:
        return {"ok": True, "status": "unknown"}
    return {"ok": True, "status": _sync(rows[0], providers, fetch)["status"]}


def create_withdrawal(
    user_id: UUID,
    *,
    coin: str,
    amount: Any,
    address: str,
    idempotency_key: str,
    fetch: Fetch | None = None,
) -> dict[str, Any]:
    way = CHECKOUTS.get(coin)
    target = address.strip()
    if way and way.group == "card":
        target = CARD_REFUND
    elif way:
        target = re.sub(r"[\s()-]", "", target)
        if not re.match(way.phone, target):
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


def review_deposit(
    request_id: UUID,
    *,
    credit: Any | None,
    actor_id: UUID,
    note: str,
    fetch: Fetch | None = None,
) -> dict[str, Any]:
    """Staff finish a deposit that was not paid exactly."""
    if credit is None and len(note.strip()) < 3:
        raise WalletError("NOTE")
    usd = None if credit is None else parse_amount(credit, minimum=Decimal("0.01"))
    row = _settle(
        fetch,
        request_id,
        "rejected" if usd is None else "completed",
        credit=usd,
        actor_id=actor_id,
        note=note.strip(),
    )
    logger.info("broker_wallet_reviewed", request_id=str(request_id))
    return _request(row)


def desk(*, fetch: Fetch | None = None) -> dict[str, Any]:
    """What the finance desk sees: waiting requests, history and the books."""
    sql = (
        "SELECT r.*, u.email FROM public.broker_wallet_requests r "
        "LEFT JOIN public.users u ON u.id = r.user_id "
    )
    todo = "r.status IN ('pending', 'processing', 'review')"
    pending = _call(fetch, sql + f"WHERE {todo} ORDER BY r.created_at LIMIT 200")
    recent = _call(fetch, sql + f"WHERE NOT {todo} ORDER BY r.created_at DESC LIMIT 50")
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
        "public_open": access.get("public_open") is True,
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
