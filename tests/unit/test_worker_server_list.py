"""Slot terminals get a server list that knows the customer's broker."""

from __future__ import annotations

from pathlib import Path

import pytest

from services.mt5_worker_agent import server_list as sl

pytestmark = [pytest.mark.unit]


@pytest.fixture
def host(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> tuple[Path, Path, Path]:
    small, big = tmp_path / "small.dat", tmp_path / "big.dat"
    small.write_bytes(b"a" * 10)
    big.write_bytes(b"b" * 99)
    exe = tmp_path / "slot" / "terminal64.exe"
    (exe.parent / "Config").mkdir(parents=True)
    exe.write_bytes(b"x")
    monkeypatch.setenv("QF_MT5_SLOT_ROOT", str(tmp_path / "slots"))
    monkeypatch.setattr(sl, "_host_lists", lambda: [small, big, tmp_path / "none.dat"])
    return exe, small, big


def _installed(exe: Path) -> bytes:
    return (exe.parent / "Config" / "servers.dat").read_bytes()


def test_largest_first_then_the_next_after_a_failure(
    host: tuple[Path, Path, Path],
) -> None:
    exe, small, big = host
    assert sl.seed(exe, "Exness-MT5Trial2") == str(big)
    assert _installed(exe) == big.read_bytes()
    sl.record_result(exe, "Exness-MT5Trial2", reached=False)
    assert sl.seed(exe, "Exness-MT5Trial2") == str(small)
    # Another broker starts from the best list again.
    assert sl.seed(exe, "Deriv-Demo") == str(big)


def test_list_that_reached_the_broker_is_used_first(
    host: tuple[Path, Path, Path],
) -> None:
    exe, small, _big = host
    sl.seed(exe, "X-Demo")
    sl.record_result(exe, "X-Demo", reached=False)
    sl.seed(exe, "X-Demo")
    sl.record_result(exe, "X-Demo", reached=True)
    assert sl.candidates("x-demo")[0].read_bytes() == small.read_bytes()


def test_no_list_changes_nothing(
    host: tuple[Path, Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    exe, _s, _b = host
    monkeypatch.setattr(sl, "_host_lists", list)
    assert sl.seed(exe, "X-Demo") == ""
    assert not (exe.parent / "Config" / "servers.dat").exists()


def test_prepared_list_comes_before_larger_ones(
    host: tuple[Path, Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    _exe, small, big = host
    monkeypatch.setattr(sl, "_prepared_list", lambda: small)
    assert sl.candidates("Exness-MT5Trial2") == [small, big]


def test_password_not_blamed_when_the_broker_never_answered(
    host: tuple[Path, Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.application.services.broker_connect_verification import classify_failure
    from services.mt5_worker_agent import mt5_session as ms

    exe, _s, _b = host
    refused = (-6, "Terminal: Authorization failed")
    monkeypatch.setattr(ms, "journal_auth_state", lambda *_a: "unknown")
    monkeypatch.setattr(ms, "close_slot_terminals", lambda _p: None)
    sl.seed(exe, "X-Demo")
    first = ms._not_reached(exe, 1, "X-Demo", ("", 0), refused)
    assert "broker not reached" in first
    # Two lists on this host: after the last one MT5's own answer stands.
    sl.seed(exe, "X-Demo")
    assert ms._not_reached(exe, 1, "X-Demo", ("", 0), refused) == ""
    # The broker answered: a real rejection is passed on at once.
    monkeypatch.setattr(ms, "journal_auth_state", lambda *_a: "rejected")
    assert ms._not_reached(exe, 1, "Y-Demo", ("", 0), refused) == ""
    assert classify_failure(first) is None


def test_brokers_own_list_comes_first(
    host: tuple[Path, Path, Path], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _exe, _small, big = host
    (tmp_path / "lists").mkdir()
    own = {n: tmp_path / "lists" / f"{n}.dat" for n in ("exness", "ic-markets")}
    for n, p in own.items():
        p.write_bytes(n.encode())
    monkeypatch.setattr(sl, "_host_lists", lambda: [big, *own.values()])
    assert sl.candidates("Exness-MT5Trial2")[0] == own["exness"]
    assert sl.candidates("ICMarketsSC-MT5-3")[0] == own["ic-markets"]
    assert sl.candidates("Deriv-Demo") == [big]


def test_new_brokers_list_is_used_at_once_after_failures(
    host: tuple[Path, Path, Path], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    exe, small, big = host
    server = "Exness-MT5Trial2"
    for used in (big, small):
        assert sl.seed(exe, server) == str(used)
        # MT5 rewrites its list while running; that must not hide the failure.
        (exe.parent / "Config" / "servers.dat").write_bytes(b"rewritten")
        sl.record_result(exe, server, reached=False)
    (tmp_path / "lists").mkdir()
    own = tmp_path / "lists" / "exness.dat"
    own.write_bytes(b"own")
    monkeypatch.setattr(sl, "_host_lists", lambda: [small, big, own])
    assert sl.seed(exe, server) == str(own)
    sl.record_result(exe, server, reached=False)
    assert sl.seed(exe, server) == str(own)  # all failed: best one again


def test_quick_rejection_is_read_after_the_terminal_closed(
    host: tuple[Path, Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    from services.mt5_worker_agent import mt5_session as ms

    exe, _s, big = host
    state = ["unknown"]
    monkeypatch.setattr(ms, "journal_auth_state", lambda *_a: state[0])
    monkeypatch.setattr(
        ms, "close_slot_terminals", lambda _p: state.__setitem__(0, "rejected")
    )
    sl.seed(exe, "X-Demo")
    refused = (-6, "Terminal: Authorization failed")
    # The broker did answer: its rejection is passed on, the list is kept.
    assert ms._not_reached(exe, 1, "X-Demo", ("", 0), refused) == ""
    assert sl.candidates("X-Demo")[0].read_bytes() == big.read_bytes()
