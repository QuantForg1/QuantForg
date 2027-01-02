"""Wallet rules in front of the database: amounts, addresses, provider answers."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import uuid4

import pytest

from app.application.services import broker_wallet as bw
from app.application.services.wallet_address import valid_address
from app.domain.billing.binance_pay import BinancePayClient
from app.presentation.routers import broker_wallet as router

pytestmark = [pytest.mark.unit]

TRON = "TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t"


def _row(**over: Any) -> dict[str, Any]:
    return {
        "id": uuid4(),
        "reference": "D-1",
        "kind": "deposit",
        "method": "usdttrc20",
        "amount": Decimal("50"),
        "status": "waiting",
        "created_at": datetime.now(UTC),
        "checked_at": None,
        "pay_amount": "50",
        "provider_payment_id": "77",
        **over,
    }


class Pay:
    def __init__(self, **answer: Any) -> None:
        self.answer = {
            "payment_id": 77,
            "pay_address": TRON,
            "pay_amount": 50,
            "pay_currency": "usdttrc20",
            "order_id": "D-1",
            "price_currency": "usd",
            "price_amount": 50,
            "actually_paid": 50,
            **answer,
        }
        self.sent: list[dict[str, Any]] = []

    def create_payment(self, body: dict[str, Any]) -> dict[str, Any]:
        self.sent.append(body)
        return self.answer

    def get_payment(self, payment_id: str) -> dict[str, Any]:
        assert payment_id == "77"
        return self.answer


@pytest.mark.parametrize(
    "bad", ["", "abc", "19.99", "10000.01", "-50", "NaN", "20.005"]
)
def test_bad_amounts_never_reach_the_database(bad: str) -> None:
    with pytest.raises(bw.WalletError) as err:
        bw.parse_amount(bad)
    assert err.value.code == "AMOUNT" and err.value.status == 422


@pytest.mark.parametrize(
    ("network", "address", "ok"),
    [
        ("tron", TRON, True),
        ("tron", TRON[:-1] + "u", False),
        ("tron", "0xdAC17F958D2ee523a2206206994597C13D831ec7", False),
        ("evm", "0xdAC17F958D2ee523a2206206994597C13D831ec7", True),
        ("evm", "0xdAC17F958D2ee523a2206206994597C13D831ec", False),
        ("evm", "0x" + "0" * 40, False),
        ("bitcoin", "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa", True),
        ("bitcoin", "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNb", False),
        ("bitcoin", "bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4", True),
        ("bitcoin", "bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t5", False),
        (
            "bitcoin",
            "bc1p0xlxvlhemja6c4dqv22uapctqupfhlxm9h8z3k2e72q4k9hcz7vqzk5jj0",
            True,
        ),
        ("solana", "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v", True),
        ("solana", "So11111111111111111111111111111111111111112", True),
        ("solana", "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyT", False),
        ("solana", "0xdAC17F958D2ee523a2206206994597C13D831ec7", False),
        ("solana", "1" * 32, False),
    ],
)
def test_addresses_are_checked_for_their_network(
    network: str, address: str, ok: bool
) -> None:
    assert valid_address(network, address) is ok


def _settled(answer: Pay, row: dict[str, Any] | None = None) -> tuple[Any, ...] | None:
    calls: list[tuple[Any, ...]] = []

    def fetch(sql: str, *args: Any) -> list[dict[str, Any]]:
        calls.append((sql, *args))
        return [{**_row(), "status": args[1]}]

    bw._sync(row or _row(), bw.Providers(crypto=answer), fetch)
    return calls[0] if calls else None


@pytest.mark.parametrize(
    ("answer", "status", "credit"),
    [
        ({"payment_status": "waiting", "actually_paid": 0}, "waiting", None),
        ({"payment_status": "confirmed"}, "waiting", None),
        ({"payment_status": "finished"}, "completed", Decimal("50")),
        ({"payment_status": "finished", "actually_paid": 30}, "review", None),
        ({"payment_status": "finished", "actually_paid": 90}, "review", None),
        ({"payment_status": "finished", "pay_currency": "trx"}, "review", None),
        ({"payment_status": "partially_paid", "actually_paid": 9}, "review", None),
        ({"payment_status": "expired"}, "expired", None),
        ({"payment_status": "failed"}, "failed", None),
    ],
)
def test_only_an_exact_finished_payment_is_credited(
    answer: dict[str, Any], status: str, credit: Decimal | None
) -> None:
    call = _settled(Pay(**answer))
    assert call is not None and call[2] == status and call[3] == credit


def test_someone_elses_payment_changes_nothing() -> None:
    for other in ({"order_id": "D-2"}, {"price_amount": 5}, {"price_currency": "eur"}):
        assert _settled(Pay(payment_status="finished", **other)) is None
    done = _row(status="completed")
    assert _settled(Pay(payment_status="finished"), done) is None


def test_deposit_shows_only_a_complete_address_for_the_chosen_coin() -> None:
    def open_deposit(pay: Pay) -> tuple[dict[str, Any] | None, list[str]]:
        seen: list[str] = []

        def fetch(sql: str, *args: Any) -> list[dict[str, Any]]:
            seen.append(sql.split("(")[0])
            if sql.startswith("UPDATE"):
                return [_row(address=args[2], pay_amount=args[4])]
            return [_row(address="", provider_payment_id=None)]

        try:
            out = bw.create_deposit(
                uuid4(),
                coin="usdttrc20",
                amount="50",
                idempotency_key="k" * 10,
                staff=True,
                providers=bw.Providers(crypto=pay),
                callback_url="https://api.test/ipn",
                fetch=fetch,
            )
        except bw.WalletError as exc:
            assert exc.code == "PROVIDER"
            out = None
        return out, seen

    good = Pay()
    out, _ = open_deposit(good)
    assert out and out["address"] == TRON and out["pay_amount"] == "50"
    assert good.sent[0]["order_id"] == "D-1"
    for broken in (
        {"pay_address": ""},
        {"pay_currency": "usdtbsc"},
        {"pay_address": TRON[:-1] + "u"},
        {"pay_amount": None},
    ):
        out, seen = open_deposit(Pay(**broken))
        assert out is None and "broker_wallet_settle" in seen[-1]


def test_database_refusals_become_clear_messages() -> None:
    def refuse(*_a: Any) -> Any:
        raise RuntimeError("WALLET:NOT_ENOUGH_BALANCE")

    def broken(*_a: Any) -> Any:
        raise RuntimeError("connection lost host=secret")

    with pytest.raises(bw.WalletError) as err:
        bw.decide(uuid4(), status="completed", actor_id=uuid4(), fetch=refuse)
    assert err.value.status == 409 and "balance" in err.value.message
    with pytest.raises(bw.WalletError) as err:
        bw.overview(uuid4(), providers=bw.Providers(), fetch=broken)
    assert err.value.status == 503 and "secret" not in err.value.message


def test_clients_cannot_deposit_before_opening() -> None:
    assert (
        bw.overview(uuid4(), providers=bw.Providers(), fetch=lambda *_a: [])[
            "can_deposit"
        ]
        is False
    )
    assert (
        bw.overview(
            uuid4(), providers=bw.Providers(), staff=True, fetch=lambda *_a: []
        )["can_deposit"]
        is True
    )


def test_every_route_needs_a_login_and_the_desk_needs_an_admin() -> None:
    for route in router.router.routes:
        direct = route.dependant.dependencies  # type: ignore[attr-defined]
        nested = [n for d in direct for n in d.dependencies]
        names = {d.call.__qualname__ for d in [*direct, *nested]}
        path = route.path  # type: ignore[attr-defined]
        if "/desk" in path:
            assert any(n.startswith("require_roles") for n in names), path
        elif not path.endswith(("/ipn", "/binance")):
            assert "get_current_user" in names, path
        if path.endswith(("/deposits", "/withdrawals")):
            assert "verified_user" in names, path


def test_small_coin_amounts_have_no_exponent() -> None:
    assert bw.plain_amount(4.2e-05) == "0.000042"
    assert bw.plain_amount("100") == "100"
    assert bw.plain_amount(100.03999999999999) == "100.04"


class Binance:
    def __init__(self, **order: Any) -> None:
        self.order = {
            "merchantTradeNo": "D1",
            "currency": "USDT",
            "orderAmount": "50",
            **order,
        }
        self.opened: dict[str, Any] = {}

    def open_order(self, **kwargs: Any) -> str:
        self.opened = kwargs
        return "https://pay.binance.com/checkout/x"

    def find_order(self, reference: str) -> dict[str, Any]:
        return self.order


@pytest.mark.parametrize(
    ("order", "status", "credit"),
    [
        ({"status": "INITIAL"}, "waiting", None),
        ({"status": "PENDING"}, "waiting", None),
        ({"status": "PAID"}, "completed", Decimal("50")),
        ({"status": "PAID", "orderAmount": "49"}, "review", None),
        ({"status": "PAID", "currency": "BTC"}, "review", None),
        ({"status": "FULL_REFUNDED"}, "review", None),
        ({"status": "EXPIRED"}, "expired", None),
        ({"status": "CANCELED"}, "failed", None),
    ],
)
def test_binance_pay_is_credited_only_when_paid_exactly(
    order: dict[str, Any], status: str, credit: Decimal | None
) -> None:
    calls: list[tuple[Any, ...]] = []

    def fetch(_sql: str, *args: Any) -> list[dict[str, Any]]:
        calls.append(args)
        return [{**_row(), "status": args[1]}]

    row = _row(method="binance_pay")
    bw._sync(row, bw.Providers(binance=Binance(**order)), fetch)
    assert calls[0][1] == status and calls[0][2] == credit
    calls.clear()
    other = Binance(**{**order, "merchantTradeNo": "D2"})
    bw._sync(row, bw.Providers(binance=other), fetch)
    assert not calls


def test_binance_pay_opens_an_order_and_waits_for_its_keys() -> None:
    def fetch(sql: str, *args: Any) -> list[dict[str, Any]]:
        row = _row(method="binance_pay", address="", provider_payment_id=None)
        if sql.startswith("UPDATE"):
            assert args[1] == "bpay:D-1"
            row |= {"address": args[2], "pay_amount": args[4]}
        return [row]

    pay = Binance()
    kwargs: dict[str, Any] = {
        "coin": "binance_pay",
        "amount": "50",
        "idempotency_key": "k" * 10,
        "staff": True,
        "callback_url": "",
        "order_url": "https://api.test/binance",
        "return_url": "https://site.test/funds/deposit",
        "fetch": fetch,
    }
    out = bw.create_deposit(uuid4(), providers=bw.Providers(binance=pay), **kwargs)
    assert pay.opened["usdt"] == 50 and pay.opened["reference"] == "D-1"
    assert out["checkout_url"].startswith("https://pay.") and not out["address"]
    with pytest.raises(bw.WalletError) as err:
        bw.create_deposit(uuid4(), providers=bw.Providers(), **kwargs)
    assert err.value.code == "NOT_READY"


def test_binance_notification_only_triggers_a_lookup() -> None:
    asked: list[Any] = []

    def fetch(sql: str, *args: Any) -> list[dict[str, Any]]:
        asked.append(args)
        if sql.startswith("SELECT * FROM public.broker_wallet_requests"):
            return [_row(method="binance_pay")]
        return [{**_row(), "status": args[1]}]

    lie = {"bizStatus": "PAY_SUCCESS", "data": '{"merchantTradeNo":"D1"}'}
    providers = bw.Providers(binance=Binance(status="INITIAL"))
    bw.handle_order_notification(lie, providers=providers, fetch=fetch)
    assert asked[0] == ("bpay:D-1",) and asked[1][1] == "waiting"
    for bad in ({}, {"data": "x"}, {"data": {"merchantTradeNo": "D' OR 1"}}):
        asked.clear()
        bw.handle_order_notification(bad, providers=providers, fetch=fetch)
        assert not asked


@pytest.mark.parametrize(
    ("method", "to", "ok"),
    [
        ("binance_pay", " 123456789 ", True),
        ("binance_pay", "me@mail.test", False),
        ("binance_pay", "", False),
        ("usdttrc20", TRON, True),
        ("usdttrc20", "123456789", False),
        ("card", TRON, False),
    ],
)
def test_withdrawal_destination(method: str, to: str, ok: bool) -> None:
    def go() -> dict[str, Any]:
        return bw.create_withdrawal(
            uuid4(),
            coin=method,
            amount="50",
            address=to,
            idempotency_key="k" * 10,
            fetch=lambda _sql, *a: [_row(kind="withdrawal", address=a[4])],
        )

    if ok:
        assert go()["address"] == to.strip()
    else:
        with pytest.raises(bw.WalletError):
            go()


def test_binance_requests_are_signed_as_documented(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import hashlib
    import hmac
    import io

    from app.domain.billing import binance_pay as bp

    sent: list[Any] = []

    def urlopen(req: Any, timeout: float) -> Any:
        sent.append(req)
        return io.BytesIO(
            b'{"status":"SUCCESS","data":{"universalUrl":"https://app.binance.com/x"}}'
        )

    monkeypatch.setattr(bp, "urlopen", urlopen)
    client = BinancePayClient(api_key="id", secret_key="sec")
    link = client.open_order(
        reference="D-AB12", usdt=Decimal("20.5"), return_url="", webhook_url=""
    )
    assert link == "https://app.binance.com/x"
    head = {k.lower(): v for k, v in sent[0].header_items()}
    stamp, nonce = head["binancepay-timestamp"], head["binancepay-nonce"]
    text = f"{stamp}\n{nonce}\n{sent[0].data.decode()}\n"
    want = hmac.new(b"sec", text.encode(), hashlib.sha512).hexdigest().upper()
    assert head["binancepay-signature"] == want and len(nonce) == 32
    assert b'"merchantTradeNo":"DAB12"' in sent[0].data


def test_binance_pay_goes_off_when_payments_cannot_be_confirmed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import io
    from email.message import Message
    from urllib.error import HTTPError

    from app.domain.billing import binance_pay as bp

    body = b""

    def urlopen(req: Any, timeout: float) -> Any:
        raise HTTPError(req.full_url, 400, "", Message(), io.BytesIO(body))

    monkeypatch.setattr(bp, "urlopen", urlopen)
    monkeypatch.setattr(bp, "_state", {"at": 0.0, "ok": 0.0})
    monkeypatch.setattr(bp, "_refused", {"number": ""})
    client = BinancePayClient(api_key="id", secret_key="sec")

    def usable() -> bool:
        bp._state["at"] = 0.0  # ask again
        return client.usable()

    assert not usable()  # no answer we understand
    body = b'{"status":"FAIL","code":"400202","errorMessage":"no order"}'
    assert usable()
    body = b'{"status":"FAIL","code":"400606","errorMessage":"no accessibility"}'
    assert not usable()
    # A real lookup was refused: a good-looking check does not turn it back on.
    with pytest.raises(bp.BinanceRefused):
        client.find_order("D-1")
    body = b'{"status":"FAIL","code":"400202","errorMessage":"no order"}'
    assert not usable()
    good = b'{"status":"SUCCESS","data":{"status":"INITIAL"}}'
    monkeypatch.setattr(bp, "urlopen", lambda *_a, **_k: io.BytesIO(good))
    assert usable()


@pytest.mark.parametrize("switch_on", [False, True])
@pytest.mark.parametrize("licensed", [False, True])
def test_clients_deposit_only_when_both_locks_are_open(
    switch_on: bool, licensed: bool
) -> None:
    def fetch(sql: str, *_a: Any) -> list[dict[str, Any]]:
        return [{"public_open": licensed}] if "broker_wallet_access" in sql else []

    def seen(**who: Any) -> Any:
        return bw.overview(
            uuid4(), providers=bw.Providers(), switch_on=switch_on, fetch=fetch, **who
        )["can_deposit"]

    assert seen() is (switch_on and licensed)
    assert seen(staff=True) is True
    assert bw.desk(switch_on=switch_on, fetch=fetch)["public_open"] is (
        switch_on and licensed
    )


def test_switch_off_refuses_a_client_before_anything_is_saved() -> None:
    def fetch(*_a: Any) -> list[dict[str, Any]]:
        raise AssertionError("nothing may be saved")

    with pytest.raises(bw.WalletError) as err:
        bw.create_deposit(
            uuid4(),
            coin="btc",
            amount="50",
            idempotency_key="12345678",
            staff=False,
            providers=bw.Providers(crypto=Pay()),
            callback_url="https://x",
            fetch=fetch,
        )
    assert err.value.code == "NOT_OPEN"


def test_marking_a_deposit_paid_needs_an_amount_and_a_transaction() -> None:
    def fetch(*_a: Any) -> list[dict[str, Any]]:
        raise AssertionError("refused before the database")

    for amount, txid, code in (("0", "tx-123456", "AMOUNT"), ("50", " ab ", "TXID")):
        with pytest.raises(bw.WalletError) as err:
            bw.mark_paid(
                uuid4(),
                amount=amount,
                txid=txid,
                actor_id=uuid4(),
                owner=True,
                fetch=fetch,
            )
        assert err.value.code == code
