# ruff: noqa: E501
from __future__ import annotations

import asyncio
import json
from collections import namedtuple
from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.application.services import (
    broker_sync as bs,
    qf_connect as qc,
)
from app.presentation.dependencies.auth import get_current_user
from app.presentation.routers import connect as router_mod
from services.mt5_reader_agent import reader

TOKEN = "r" * 40
USER = SimpleNamespace(id=uuid4(), role="trader", email="t@example.com")

Deal = namedtuple(
    "Deal",
    "ticket time time_msc type entry position_id symbol volume price commission fee swap profit",
)
Info = namedtuple(
    "Info", "login trade_mode balance equity margin profit currency server company"
)
Pos = namedtuple("Pos", "ticket time type volume price_open sl tp profit symbol")


class FakeMT5:
    def __init__(self, ok: bool = True, code: int = -6) -> None:
        self.ok, self.code, self.logins = ok, code, []

    def login(self, login: int, password: str, server: str, timeout: int) -> bool:
        self.logins.append((login, password, server))
        return self.ok

    def last_error(self) -> tuple[int, str]:
        return (self.code, "x")

    def account_info(self) -> Info:
        return Info(
            123456, 0, 1300.0, 1310.0, 20.0, 10.0, "USD", "Exness-MT5Trial9", "Exness"
        )

    def positions_get(self) -> list[Pos]:
        return [Pos(88, 1766484000, 1, 1.0, 1.1, 1.11, 0.0, 10.0, "EURUSD")]

    def history_deals_get(self, start: datetime, end: datetime) -> list[Deal]:
        return [
            Deal(1, 1764547200, 0, 2, 0, 0, "", 0, 0, 0, 0, 0, 1000),
            Deal(
                2,
                1766390400,
                1766390400000,
                0,
                0,
                77,
                "XAUUSD",
                0.2,
                4000,
                -1.4,
                0,
                0,
                0,
            ),
            Deal(
                3,
                1766397600,
                1766397600000,
                1,
                1,
                77,
                "XAUUSD",
                0.2,
                4015,
                -1.4,
                0,
                -0.5,
                300,
            ),
        ]


@pytest.fixture(autouse=True)
def _env(monkeypatch: pytest.MonkeyPatch) -> None:
    qc.reset_for_tests()
    bs._LAST_LINK.clear()
    monkeypatch.setenv("QF_READER_TOKEN", TOKEN)
    monkeypatch.delenv("METAAPI_TOKEN", raising=False)
    bs.READER_SEEN["at"] = datetime.now(UTC).isoformat()


def test_free_reader_end_to_end() -> None:
    assert bs.provider() == "self"
    acc = asyncio.run(
        bs.link(
            "u1",
            label="",
            login="123456",
            password="inv-secret",
            server="Exness-MT5Trial9",
        )
    )
    raw = qc._raw_account(acc["id"])
    assert (
        raw is not None and raw["secret_enc"] and "inv-secret" not in raw["secret_enc"]
    )
    assert bs.decrypt_secret(raw["secret_enc"]) == "inv-secret"
    jobs = bs.reader_jobs()
    assert len(jobs) == 1 and "inv-secret" not in str(jobs)
    job = jobs[0]
    assert reader.unseal(job["sealed"], TOKEN)["password"] == "inv-secret"
    mt5 = FakeMT5()
    report = reader.read_account(mt5, job, "inv-secret")
    assert mt5.logins == [(123456, "inv-secret", "Exness-MT5Trial9")]
    assert (
        bs.apply_reader_report(report, now=datetime(2026, 12, 23, 12, tzinfo=UTC))
        == "ok"
    )
    a = qc.get_account("u1", acc["id"])
    assert (
        a is not None
        and a["balance"] == 1300
        and a["trade_mode"] == "demo"
        and a["sync_status"] == "ok"
    )
    assert a["positions"][0]["side"] == "sell" and "secret" not in str(a)
    trades = qc.list_trades("u1", days=3650)
    assert len(trades) == 1 and trades[0]["side"] == "buy" and trades[0]["net"] == 296.7
    assert (
        bs.reader_jobs(now=datetime(2026, 12, 23, 12, 0, 30, tzinfo=UTC)) == []
    )  # just synced


def test_wrong_password_stops_retries() -> None:
    acc = asyncio.run(
        bs.link("u2", label="", login="555555", password="badpass1", server="S-Demo")
    )
    job = bs.reader_jobs()[0]
    report = reader.read_account(FakeMT5(ok=False, code=-6), job, "badpass1")
    assert report == {"account_id": acc["id"], "ok": False, "error": "auth"}
    assert bs.apply_reader_report(report) == "auth_failed"
    assert qc.get_account("u2", acc["id"])["sync_status"] == "auth_failed"
    assert bs.reader_jobs() == []


