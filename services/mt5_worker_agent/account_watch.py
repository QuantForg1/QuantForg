"""Read a logged-in slot's balance and trades about once a minute, for its owner.

The trade history fills the owner's journal: the slot is already logged in, so
no second login with the customer's password is needed.

Read-only, and in its own process: the MT5 package holds one connection per
process, and reading slot A must never move the connection an order uses.
"""

from __future__ import annotations

import logging
import multiprocessing
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from services.mt5_worker_agent import mt5_session

logger = logging.getLogger("quantforg.mt5_worker_agent.account_watch")

READ_EVERY_SECONDS = 60.0
_MAX_SECONDS = 25.0
HISTORY_DAYS = 365
MAX_DEALS = 20_000
_ACCOUNT = [
    "login",
    "server",
    "company",
    "currency",
    "trade_mode",
    "balance",
    "equity",
    "margin",
    "profit",
]
_POSITION = [
    "ticket",
    "symbol",
    "type",
    "volume",
    "price_open",
    "sl",
    "tp",
    "profit",
    "time",
]
_DEAL = [
    "ticket",
    "time",
    "time_msc",
    "type",
    "entry",
    "position_id",
    "symbol",
    "volume",
    "price",
    "profit",
    "commission",
    "swap",
    "fee",
]


def account_view(mt5: Any) -> dict[str, str]:
    """What the owner may see of their own account. Empty when unavailable."""
    info = mt5.account_info()
    if info is None:
        return {}
    positions = mt5.positions_total()
    return {
        "login": str(info.login),
        "balance": str(info.balance),
        "equity": str(info.equity),
        "currency": str(info.currency or ""),
        "open_positions": str(int(positions or 0)),
        "synced_at": datetime.now(UTC).isoformat(),
    }


def _pick(item: Any, names: list[str]) -> dict[str, Any]:
    return {n: getattr(item, n, None) for n in names}


def journal_view(mt5: Any, *, now: datetime | None = None) -> dict[str, Any]:
    """Open positions and closed deals. Reading only; empty when unavailable."""
    info = mt5.account_info()
    if info is None:
        return {}
    now = now or datetime.now(UTC)
    deals = mt5.history_deals_get(
        now - timedelta(days=HISTORY_DAYS), now + timedelta(days=1)
    )
    out: dict[str, Any] = {
        "account": _pick(info, _ACCOUNT),
        "positions": [_pick(p, _POSITION) for p in mt5.positions_get() or ()],
    }
    if deals is not None:  # None means MT5 could not read it, not "no trades"
        out["deals"] = [_pick(d, _DEAL) for d in list(deals)[-MAX_DEALS:]]
    return out


def _child(conn: Any) -> None:  # pragma: no cover - needs MT5
    out: dict[str, Any] = {}
    try:
        if mt5_session.initialize_portable(conn.recv()):
            mt5 = mt5_session._import_mt5()
            out = dict(account_view(mt5))
            if out:
                out["journal"] = journal_view(mt5)
    except Exception as exc:
        logger.warning("account_read_failed error=%s", type(exc).__name__)
    finally:
        conn.send(out)
        conn.close()


def read_account(
    exe: Path,
    *,
    cancel: threading.Event,
    max_seconds: float = _MAX_SECONDS,
    target: Callable[[Any], None] = _child,
) -> dict[str, Any]:
    """Balance, plus "journal". Empty when the terminal is closed, busy, or the slot was released."""
    # Attaching to a closed terminal would start it: only read an open one.
    if cancel.is_set() or not mt5_session.terminal_titles(exe):
        return {}
    ctx = multiprocessing.get_context("spawn")
    ours, theirs = ctx.Pipe()
    proc = ctx.Process(target=target, args=(theirs,), daemon=True)
    proc.start()
    theirs.close()
    try:
        ours.send(str(exe))
        deadline = time.monotonic() + max_seconds
        while not ours.poll(0.3):
            if cancel.is_set() or time.monotonic() > deadline:
                return {}
        return dict(ours.recv())
    except (EOFError, OSError):
        return {}
    finally:
        ours.close()
        if proc.is_alive():
            proc.terminate()
        proc.join(5)
