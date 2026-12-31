"""A terminal that does not know the broker is noticed in seconds, not minutes."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

import pytest

from services.mt5_worker_agent import broker_reach as br, mt5_session, server_list as sl
from services.mt5_worker_agent.auth_process import CANCELLED, UNREACHED, run_login
from services.mt5_worker_agent.mt5_session import Mt5VerifyResult

pytestmark = [pytest.mark.unit]
SERVER = "HFMarketsGlobal-Demo"


@pytest.mark.parametrize(
    ("title", "silent"),
    [
        ("*** - HFMarketsGlobal-Demo - Netting - EURUSD,H1", True),
        ("*** - HFMarketsGlobal-Demo - Netting - [EURUSD,H1]", True),
        ("*** - HFMarketsGlobal-Demo - Netting", True),
        ("*** - HFMarketsGlobal-Demo: Demo Account - Hedge - HF Markets Ltd", False),
        ("*** - HFMarketsGlobal-Demo - Netting - HF Markets Ltd - [EURUSD,H1]", False),
        ("*** - HFMarketsGlobal-Demo - Hedge - HF Markets Ltd", False),
        ("Login", False),
        ("*** - Exness-MT5Trial2 - Netting - EURUSD,H1", False),
    ],
)
def test_window_title_tells_whether_the_broker_answered(
    title: str, silent: bool
) -> None:
    assert br.title_shows_no_broker(title, SERVER) is silent


def _watch(monkeypatch: pytest.MonkeyPatch, titles: list[str], journal: str) -> Any:
    now = [0.0]
    monkeypatch.setattr(mt5_session, "describe_terminal_windows", lambda _p: titles)
    monkeypatch.setattr(mt5_session, "journal_auth_state", lambda *_a: journal)
    monkeypatch.setattr(mt5_session, "journal_mark", lambda _p: ("", 0))
    watch = br.ReachWatch(
        "t.exe", login=1, server=SERVER, patience=30, clock=lambda: now[0]
    )

    def at(second: float) -> bool:
        now[0] = second
        return watch()

    return at


def test_silent_broker_is_given_up_after_the_patience(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    at = _watch(monkeypatch, [f"*** - {SERVER} - Netting - EURUSD,H1"], "unknown")
    assert [at(s) for s in (5, 20, 34, 40)] == [False, False, False, True]


def test_broker_that_answered_is_never_given_up(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    at = _watch(monkeypatch, [f"*** - {SERVER} - Netting - EURUSD,H1"], "authorized")
    assert not any(at(s) for s in (5, 40, 400))


@pytest.fixture
def lists(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> tuple[Path, list[str]]:
    folder = tmp_path / "lists"
    folder.mkdir()
    for name, data in (("hfm", b"a"), ("hfmarketsglobal", b"bb"), ("xm", b"c")):
        (folder / f"{name}.dat").write_bytes(data)
    general = tmp_path / "general.dat"
    general.write_bytes(b"dddd")
    exe = tmp_path / "slot" / "terminal64.exe"
    (exe.parent / "Config").mkdir(parents=True)
    monkeypatch.setenv("QF_MT5_SLOT_ROOT", str(tmp_path / "slots"))
    monkeypatch.setattr(sl, "_host_lists", lambda: [general, *folder.glob("*.dat")])
    monkeypatch.setattr(mt5_session, "kill_slot_terminals", lambda _p: None)
    return exe, []


def _run(works_with: str, used: list[str]) -> Any:
    def run(**kw: Any) -> Mt5VerifyResult:
        used.append(Path(sl.seed(kw["terminal_exe"], kw["server"])).stem)
        if used[-1] != works_with:
            return Mt5VerifyResult(ok=False, trade_allowed=False, error=UNREACHED)
        sl.record_result(kw["terminal_exe"], kw["server"], reached=True)
        return Mt5VerifyResult(ok=True, trade_allowed=True)

    return run


def _login(exe: Path, run: Any) -> Mt5VerifyResult:
    return br.login_with_server_lists(
        cancel=threading.Event(), terminal_exe=exe, login=1, server=SERVER, run=run
    )


def test_all_lists_are_tried_in_one_login(lists: tuple[Path, list[str]]) -> None:
    exe, used = lists
    assert _login(exe, _run("general", used)).ok
    # The most specific own list first, another broker's list never.
    assert used == ["hfmarketsglobal", "hfm", "general"]


def test_unknown_broker_is_our_problem_not_the_password(
    lists: tuple[Path, list[str]],
) -> None:
    from app.application.services.broker_connect_verification import classify_failure

    exe, used = lists
    for _ in range(2):  # the second round starts over with every list
        used.clear()
        out = _login(exe, _run("none", used))
        assert out.error == br.NOT_REACHED and classify_failure(out.error) is None
        assert used == ["hfmarketsglobal", "hfm", "general"]


def test_a_real_answer_ends_the_login(lists: tuple[Path, list[str]]) -> None:
    exe, _used = lists
    for error in (CANCELLED, "initialize_failed:(-6, 'Authorization failed')"):
        calls: list[int] = []

        def run(error: str = error, calls: list[int] = calls, **_k: Any) -> Any:
            calls.append(1)
            return Mt5VerifyResult(ok=False, trade_allowed=False, error=error)

        assert _login(exe, run).error == error and len(calls) == 1


def _silent_child(conn: Any) -> None:
    import time

    conn.recv()
    time.sleep(60)


def test_run_login_stops_when_the_broker_is_not_reached() -> None:
    out = run_login(
        cancel=threading.Event(),
        unreached=lambda: True,
        target=_silent_child,
        login=7,
    )
    assert out.error == UNREACHED and not out.ok


def test_first_login_is_connecting_not_degraded() -> None:
    from app.application.services import robot_control_service as rc

    worker = {"broker_account_id": "a", "connected": False, "ready": False}
    acct = {"id": "a", "verification": "verifying"}
    for workers in ([worker], []):
        assert rc.connection_state(acct, workers=workers)["state"] == rc.CONNECTING
    later = {"id": "a", "verification": "connected"}
    assert rc.connection_state(later, workers=[worker])["state"] == rc.DEGRADED
    label = rc.robot_status(
        control_state=rc.RUNNING, connection={"state": rc.CONNECTING}, entitled=True
    )["label"]
    assert label == "Not trading · connecting to your broker"


def test_only_empty_slots_are_warmed_up_once(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from services.mt5_worker_agent import local_supervisor as ls

    class Rail:
        pass

    sup = ls.LocalWorkerSupervisor(
        host_code="h",
        slot_ids=["a", "b", "c"],
        railway=Rail(),  # type: ignore[arg-type]
    )
    warmed: list[str] = []
    for slot in sup.slot_ids:
        (tmp_path / slot).mkdir()
        (tmp_path / slot / "terminal64.exe").write_bytes(b"x")
    monkeypatch.setattr(
        sup, "terminal_exe_for", lambda s: str(tmp_path / s / "terminal64.exe")
    )

    def job(slot_id: str, exe: Path) -> None:
        warmed.append(slot_id)
        (exe.parent / ls._PREWARM_MARK).write_text("1", encoding="ascii")

    monkeypatch.setattr(sup, "_prewarm_job", job)
    sup.states["a"].last_error = "initialize_failed:(-6, 'x')"  # a customer's slot
    sup.states["b"].last_error = "no_assignment"
    sup.states["c"].last_error = "credential_material_unavailable"
    for _ in range(4):
        sup.prewarm_free_slots()
        if sup._prewarm is not None:
            sup._prewarm.join(5)
    assert warmed == ["b", "c"]


def test_brokers_own_refusal_is_final_at_once(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from app.application.services import broker_connect_verification as bcv

    exe = tmp_path / "terminal64.exe"
    monkeypatch.setattr(mt5_session, "assert_worker_terminal_path", lambda p: Path(p))
    monkeypatch.setattr(mt5_session, "clear_portable_saved_login", lambda _p: True)
    monkeypatch.setattr(mt5_session, "_import_mt5", lambda: None)
    monkeypatch.setattr(mt5_session, "journal_mark", lambda _p: ("", 0))
    monkeypatch.setattr(mt5_session, "journal_auth_state", lambda *_a: "rejected")
    monkeypatch.setattr(sl, "record_result", lambda *_a, **_k: None)
    monkeypatch.setattr(
        mt5_session,
        "initialize_with_ladder",
        lambda *_a, **_k: (False, (-6, "Terminal: Authorization failed")),
    )
    out = mt5_session.authenticate_and_verify(
        terminal_exe=exe, login=1, password="x", server=SERVER
    )
    verdict = bcv.classify_failure(out.error)
    assert verdict is not None and verdict[1] == "INVALID_CREDENTIALS"
    assert not bcv.is_auth_failure(out.error)
    # Without the broker's own line the first refusal is still tried again.
    assert bcv.is_auth_failure("initialize_failed:(-6, 'Authorization failed')")
