"""The customer's balance: read safely, sent once, stored for that account only."""

from __future__ import annotations

import threading
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import uuid4

import pytest

from app.application.services import mt5_worker_api
from app.infrastructure.persistence import direct_postgres
from services.mt5_worker_agent import account_watch, local_supervisor as ls, mt5_session

pytestmark = [pytest.mark.unit]


def _child_ok(conn: Any) -> None:
    conn.recv()
    conn.send({"login": "7", "balance": "10"})


def _child_stuck(conn: Any) -> None:
    conn.recv()
    time.sleep(30)


def test_reads_only_an_open_terminal_and_stops_on_release(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    exe = Path("terminal64.exe")
    cancel = threading.Event()
    monkeypatch.setattr(mt5_session, "terminal_titles", lambda _p: [])
    assert account_watch.read_account(exe, cancel=cancel, target=_child_ok) == {}
    monkeypatch.setattr(mt5_session, "terminal_titles", lambda _p: ["MT5"])
    got = account_watch.read_account(exe, cancel=cancel, target=_child_ok)
    assert got["balance"] == "10"
    threading.Timer(0.3, cancel.set).start()
    start = time.monotonic()
    assert account_watch.read_account(exe, cancel=cancel, target=_child_stuck) == {}
    assert time.monotonic() - start < 10


def test_account_view() -> None:
    info = SimpleNamespace(login=7, balance=10.5, equity=11.0, currency="USD")
    mt5 = SimpleNamespace(account_info=lambda: info, positions_total=lambda: 1)
    out = account_watch.account_view(mt5)
    assert out["equity"] == "11.0" and out["open_positions"] == "1"
    assert account_watch.account_view(SimpleNamespace(account_info=lambda: None)) == {}


def test_balance_goes_out_once_and_only_for_the_verified_login() -> None:
    take = ls.LocalWorkerSupervisor._take_account
    st = ls.SlotRuntimeState(slot_id="a", ready=True, verified_login="7")
    st.account = {"login": "7", "balance": "10"}
    assert take(st)["balance"] == "10"
    assert take(st) == {}
    st.account = {"login": "8", "balance": "99"}
    assert take(st) == {}


def test_balance_is_stored_for_the_matching_login_only(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[Any, ...]] = []
    monkeypatch.setattr(direct_postgres, "execute", lambda *a: calls.append(a) or "")
    account = uuid4()
    mt5_worker_api._persist_verified_balance(account, {"balance": "1"})
    assert calls == []  # no login, no write
    mt5_worker_api._persist_verified_balance(
        account, {"login": "7", "balance": "1", "password": "x"}
    )
    sql, acc, values, login = calls[0]
    assert "external_account_id = $3" in sql and login == "7" and acc == str(account)
    assert "synced_at" in values and "password" not in values