def test_reader_routes_need_token() -> None:
    app = FastAPI()
    app.include_router(router_mod.router)
    app.dependency_overrides[get_current_user] = lambda: USER
    c = TestClient(app)
    st = c.get("/connect/direct/status").json()
    assert (
        st["available"]
        and st["provider"] == "self"
        and st["max_accounts"] == bs.MAX_DIRECT_SELF
    )
    assert (
        c.post(
            "/connect/direct",
            json={
                "login": "123456",
                "password": "inv-secret",
                "server": "Exness-MT5Trial9",
            },
        ).status_code
        == 200
    )
    assert c.get("/connect/reader/jobs").status_code == 401
    assert (
        c.get("/connect/reader/jobs", headers={"X-QF-Reader": "nope" * 10}).status_code
        == 401
    )
    jobs = c.get("/connect/reader/jobs", headers={"X-QF-Reader": TOKEN}).json()["jobs"]
    assert len(jobs) == 1
    rep = reader.read_account(FakeMT5(), jobs[0], "inv-secret")
    import json

    r = c.post(
        "/connect/reader/report",
        headers={"X-QF-Reader": TOKEN},
        content=json.dumps(rep, default=str),
    )
    assert r.json() == {"status": "ok"}
    assert (
        c.post(
            "/connect/reader/report",
            headers={"X-QF-Reader": TOKEN},
            content=b'{"account_id":"x","ok":true}',
        ).status_code
        == 404
    )


def _broker_row(**over: object) -> dict[str, object]:
    qc.reset_for_tests()
    acc = qc.create_account(str(USER.id), "JustMarkets", "direct")["account"]
    row = qc._ACCOUNTS[acc["id"]]
    row.update(
        source="broker",
        login="123456",
        server="Exness-MT5Trial9",
        provider_region="self",
        provider_ref=str(uuid4()),
        sync_status="connecting",
        **over,
    )
    return row


def test_a_broker_page_account_is_read_with_the_vault_password(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.application.services import worker_credential_vault as vault

    monkeypatch.setenv("QF_READER_TOKEN", TOKEN)
    row = _broker_row()
    monkeypatch.setattr(qc, "reader_due", lambda _n, **_k: [dict(row)])
    asked: list[dict[str, object]] = []

    def load(**kw: object) -> vault.VaultCredential:
        asked.append(kw)
        return vault.VaultCredential("123456", "S", "demo", "pw-main")

    monkeypatch.setattr(vault, "load_vault_credential", load)
    job = bs.reader_jobs()[0]
    assert "pw-main" not in str(job)
    assert reader.unseal(job["sealed"], TOKEN)["password"] == "pw-main"
    assert str(asked[0]["user_id"]) == str(USER.id)
    report = reader.read_account(FakeMT5(), job, "pw-main")
    assert bs.apply_reader_report(report) == "ok"
    assert qc.list_trades(str(USER.id), days=3650)

    # Another login in the vault, or none: nothing is sent to the reader.
    monkeypatch.setattr(
        vault,
        "load_vault_credential",
        lambda **_k: vault.VaultCredential("999", "S", "demo", "x"),
    )
    assert bs.reader_jobs() == []
    monkeypatch.setattr(vault, "load_vault_credential", lambda **_k: None)
    assert bs.reader_jobs() == []


def test_a_report_about_another_account_is_not_stored() -> None:
    row = _broker_row()
    report = {
        "account_id": row["id"],
        "ok": True,
        "account": {"login": 777, "balance": 5, "equity": 5},
        "deals": [],
    }
    assert bs.apply_reader_report(report) == "error"
    assert qc._ACCOUNTS[str(row["id"])].get("balance") is None


def test_the_robots_own_terminal_fills_the_journal() -> None:
    from types import SimpleNamespace as NS

    from services.mt5_worker_agent import account_watch

    row = _broker_row()
    info = NS(login=123456, balance=110.0, equity=112.0, trade_mode=0, currency="USD")
    when = int(datetime.now(UTC).timestamp()) - 7200
    base = {"position_id": 5, "symbol": "XAUUSD", "volume": 0.01, "swap": 0, "fee": 0}
    deals = [
        NS(ticket=1, time=when, type=0, entry=0, price=2600.0, profit=0.0, **base),
        NS(ticket=2, time=when + 60, type=1, entry=1, price=2610.0, profit=10, **base),
    ]
    mt5 = NS(
        account_info=lambda: info,
        positions_get=lambda: None,
        history_deals_get=lambda _a, _b: deals,
    )
    report = json.loads(json.dumps(account_watch.journal_view(mt5)))
    assert "password" not in str(report)
    out = bs.apply_slot_journal(str(row["provider_ref"]), report)
    assert out == {"ok": True, "status": "ok"}
    trades = qc.list_trades(str(USER.id), days=30)
    assert len(trades) == 1 and trades[0]["net"] == 10
    assert qc._ACCOUNTS[str(row["id"])]["balance"] == 110.0
    # The same history again adds nothing; an unknown account stores nothing.
    bs.apply_slot_journal(str(row["provider_ref"]), report)
    assert len(qc.list_trades(str(USER.id), days=30)) == 1
    assert bs.apply_slot_journal("nobody", report)["error"] == "not_linked"
    # MT5 could not read the history: that is not "no trades".
    mt5.history_deals_get = lambda _a, _b: None
    assert "deals" not in account_watch.journal_view(mt5)
