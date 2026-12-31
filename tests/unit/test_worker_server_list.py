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
    monkeypatch.setattr(sl, "_attempts", {})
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
