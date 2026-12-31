"""Find a server list that knows the customer's broker, in seconds.

A terminal whose server list does not contain the broker opens normally but
never connects, and the Python API only gives up after minutes. The window title
shows it at once: ``login - Broker-Demo - Netting - EURUSD,H1`` stays without the
broker's company name. A login that reaches its broker replaces that title
within a few seconds. So each list gets a short try, and the first list that
connects is used (and remembered for that server).
"""

from __future__ import annotations

import logging
import re
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from services.mt5_worker_agent import mt5_session, server_list
from services.mt5_worker_agent.auth_process import UNREACHED, run_login
from services.mt5_worker_agent.mt5_session import Mt5VerifyResult

logger = logging.getLogger("quantforg.mt5_worker_agent.broker_reach")

# A broker that is known answers in 2-5 s.
PATIENCE_SECONDS = 30.0
# Every list failed before: maybe the network was slow, so wait longer.
PATIENCE_AGAIN_SECONDS = 75.0
NOT_REACHED = "broker_not_reached:(-10005, 'timeout: server not known here')"

_CHART = re.compile(r"\[?[^\s,]+,(?:M|H|D|W|MN)\d*\]?")


def title_shows_no_broker(title: str, server: str) -> bool:
    """True for an account window that has no broker behind it (yet)."""
    marker = f" - {server.strip()} - Netting"
    if marker not in title:
        return False
    rest = title.split(marker, 1)[1].strip(" -")
    return not rest or _CHART.fullmatch(rest) is not None


class ReachWatch:
    """Callable for ``run_login``: True once the broker stayed silent too long."""

    def __init__(
        self,
        terminal_exe: Path | str,
        *,
        login: int,
        server: str,
        patience: float,
        poll_seconds: float = 4.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._exe = Path(terminal_exe)
        self._login = int(login)
        self._server = server
        self._patience = patience
        self._poll = poll_seconds
        self._clock = clock
        self._since = mt5_session.journal_mark(terminal_exe)
        self._silent_from: float | None = None
        self._next = 0.0

    def __call__(self) -> bool:
        now = self._clock()
        if now < self._next:
            return False
        titles = mt5_session.describe_terminal_windows(self._exe)
        now = self._clock()
        self._next = now + self._poll
        silent = any(title_shows_no_broker(t, self._server) for t in titles) and (
            mt5_session.journal_auth_state(self._exe, self._login, self._since)
            == "unknown"
        )
        if not silent:
            self._silent_from = None
            return False
        if self._silent_from is None:
            self._silent_from = now
        return now - self._silent_from >= self._patience


def login_with_server_lists(
    *,
    cancel: threading.Event,
    terminal_exe: Path | str,
    login: int,
    server: str,
    run: Callable[..., Mt5VerifyResult] = run_login,
    **secret: Any,
) -> Mt5VerifyResult:
    """One login attempt per server list, until the broker answers."""
    rounds = max(1, len(server_list.candidates(server)))
    for _ in range(rounds):
        first_time = server_list.has_untried(server)
        watch = ReachWatch(
            terminal_exe,
            login=login,
            server=server,
            patience=PATIENCE_SECONDS if first_time else PATIENCE_AGAIN_SECONDS,
        )
        result = run(
            cancel=cancel,
            unreached=watch,
            terminal_exe=terminal_exe,
            login=login,
            server=server,
            **secret,
        )
        if result.error == UNREACHED:
            server_list.record_result(terminal_exe, server, reached=False)
        elif "broker not reached" not in result.error:
            return result
        logger.info("broker_not_reached server=%s trying_next_list", server)
        if cancel.is_set() or not server_list.has_untried(server):
            break
    mt5_session.kill_slot_terminals(Path(terminal_exe))
    logger.warning("broker_not_reached server=%s no_list_left", server)
    return Mt5VerifyResult(ok=False, trade_allowed=False, error=NOT_REACHED)
