"""Disconnecting an account frees its VPS terminal for the next customer."""

from __future__ import annotations

import threading
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID, uuid4

import pytest

from app.application.services import (
    admin_management as am,
    broker_connect_verification as bcv,
    customer_account_assignment as caa,
    entitlements,
)
from app.application.services.mt5_worker_api import Mt5WorkerApiFacade
from app.application.services.mt5_worker_control_plane import Mt5WorkerControlPlane
from services.mt5_worker_agent import auth_process, mt5_session
from services.mt5_worker_agent.local_supervisor import LocalWorkerSupervisor

pytestmark = [pytest.mark.unit]


@pytest.fixture
def line(monkeypatch: pytest.MonkeyPatch) -> list[tuple[UUID, UUID]]:
    """(user, account) in waiting order."""
    rows: list[tuple[UUID, UUID]] = []
    real = caa.next_unassigned_account

    def picked(
        *, taken_account_ids: Any, fetch: Any = None, taken_user_ids: Any = None
    ):
        _ = fetch
        return real(
            taken_account_ids=taken_account_ids,
            taken_user_ids=taken_user_ids,
            fetch=lambda *_a: [{"user_id": u, "id": a} for u, a in rows],
        )

    monkeypatch.setattr(caa, "next_unassigned_account", picked)
    monkeypatch.setattr(caa, "finished_accounts", lambda _ids: [])
    return rows


def _api() -> Mt5WorkerApiFacade:
    return Mt5WorkerApiFacade(plane=Mt5WorkerControlPlane(service_token="t" * 40))


def test_fifth_customer_waits_then_takes_the_freed_slot(
    line: list[tuple[UUID, UUID]],
) -> None:
    line += [(uuid4(), uuid4()) for _ in range(5)]
    api = _api()
    slots = [f"demo-{c}" for c in "abcd"]
    ids = {s: api.register(host_code="h", slot_id=s)["worker_id"] for s in slots}
    before = api.slot_map(host_code="h")
    assert before["slots"] == ids
    assert before["waiting"] is False  # someone waits, but no slot is free

    second_account = line[1][1]
    assert api.release_account(second_account) is True
    del line[1]  # disconnected: no longer in line
    after = api.slot_map(host_code="h")["slots"]
    assert "demo-b" not in after and len(after) == 3

    taken = api.register(host_code="h", slot_id="demo-b")
    assert taken["broker_account_id"] == str(line[3][1])  # the fifth customer
    assert {k: v for k, v in ids.items() if k != "demo-b"} == {
        k: v for k, v in api.slot_map(host_code="h")["slots"].items() if k != "demo-b"
    }
    assert api.release_account(second_account) is False


def test_late_login_result_never_reaches_the_next_customer(
    line: list[tuple[UUID, UUID]], monkeypatch: pytest.MonkeyPatch
) -> None:
    line += [(uuid4(), uuid4()), (uuid4(), uuid4())]
    api = _api()
    old = api.register(host_code="h", slot_id="demo-a")["worker_id"]
    api.release_account(line.pop(0)[1])
    api.register(host_code="h", slot_id="demo-a")
    marks: list[Any] = []
    monkeypatch.setattr(bcv, "mark", lambda *a, **k: marks.append((a, k)))
    out = api.report_verification(
        {
            "ok": True,
            "trade_allowed": True,
            "broker_slug": "exness",
            "host_code": "h",
            "slot_id": "demo-a",
            "worker_id": old,
            "login": "1",
            "server": "X-Demo",
        }
    )
    assert out["outdated"] is True and out["worker_ready_applied"] is False
    assert marks == []


def test_finished_accounts(monkeypatch: pytest.MonkeyPatch) -> None:
    ids = [str(uuid4()) for _ in range(4)]
    status = ["inactive", "active", "active", "active"]
    verified = ["connected", "connected", "connected", "verifying"]
    users = [uuid4() for _ in ids]
    rows = [
        {
            "id": i,
            "user_id": u,
            "status": s,
            "environment": "demo",
            "verification": v,
        }
        for i, u, s, v in zip(ids, users, status, verified, strict=True)
    ]
    reasons = {users[1]: "SUBSCRIPTION_INACTIVE", users[2]: "SUBSCRIPTION_UNVERIFIED"}
    monkeypatch.setattr(
        entitlements,
        "check_trading_entitlement",
        lambda *, user_id, environment: SimpleNamespace(  # noqa: ARG005
            allowed=False, reason=reasons[user_id]
        ),
    )
    # Disconnected, and plan ended. A failed billing read never frees a slot.
    assert caa.finished_accounts(set(ids), fetch=lambda *_a: rows) == [
        (ids[0], False),
        (ids[1], True),
    ]


def test_waiting_positions_and_status_names() -> None:
    def row(i: int, **kw: Any) -> dict[str, Any]:
        return {
            "id": i,
            "status": "active",
            "assignment": "pending_terminal",
            "role": "trader",
            "submitted_at": f"2026-12-31T0{i}:00:00+00:00",
            **kw,
        }

    rows = [row(3), row(1, slot_id="demo-a"), row(2), row(4, status="inactive")]
    assert am._waiting_positions(rows) == {"2": 1, "3": 2}
    assert am._shown_status("inactive") == "disabled"


