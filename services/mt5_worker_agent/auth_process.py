"""Run one customer's MT5 login in its own process.

The ``MetaTrader5`` package holds a single terminal connection per process.
Logging in slot B while an order for slot A was being sent from the same process
could move that connection, so a login never shares a process with orders. A
separate process can also be stopped at once when the account is disconnected,
and two customers can log in at the same time.

The password travels through the process pipe only: never on a command line, in
an environment variable, on disk or in a log.
"""

from __future__ import annotations

import logging
import multiprocessing
import threading
import time
from collections.abc import Callable
from dataclasses import asdict
from typing import Any

from services.mt5_worker_agent.mt5_session import Mt5VerifyResult

logger = logging.getLogger("quantforg.mt5_worker_agent.auth_process")

CANCELLED = "cancelled:slot_released"
UNREACHED = "broker_unreached"
# The longest honest login (first compile + both start modes) is ~10 minutes.
MAX_SECONDS = 900.0


def _child(conn: Any) -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    from services.mt5_worker_agent.mt5_session import authenticate_and_verify

    try:
        conn.send(asdict(authenticate_and_verify(**conn.recv())))
    except Exception as exc:
        conn.send({"ok": False, "trade_allowed": False, "error": type(exc).__name__})
    finally:
        conn.close()


def run_login(
    *,
    cancel: threading.Event,
    max_seconds: float = MAX_SECONDS,
    unreached: Callable[[], bool] | None = None,
    target: Callable[[Any], None] = _child,
    **login: Any,
) -> Mt5VerifyResult:
    """Log in; returns early with ``CANCELLED`` when the slot is released.

    ``unreached`` is asked while waiting; True ends the attempt (``UNREACHED``).
    """
    if cancel.is_set():
        return Mt5VerifyResult(ok=False, trade_allowed=False, error=CANCELLED)
    ctx = multiprocessing.get_context("spawn")
    ours, theirs = ctx.Pipe()
    proc = ctx.Process(target=target, args=(theirs,), daemon=True)
    proc.start()
    theirs.close()
    try:
        ours.send(login)
        deadline = time.monotonic() + max_seconds
        while not ours.poll(0.5):
            if cancel.is_set():
                return Mt5VerifyResult(ok=False, trade_allowed=False, error=CANCELLED)
            if unreached is not None and unreached() and not ours.poll(0):
                return Mt5VerifyResult(ok=False, trade_allowed=False, error=UNREACHED)
            if time.monotonic() > deadline:
                logger.warning("mt5_login_process_timeout")
                return Mt5VerifyResult(
                    ok=False,
                    trade_allowed=False,
                    error="initialize_failed:(-10005, 'login process timeout')",
                )
        return Mt5VerifyResult(**ours.recv())
    except (EOFError, OSError):
        return Mt5VerifyResult(
            ok=False,
            trade_allowed=False,
            error="initialize_failed:(-10005, 'login process ended')",
        )
    finally:
        ours.close()
        if proc.is_alive():
            proc.terminate()
        proc.join(10)
