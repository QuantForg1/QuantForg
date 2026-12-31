"""Durable state of every managed trend trade, plus why trades were not taken.

Observability and recovery only: nothing here sends an order. Every write is
best effort, so a database outage never stops the management of a position.
"""

from __future__ import annotations

import json
import os
from collections import deque
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from threading import Lock
from typing import Any

from core.logging import get_logger

logger = get_logger(__name__)

OPENED = "OPENED"
PROTECTED = "INITIAL_PROTECTION_CONFIRMED"
MONITORING = "MONITORING"
BE_ELIGIBLE = "BREAK_EVEN_ELIGIBLE"
BE_ACTIVE = "BREAK_EVEN_ACTIVE"
TRAILING = "TRAILING_ACTIVE"
EXIT_PENDING = "EXIT_PENDING"
CLOSED = "CLOSED"
ERROR = "MANAGEMENT_ERROR"

_TABLES = ("trend_position_state", "trend_position_events", "trend_no_trade_reasons")
_CREATE = (
    """CREATE TABLE IF NOT EXISTS public.trend_position_state (
    signal_key TEXT PRIMARY KEY,
    ticket BIGINT,
    state TEXT NOT NULL,
    payload JSONB NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
)""",
    """CREATE TABLE IF NOT EXISTS public.trend_position_events (
    id BIGSERIAL PRIMARY KEY,
    signal_key TEXT NOT NULL,
    at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    event TEXT NOT NULL,
    detail TEXT
)""",
    """CREATE TABLE IF NOT EXISTS public.trend_no_trade_reasons (
    day DATE NOT NULL,
    kind TEXT NOT NULL,
    reason TEXT NOT NULL,
    n BIGINT NOT NULL DEFAULT 0,
    last_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (day, kind, reason)
)""",
)


_LOCKDOWN = """
DO $lock$
BEGIN
  EXECUTE 'ALTER TABLE public.@table ENABLE ROW LEVEL SECURITY';
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
    EXECUTE 'REVOKE ALL ON TABLE public.@table FROM anon';
  END IF;
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
    EXECUTE 'REVOKE ALL ON TABLE public.@table FROM authenticated';
  END IF;
END
$lock$;
"""


@dataclass
class PositionState:
    signal_key: str
    ticket: int = 0
    side: str = ""
    state: str = OPENED
    exit_plan: str = "classic"
    entry: str = ""
    initial_stop: str = ""
    current_stop: str = ""
    take_profit: str = ""
    price: str = ""
    profit_usd: str = ""
    swap_usd: str = ""
    spread: str = ""
    current_r: float = 0.0
    mfe_r: float = 0.0
    mae_r: float = 0.0
    best_price: str = ""
    breakeven_price: str = ""
    breakeven_active: bool = False
    trailing_active: bool = False
    trailing_method: str = ""
    atr: str = ""
    structure_level: str = ""
    requested_stop: str = ""
    requested_at: str = ""
    confirmed_stop: str = ""
    confirmed_at: str = ""
    failures: int = 0
    retry_at: str = ""
    close_retry_at: str = ""
    error: str = ""
    updated_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _from_payload(raw: Any) -> PositionState:
    data = json.loads(raw) if isinstance(raw, str) else dict(raw)
    known = PositionState.__dataclass_fields__
    return PositionState(**{k: v for k, v in data.items() if k in known})


