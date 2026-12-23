"""Journal of live trend-strategy entries (one row per signal, idempotent).

The primary key is the signal key (timeframe | signal bar | side), claimed
BEFORE the order is sent, so a restart or a second worker can never send the
same signal twice. Postgres in production; an in-memory book in tests or when
no database is configured.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from threading import Lock
from typing import Any

from core.logging import get_logger

logger = get_logger(__name__)

_CREATE = """
CREATE TABLE IF NOT EXISTS public.trend_live_trades (
    signal_key TEXT PRIMARY KEY,
    timeframe TEXT NOT NULL,
    side TEXT NOT NULL,
    signal_bar_time TIMESTAMPTZ NOT NULL,
    request_id TEXT NOT NULL,
    status TEXT NOT NULL,
    volume NUMERIC,
    entry NUMERIC,
    stop_loss NUMERIC,
    take_profit NUMERIC,
    planned_risk_usd NUMERIC,
    order_ticket BIGINT,
    message TEXT,
    opened_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    closed_at TIMESTAMPTZ,
    profit_usd NUMERIC,
    r_multiple NUMERIC,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
)
"""

_MIGRATE = """
ALTER TABLE public.trend_live_trades
    ADD COLUMN IF NOT EXISTS regime TEXT,
    ADD COLUMN IF NOT EXISTS spread_at_entry NUMERIC,
    ADD COLUMN IF NOT EXISTS fill_price NUMERIC,
    ADD COLUMN IF NOT EXISTS slippage NUMERIC,
    ADD COLUMN IF NOT EXISTS news_window TEXT
"""

_LOCKDOWN = """
DO $lock$
BEGIN
  EXECUTE 'ALTER TABLE public.trend_live_trades ENABLE ROW LEVEL SECURITY';
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
    EXECUTE 'REVOKE ALL ON TABLE public.trend_live_trades FROM anon';
  END IF;
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
    EXECUTE 'REVOKE ALL ON TABLE public.trend_live_trades FROM authenticated';
  END IF;
