"""Demo accounts: only real broker logins, only for their owner, and limited."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import uuid4

import pytest

from app.application.services import trading_accounts as ta
from app.domain.trading_accounts import demo_opener as do
from app.presentation.routers import trading_accounts as router

pytestmark = [pytest.mark.unit]

USER = uuid4()


class Broker:
    server, company = "Demo-Server", "Demo Broker Ltd"

    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.asked: list[dict[str, Any]] = []

    def open(self, **k: Any) -> do.OpenedAccount:
        self.asked.append(k)
        if self.fail:
            raise RuntimeError("HTTP 400")
        return do.OpenedAccount("5012345", "Main#1", "View#1", self.server)


class Store:
    def __init__(self, opened: int = 0, tries: int = 0, busy: bool = False) -> None:
        self.used = {"opened": opened, "tries": tries}
        self.busy = busy
        self.row: dict[str, Any] = {}

    def __call__(self, sql: str, *a: Any) -> list[dict[str, Any]]:
        if "count(*)" in sql:
            return [self.used]
        if sql.startswith("INSERT"):
            if self.busy:
                return []
            self.row = {
                "id": uuid4(),
                "user_id": a[0],
                "company": a[1],
                "server": a[2],
                "balance": Decimal(a[3]),
                "leverage": a[4],
                "status": "opening",
                "login": "",
                "created_at": datetime.now(UTC),
            }
            return [self.row]
        if "login = $2" in sql:
            self.row |= {
                "status": "open",
                "login": a[1],
                "server": a[2],
                "password_sealed": a[3],
                "investor_sealed": a[4],
            }
            return [self.row]
        if "interval '3 minutes'" in sql:
            return []
        if sql.startswith("UPDATE"):
            self.row["status"] = "failed"
            return [self.row]
        if "id = $1::uuid" in sql:
            mine = self.row and a == (str(self.row["id"]), self.row["user_id"])
            return [self.row] if mine and self.row["status"] == "open" else []
        return [self.row] if self.row.get("status") == "open" else []


def _open(store: Store, opener: Any, **over: Any) -> dict[str, Any]:
    details: dict[str, Any] = {
        "email": "a@b.co",
        "name": " Keza  Aline ",
        "phone": "+250 788 123 456",
        "balance": 1000,
        "leverage": 100,
        **over,
    }
    return ta.open_demo(USER, opener=opener, fetch=store, **details)


def test_the_login_is_the_brokers_and_the_password_is_stored_sealed() -> None:
    store, broker = Store(), Broker()
    out = _open(store, broker)
    assert out["login"] == "5012345"
    assert "password" not in out
    assert broker.asked[0]["phone"] == "+250788123456"
    assert broker.asked[0]["name"] == "Keza Aline"
    assert "Main#1" not in str(store.row) and "View#1" not in str(store.row)
    full = ta.credentials(USER, store.row["id"], fetch=store)
    assert (full["password"], full["investor_password"]) == ("Main#1", "View#1")
    with pytest.raises(ta.AccountError) as err:
        ta.credentials(uuid4(), store.row["id"], fetch=store)
    assert err.value.code == "NOT_FOUND"


def test_a_refused_request_shows_no_account() -> None:
    store = Store()
    with pytest.raises(ta.AccountError) as err:
        _open(store, Broker(fail=True))
    assert err.value.code == "BROKER"
    assert store.row["status"] == "failed"
    assert ta.overview(USER, opener=None, fetch=store)["accounts"] == []


@pytest.mark.parametrize(
    ("store", "over", "code"),
    [
        (Store(), {"balance": 999}, "CHOICE"),
        (Store(), {"leverage": 3000}, "CHOICE"),
        (Store(), {"name": "K"}, "NAME"),
        (Store(), {"phone": "0788123456"}, "PHONE"),
        (Store(opened=3), {}, "TOO_MANY"),
        (Store(tries=6), {}, "TRIES"),
        (Store(busy=True), {}, "OPENING"),
    ],
)
def test_refused_before_the_broker_is_asked(
    store: Store, over: dict[str, Any], code: str
) -> None:
    broker = Broker()
    with pytest.raises(ta.AccountError) as err:
        _open(store, broker, **over)
    assert err.value.code == code
    assert broker.asked == []


def test_not_ready_without_a_provider() -> None:
    with pytest.raises(ta.AccountError) as err:
        _open(Store(), None)
    assert err.value.code == "NOT_READY"


def test_waiting_repeats_the_same_request(monkeypatch: pytest.MonkeyPatch) -> None:
    opener = do.DemoOpener(token="t", server="S", account_type="x", company="C")
    seen: list[str] = []
    answers: list[tuple[int, Any]] = [
        (202, {}),
        (202, {}),
        (201, {"login": "77", "password": "p", "serverName": "S-2"}),
    ]

    def post(_body: Any, transaction: str) -> tuple[int, Any]:
        seen.append(transaction)
        return answers.pop(0)

    monkeypatch.setattr(opener, "_post", post)
    monkeypatch.setattr(do, "_sleep", lambda _s: None)
    ask = {"name": "n", "email": "e", "phone": "p", "balance": 1, "leverage": 1}
    assert opener.open(**ask) == ("77", "p", "", "S-2")  # type: ignore[arg-type]
    assert len(seen) == 3 and len(set(seen)) == 1
    answers.append((201, {"message": "ok"}))
    with pytest.raises(RuntimeError):
        opener.open(**ask)  # type: ignore[arg-type]


def test_every_route_needs_a_login() -> None:
    for route in router.router.routes:
        names = {d.call.__qualname__ for d in route.dependant.dependencies}  # type: ignore[attr-defined]
        assert "get_current_user" in names