class PositionStateStore:
    SAVE_EVERY = timedelta(minutes=5)
    FLUSH_EVERY = timedelta(minutes=5)

    def __init__(self, *, memory_only: bool | None = None) -> None:
        self._lock = Lock()
        self._states: dict[str, PositionState] = {}
        self._saved: dict[str, tuple[Any, datetime]] = {}
        self._events: deque[dict[str, Any]] = deque(maxlen=200)
        self._counts: dict[tuple[str, str, str], int] = {}
        self._unflushed: dict[tuple[str, str, str], int] = {}
        self._flushed_at = datetime.now(UTC)
        self._seen_signals: deque[str] = deque(maxlen=500)
        self._schema_ready = False
        if memory_only is None:
            memory_only = bool(os.environ.get("PYTEST_CURRENT_TEST"))
        self._memory_only = memory_only

    def _db(self) -> bool:
        if self._memory_only:
            return False
        from app.infrastructure.persistence.direct_postgres import (
            direct_postgres_available,
            execute,
        )

        if not direct_postgres_available():
            return False
        if not self._schema_ready:
            for sql in _CREATE:
                execute(sql)
            for table in _TABLES:
                execute(_LOCKDOWN.replace("@table", table))
            self._schema_ready = True
        return True

    # -- positions -------------------------------------------------------
    def get(self, signal_key: str) -> PositionState | None:
        """Memory first; after a restart the last saved row."""
        with self._lock:
            state = self._states.get(signal_key)
        if state is not None:
            return state
        try:
            if self._db():
                from app.infrastructure.persistence.direct_postgres import fetch

                rows = fetch(
                    "SELECT payload FROM public.trend_position_state "
                    "WHERE signal_key = $1",
                    signal_key,
                )
                if rows:
                    state = _from_payload(rows[0]["payload"])
                    with self._lock:
                        self._states[signal_key] = state
                    return state
        except Exception as exc:
            logger.warning("trend_position_state_read_failed", error=type(exc).__name__)
        return None

    def save(self, state: PositionState, *, now: datetime) -> None:
        """Keep in memory every cycle; write to Postgres on a real change."""
        state.updated_at = now.isoformat()
        mark = (
            state.state,
            state.current_stop,
            state.requested_stop,
            state.confirmed_stop,
            state.failures,
            state.error,
            round(state.mfe_r, 1),
            round(state.mae_r, 1),
        )
        with self._lock:
            self._states[state.signal_key] = state
            last = self._saved.get(state.signal_key)
        if last and last[0] == mark and now - last[1] < self.SAVE_EVERY:
            return
        try:
            if self._db():
                from app.infrastructure.persistence.direct_postgres import execute

                execute(
                    "INSERT INTO public.trend_position_state "
                    "(signal_key, ticket, state, payload, updated_at) "
                    "VALUES ($1,$2,$3,$4::jsonb,NOW()) ON CONFLICT (signal_key) "
                    "DO UPDATE SET ticket = EXCLUDED.ticket, state = EXCLUDED.state, "
                    "payload = EXCLUDED.payload, updated_at = NOW()",
                    state.signal_key,
                    state.ticket,
                    state.state,
                    json.dumps(state.to_dict()),
                )
            self._saved[state.signal_key] = (mark, now)
        except Exception as exc:
            logger.warning("trend_position_state_save_failed", error=type(exc).__name__)

    def event(self, signal_key: str, event: str, detail: str = "") -> None:
        logger.info(
            "trend_position_event", signal_key=signal_key, kind=event, detail=detail
        )
        self._events.appendleft(
            {
                "signal_key": signal_key,
                "at": datetime.now(UTC).isoformat(),
                "event": event,
                "detail": detail[:300],
            }
        )
        try:
            if self._db():
                from app.infrastructure.persistence.direct_postgres import execute

                execute(
                    "INSERT INTO public.trend_position_events "
                    "(signal_key, event, detail) VALUES ($1,$2,$3)",
                    signal_key,
                    event,
                    detail[:300],
                )
        except Exception as exc:
            logger.warning("trend_position_event_failed", error=type(exc).__name__)

    # -- why no trade ----------------------------------------------------
    def count(self, kind: str, reason: str, *, now: datetime) -> None:
        """``kind``: "cycle" (one per 30 s check) or "signal" (one per breakout)."""
        key = (now.date().isoformat(), kind, reason)
        with self._lock:
            self._counts[key] = self._counts.get(key, 0) + 1
            self._unflushed[key] = self._unflushed.get(key, 0) + 1
            if now - self._flushed_at < self.FLUSH_EVERY:
                return
            batch, self._unflushed = self._unflushed, {}
            self._flushed_at = now
        try:
            if self._db():
                from app.infrastructure.persistence.direct_postgres import execute

                for (day, k, why), n in batch.items():
                    execute(
                        "INSERT INTO public.trend_no_trade_reasons "
                        "(day, kind, reason, n) VALUES ($1::text::date,$2,$3,$4) "
                        "ON CONFLICT (day, kind, reason) DO UPDATE SET "
                        "n = trend_no_trade_reasons.n + EXCLUDED.n, last_at = NOW()",
                        day,
                        k,
                        why,
                        n,
                    )
        except Exception as exc:
            logger.warning("trend_reason_flush_failed", error=type(exc).__name__)

    def rejected_signal(self, key: str, reason: str, *, now: datetime) -> bool:
        """Count one breakout once per reason, however many cycles repeat it."""
        mark = f"{key}|{reason}"
        if mark in self._seen_signals:
            return False
        self._seen_signals.append(mark)
        self.count("signal", reason, now=now)
        return True

    # -- report ----------------------------------------------------------
    def report(self) -> dict[str, Any]:
        with self._lock:
            states = [s.to_dict() for s in self._states.values()]
            counts: list[dict[str, Any]] = [
                {"day": d, "kind": k, "reason": r, "n": n}
                for (d, k, r), n in self._counts.items()
            ]
        events = list(self._events)[:40]
        try:
            if self._db():
                from app.infrastructure.persistence.direct_postgres import fetch

                states = [
                    _from_payload(r["payload"]).to_dict()
                    for r in fetch(
                        "SELECT payload FROM public.trend_position_state "
                        "ORDER BY updated_at DESC LIMIT 10"
                    )
                ]
                events = [
                    {
                        "signal_key": r["signal_key"],
                        "at": r["at"].isoformat(),
                        "event": r["event"],
                        "detail": r["detail"],
                    }
                    for r in fetch(
                        "SELECT signal_key, at, event, detail FROM "
                        "public.trend_position_events ORDER BY id DESC LIMIT 40"
                    )
                ]
                counts = [
                    {
                        "day": str(r["day"]),
                        "kind": r["kind"],
                        "reason": r["reason"],
                        "n": int(r["n"]),
                    }
                    for r in fetch(
                        "SELECT day, kind, reason, n FROM "
                        "public.trend_no_trade_reasons "
                        "WHERE day > CURRENT_DATE - 7 ORDER BY day DESC, n DESC"
                    )
                ]
        except Exception as exc:
            logger.warning("trend_position_report_failed", error=type(exc).__name__)
        totals: dict[tuple[str, str], int] = {}
        for c in counts:
            k = (str(c["kind"]), str(c["reason"]))
            totals[k] = totals.get(k, 0) + int(c["n"])
        return {
            "positions": states,
            "events": events,
            "no_trade_reasons": [
                {"kind": k, "reason": r, "n": n}
                for (k, r), n in sorted(totals.items(), key=lambda x: -x[1])
            ],
        }


def iso(value: datetime | None) -> str:
    return value.isoformat() if value is not None else ""


def dec(value: str) -> Decimal | None:
    try:
        return Decimal(value) if value else None
    except Exception:
        return None


_STORE: PositionStateStore | None = None


def get_position_state_store() -> PositionStateStore:
    global _STORE
    if _STORE is None:
        _STORE = PositionStateStore()
    return _STORE