END
$lock$;
"""

STATUS_PENDING = "PENDING"
STATUS_OPEN = "OPEN"
STATUS_REJECTED = "REJECTED"
STATUS_CLOSED = "CLOSED"


@dataclass
class TrendTrade:
    signal_key: str
    timeframe: str
    side: str
    signal_bar_time: datetime
    request_id: str
    status: str = STATUS_PENDING
    volume: Decimal | None = None
    entry: Decimal | None = None
    stop_loss: Decimal | None = None
    take_profit: Decimal | None = None
    planned_risk_usd: Decimal | None = None
    order_ticket: int | None = None
    message: str = ""
    opened_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    closed_at: datetime | None = None
    profit_usd: Decimal | None = None
    r_multiple: Decimal | None = None
    regime: str | None = None
    spread_at_entry: Decimal | None = None
    fill_price: Decimal | None = None
    slippage: Decimal | None = None
    news_window: str | None = None

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for key, value in self.__dict__.items():
            if isinstance(value, datetime):
                out[key] = value.isoformat()
            elif isinstance(value, Decimal):
                out[key] = str(value)
            else:
                out[key] = value
        return out


def _row_to_trade(row: dict[str, Any]) -> TrendTrade:
    def _d(v: Any) -> Decimal | None:
        return None if v is None else Decimal(str(v))

    return TrendTrade(
        signal_key=str(row["signal_key"]),
        timeframe=str(row["timeframe"]),
        side=str(row["side"]),
        signal_bar_time=row["signal_bar_time"],
        request_id=str(row["request_id"]),
        status=str(row["status"]),
        volume=_d(row.get("volume")),
        entry=_d(row.get("entry")),
        stop_loss=_d(row.get("stop_loss")),
        take_profit=_d(row.get("take_profit")),
        planned_risk_usd=_d(row.get("planned_risk_usd")),
        order_ticket=(
            int(row["order_ticket"]) if row.get("order_ticket") is not None else None
        ),
        message=str(row.get("message") or ""),
        opened_at=row.get("opened_at") or datetime.now(UTC),
        closed_at=row.get("closed_at"),
        profit_usd=_d(row.get("profit_usd")),
        r_multiple=_d(row.get("r_multiple")),
        regime=row.get("regime"),
        spread_at_entry=_d(row.get("spread_at_entry")),
        fill_price=_d(row.get("fill_price")),
        slippage=_d(row.get("slippage")),
        news_window=row.get("news_window"),
    )


class TrendTradeStore:
    """Postgres-backed journal with an in-memory fallback."""

    def __init__(self, *, memory_only: bool | None = None) -> None:
        self._lock = Lock()
        self._memory: dict[str, TrendTrade] = {}
        self._schema_ready = False
        if memory_only is None:
            memory_only = bool(os.environ.get("PYTEST_CURRENT_TEST"))
        self._memory_only = memory_only

    # -- backend ---------------------------------------------------------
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
            execute(_CREATE)
            execute(_MIGRATE)
            execute(_LOCKDOWN)
            self._schema_ready = True
        return True

    # -- API -------------------------------------------------------------
    def claim(self, trade: TrendTrade) -> bool:
        """Insert a PENDING row. False when the signal was already claimed."""
        if self._db():
            from app.infrastructure.persistence.direct_postgres import fetch

            rows = fetch(
                "INSERT INTO public.trend_live_trades (signal_key, timeframe, side, "
                "signal_bar_time, request_id, status, volume, entry, stop_loss, "
                "take_profit, planned_risk_usd, regime, spread_at_entry, news_window) "
                "VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14) "
                "ON CONFLICT (signal_key) "
                "DO NOTHING RETURNING signal_key",
                trade.signal_key,
                trade.timeframe,
                trade.side,
                trade.signal_bar_time,
                trade.request_id,
                trade.status,
                trade.volume,
                trade.entry,
                trade.stop_loss,
                trade.take_profit,
                trade.planned_risk_usd,
                trade.regime,
                trade.spread_at_entry,
                trade.news_window,
            )
            return bool(rows)
        with self._lock:
            if trade.signal_key in self._memory:
                return False
            self._memory[trade.signal_key] = trade
            return True

    def exists(self, signal_key: str) -> bool:
        if self._db():
            from app.infrastructure.persistence.direct_postgres import fetch

            rows = fetch(
                "SELECT 1 FROM public.trend_live_trades WHERE signal_key = $1",
                signal_key,
            )
            return bool(rows)
        with self._lock:
            return signal_key in self._memory

    def update(self, signal_key: str, **fields: Any) -> None:
        allowed = {
            "status",
            "order_ticket",
            "message",
            "closed_at",
            "profit_usd",
            "r_multiple",
            "entry",
            "fill_price",
            "slippage",
        }
        fields = {k: v for k, v in fields.items() if k in allowed}
        if not fields:
            return
        if self._db():
            from app.infrastructure.persistence.direct_postgres import execute

            cols = list(fields)
            sets = ", ".join(f"{c} = ${i + 2}" for i, c in enumerate(cols))
            execute(
                f"UPDATE public.trend_live_trades SET {sets}, "  # noqa: S608
                "updated_at = NOW() WHERE signal_key = $1",
                signal_key,
                *[fields[c] for c in cols],
            )
            return
        with self._lock:
            trade = self._memory.get(signal_key)
            if trade is not None:
                for key, value in fields.items():
                    setattr(trade, key, value)

    def open_trades(self) -> list[TrendTrade]:
        if self._db():
            from app.infrastructure.persistence.direct_postgres import fetch

            rows = fetch(
                "SELECT * FROM public.trend_live_trades WHERE status = $1 "
                "ORDER BY opened_at",
                STATUS_OPEN,
            )
            return [_row_to_trade(r) for r in rows]
        with self._lock:
            return [t for t in self._memory.values() if t.status == STATUS_OPEN]

    def recent(self, limit: int = 100) -> list[TrendTrade]:
        """Most recent rows, newest first."""
        if self._db():
            from app.infrastructure.persistence.direct_postgres import fetch

            rows = fetch(
                "SELECT * FROM public.trend_live_trades ORDER BY opened_at DESC "
                "LIMIT $1",
                int(limit),
            )
            return [_row_to_trade(r) for r in rows]
        with self._lock:
            rows_m = sorted(
                self._memory.values(), key=lambda t: t.opened_at, reverse=True
            )
            return rows_m[:limit]

    def closed_r_multiples(self, limit: int = 50) -> list[float]:
        """R multiples of the last ``limit`` closed trades, oldest first."""
        if self._db():
            from app.infrastructure.persistence.direct_postgres import fetch

            rows = fetch(
                "SELECT r_multiple FROM public.trend_live_trades WHERE status = $1 "
                "AND r_multiple IS NOT NULL ORDER BY closed_at DESC LIMIT $2",
                STATUS_CLOSED,
                int(limit),
            )
            return [float(r["r_multiple"]) for r in reversed(rows)]
        with self._lock:
            closed = sorted(
                (
                    t
                    for t in self._memory.values()
                    if t.status == STATUS_CLOSED and t.r_multiple is not None
                ),
                key=lambda t: t.closed_at or t.opened_at,
            )
            return [float(t.r_multiple or 0) for t in closed][-limit:]

    def closed_history(self, limit: int = 300) -> list[tuple[datetime, float]]:
        """(closed_at, R) of the last ``limit`` closed trades, oldest first."""
        if self._db():
            from app.infrastructure.persistence.direct_postgres import fetch

            rows = fetch(
                "SELECT closed_at, r_multiple FROM public.trend_live_trades "
                "WHERE status = $1 AND r_multiple IS NOT NULL "
                "AND closed_at IS NOT NULL "
                "ORDER BY closed_at DESC LIMIT $2",
                STATUS_CLOSED,
                int(limit),
            )
            return [(r["closed_at"], float(r["r_multiple"])) for r in reversed(rows)]
        with self._lock:
            closed = sorted(
                (
                    t
                    for t in self._memory.values()
                    if t.status == STATUS_CLOSED
                    and t.r_multiple is not None
                    and t.closed_at is not None
                ),
                key=lambda t: t.closed_at or t.opened_at,
            )
            return [
                (t.closed_at, float(t.r_multiple or 0))
                for t in closed
                if t.closed_at is not None
            ][-limit:]


def closed_rows(store: TrendTradeStore, limit: int = 500) -> list[dict[str, Any]]:
    """Closed trades as plain dicts (oldest first) for Strategy Health."""
    rows = [
        t
        for t in store.recent(max(limit * 2, 200))
        if t.status == STATUS_CLOSED
        and t.r_multiple is not None
        and t.closed_at is not None
    ]
    rows.sort(key=lambda t: t.closed_at or t.opened_at)
    return [
        {
            "closed_at": t.closed_at,
            "opened_at": t.opened_at,
            "r_multiple": float(t.r_multiple or 0),
            "timeframe": t.timeframe,
            "regime": t.regime,
            "spread_at_entry": t.spread_at_entry,
            "slippage": t.slippage,
            "news_window": t.news_window,
        }
        for t in rows[-limit:]
    ]


_STORE: TrendTradeStore | None = None
_STORE_LOCK = Lock()


def get_trend_trade_store() -> TrendTradeStore:
    global _STORE
    with _STORE_LOCK:
        if _STORE is None:
            _STORE = TrendTradeStore()
        return _STORE


def reset_trend_trade_store_for_tests() -> None:
    global _STORE
    with _STORE_LOCK:
        _STORE = None
