"""Wallet rules in front of the database: amounts, addresses, provider answers."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import uuid4

import pytest

from app.application.services import broker_wallet as bw
from app.application.services.wallet_address import valid_address
from app.domain.billing.flutterwave import FlutterwaveClient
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
        names = {d.call.__qualname__ for d in route.dependant.dependencies}  # type: ignore[attr-defined]
        path = route.path  # type: ignore[attr-defined]
        if "/desk" in path:
            assert any(n.startswith("require_roles") for n in names), path
        elif not path.endswith(("/ipn", "/flutterwave")):
            assert "get_current_user" in names, path


def test_small_coin_amounts_have_no_exponent() -> None:
    assert bw._plain(4.2e-05) == "0.000042"
    assert bw._plain("100") == "100"
    assert bw._plain(100.03999999999999) == "100.04"


class Flw:
    def __init__(self, tx: dict[str, Any] | None = None) -> None:
        self.tx = tx
        self.body: dict[str, Any] = {}

    def price(self, usd: Decimal, currency: str) -> Decimal:
        return usd * 1450 if currency == "RWF" else usd

    def checkout(self, body: dict[str, Any]) -> str:
        self.body = body
        return "https://checkout.flutterwave.com/v3/hosted/pay/x"

    def find(self, reference: str) -> dict[str, Any] | None:
        return self.tx


@pytest.mark.parametrize(
    ("tx", "status", "credit"),
    [
        (None, "waiting", None),
        ({"status": "pending"}, "waiting", None),
        ({"status": "failed"}, "waiting", None),
        ({"status": "successful"}, "completed", Decimal("50")),
        ({"status": "successful", "amount": 500}, "review", None),
        ({"status": "successful", "currency": "NGN"}, "review", None),
    ],
)
def test_mobile_money_is_credited_only_when_paid_exactly(
    tx: dict[str, Any] | None, status: str, credit: Decimal | None
) -> None:
    calls: list[tuple[Any, ...]] = []

    def fetch(_sql: str, *args: Any) -> list[dict[str, Any]]:
        calls.append(args)
        return [{**_row(), "status": args[1]}]

    full = tx and {"tx_ref": "D-1", "amount": 72500, "currency": "RWF", **tx}
    row = _row(method="momo_rw", pay_amount="72500")
    bw._sync(row, bw.Providers(checkout=Flw(full)), fetch)
    assert calls[0][1] == status and calls[0][2] == credit
    calls.clear()
    bw._sync(row, bw.Providers(checkout=Flw({**(full or {}), "tx_ref": "D-2"})), fetch)
    assert not calls


def test_mobile_money_opens_a_checkout_in_local_money() -> None:
    def fetch(sql: str, *args: Any) -> list[dict[str, Any]]:
        row = _row(method="momo_rw", address="", provider_payment_id=None)
        if sql.startswith("UPDATE"):
            assert args[1] == "flw:D-1"
            row |= {"address": args[2], "pay_amount": args[4]}
        return [row]

    flw = Flw()
    kwargs: dict[str, Any] = {
        "coin": "momo_rw",
        "amount": "50",
        "idempotency_key": "k" * 10,
        "staff": True,
        "callback_url": "",
        "return_url": "https://site.test/funds/deposit",
        "email": "a@b.test",
        "fetch": fetch,
    }
    out = bw.create_deposit(uuid4(), providers=bw.Providers(checkout=flw), **kwargs)
    assert flw.body["currency"] == "RWF" and flw.body["amount"] == "72500"
    assert flw.body["payment_options"] == "mobilemoneyrwanda"
    assert out["checkout_url"].startswith("https://checkout.") and not out["address"]
    assert (out["pay_amount"], out["pay_currency"]) == ("72500", "RWF")
    with pytest.raises(bw.WalletError) as err:
        bw.create_deposit(uuid4(), providers=bw.Providers(), **kwargs)
    assert err.value.code == "NOT_READY"


@pytest.mark.parametrize(
    ("method", "to", "saved"),
    [
        ("momo_rw", "+250 788 123 456", "+250788123456"),
        ("momo_rw", "+254712345678", None),
        ("momo_ke", "+254712345678", "+254712345678"),
        ("momo_tz", "0712345678", None),
        ("card", "", bw.CARD_REFUND),
    ],
)
def test_withdrawal_destination(method: str, to: str, saved: str | None) -> None:
    seen: list[Any] = []

    def fetch(_sql: str, *args: Any) -> list[dict[str, Any]]:
        seen.append(args[4])
        return [_row(kind="withdrawal", method=method, address=args[4])]

    def go() -> dict[str, Any]:
        return bw.create_withdrawal(
            uuid4(),
            coin=method,
            amount="50",
            address=to,
            idempotency_key="k" * 10,
            fetch=fetch,
        )

    if saved is None:
        with pytest.raises(bw.WalletError):
            go()
        assert not seen
    else:
        assert go()["address"] == saved and seen == [saved]


def test_flutterwave_test_keys_and_bad_rates_are_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with pytest.raises(ValueError):
        FlutterwaveClient("FLWSECK_TEST-abc-X")
    client = FlutterwaveClient("FLWSECK-abc-X")
    answer = {
        "rate": 0.00069,
        "source": {"currency": "RWF", "amount": 72463.76},
        "destination": {"currency": "USD", "amount": 50},
    }
    monkeypatch.setattr(client, "_request", lambda *_a, **_k: answer)
    assert client.price(Decimal("50"), "RWF") == 72464
    answer["rate"] = 0.9
    with pytest.raises(RuntimeError):
        client.price(Decimal("50"), "RWF")