@pytest.mark.parametrize(
    ("on_terminal", "status", "state", "waiting"),
    [
        (False, "active", "verifying", True),
        (True, "active", "verifying", False),
        (False, "inactive", "disconnected", False),
    ],
)
def test_customer_only_sees_waiting(
    on_terminal: bool, status: str, state: str, waiting: bool
) -> None:
    row = {
        "id": uuid4(),
        "status": status,
        "environment": "demo",
        "external_account_id": "1234567",
        "server": "Exness-MT5Trial2",
        "metadata": {"verification": "verifying"},
        "slug": "exness",
        "name": "Exness",
        "on_terminal": on_terminal,
        "n": 1,
    }
    out = bcv.status_for_user(uuid4(), fetch=lambda *_a: [row])
    assert (out["state"], out["waiting"]) == (state, waiting)
    assert "slot" not in str(out).lower() and "full" not in str(out).lower()


class _Rail:
    def __init__(self) -> None:
        self.ids = {"a": "w1", "b": "w2"}
        self.waiting = False
        self.registered: list[str] = []

    def slot_map(self, *, host_code: str, **_wait: Any) -> dict[str, Any]:
        _ = host_code
        return {"ok": True, "slots": dict(self.ids), "waiting": self.waiting}

    def register_worker(self, *, host_code: str, slot_id: str) -> dict[str, Any]:
        _ = host_code
        self.registered.append(slot_id)
        self.ids.setdefault(slot_id, "w9")
        return {"ok": True, "worker_id": self.ids[slot_id]}


def _sup(rail: _Rail) -> LocalWorkerSupervisor:
    sup = LocalWorkerSupervisor(slot_ids=["a", "b"], railway=rail)  # type: ignore[arg-type]
    for slot_id, st in sup.states.items():
        st.worker_id, st.ready = rail.ids[slot_id], True
    return sup


def test_worker_swaps_only_the_disconnected_slot(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    rail = _Rail()
    sup = _sup(rail)
    exe = tmp_path / "terminal64.exe"
    exe.write_bytes(b"x")
    closed: list[Path] = []
    monkeypatch.setattr(sup, "terminal_exe_for", lambda _s: str(exe))
    monkeypatch.setattr(mt5_session, "kill_slot_terminals", closed.append)
    monkeypatch.setattr(mt5_session, "clear_portable_saved_login", closed.append)
    assert sup.changed_slots() is None

    del rail.ids["b"]
    changed = sup.changed_slots()
    assert changed == {"b"}
    sup.refresh_registrations(changed=changed)
    assert rail.registered == ["b"] and closed == [exe, exe]
    assert sup.states["a"].ready and not sup.states["b"].ready
    assert sup.states["b"].worker_id == "w9"


def test_unreachable_api_changes_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    rail = _Rail()
    sup = _sup(rail)
    monkeypatch.setattr(rail, "slot_map", lambda **_k: {"ok": False, "status": 502})
    assert sup.changed_slots() is None


def _echo_child(conn: Any) -> None:
    got = conn.recv()
    conn.send({"ok": True, "trade_allowed": True, "login": got["login"]})


def _stuck_child(conn: Any) -> None:
    conn.recv()
    time.sleep(60)


def test_login_runs_in_its_own_process() -> None:
    out = auth_process.run_login(cancel=threading.Event(), target=_echo_child, login=7)
    assert out.ok and out.login == 7


def test_stuck_login_stops_when_the_account_is_disconnected() -> None:
    cancel = threading.Event()
    threading.Timer(1.0, cancel.set).start()
    start = time.monotonic()
    out = auth_process.run_login(cancel=cancel, target=_stuck_child, login=7)
    assert out.error == auth_process.CANCELLED and not out.ok
    assert time.monotonic() - start < 20


def test_the_same_account_sent_again_is_logged_in_anew(
    line: list[tuple[UUID, UUID]], monkeypatch: pytest.MonkeyPatch
) -> None:
    line += [(uuid4(), uuid4()), (uuid4(), uuid4())]
    api = _api()
    first = api.register(host_code="h", slot_id="demo-a")["worker_id"]
    other = api.register(host_code="h", slot_id="demo-b")["worker_id"]
    assert api.release_user(line[0][0]) is True
    assert api.slot_map(host_code="h")["slots"] == {"demo-b": other}
    again = api.register(host_code="h", slot_id="demo-a")
    assert again["worker_id"] != first
    assert again["broker_account_id"] == str(line[0][1])
    assert api.release_user(uuid4()) is False

    # Net: logged in here, yet the customer's page still says "verifying".
    monkeypatch.setattr(caa, "accounts_awaiting_answer", lambda ids: sorted(ids))
    api.sweep_soon()
    assert set(api.slot_map(host_code="h")["slots"]) == {"demo-a", "demo-b"}
    from dataclasses import replace

    from app.domain.multi_account.worker_lifecycle import WorkerLifecycleState

    prov = api.plane.provisioner
    assert prov is not None
    worker = prov.get(UUID(other))
    assert worker is not None
    prov.save(replace(worker, lifecycle=WorkerLifecycleState.READY))
    api.sweep_soon()
    assert set(api.slot_map(host_code="h")["slots"]) == {"demo-a"}


def test_accounts_awaiting_answer() -> None:
    assert caa.accounts_awaiting_answer(set()) == []
    assert caa.accounts_awaiting_answer({"x"}, fetch=lambda *_a: [{"id": "x"}]) == ["x"]

    def broken(*_a: Any) -> Any:
        raise RuntimeError("db")

    assert caa.accounts_awaiting_answer({"x"}, fetch=broken) == []
