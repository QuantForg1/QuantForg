"""Private operator alerts on Telegram — never the public signals channel.

Sends only to ``TELEGRAM_OPERATOR_CHAT_ID`` (a private chat with the owner)
through the same bot token as the public dispatcher, but over its own queue
and sender: no getUpdates polling, no reply threads, no shared dedupe store.

``OperatorWatch`` checks broker truth every 30 s and alerts on:
order opened / closed, rule violations on open positions, gateway or MT5
offline > 2 min (and recovery), robot (Railway) restart, Live Trading Control
paused for safety > 2 min (and resume), daily stop hit (weekly stop and
loss-streak pause only if those limits are ever re-enabled; both are 0 =
disabled since 2026-10-23), equity 30% below the owner reference, repeated
errors, and sends a daily summary at 17:15 UTC and a weekly summary on Friday.

Opened / closed trades are journaled in Supabase ``live_trade_journal`` so
nothing is lost on restart. Observability only: never sends orders, never
changes trading state, never raises into the trading loop.
"""

from __future__ import annotations

import asyncio
import logging
import os
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any

import httpx

from core.logging import get_logger

logger = get_logger(__name__)

WATCH_INTERVAL_S = 30.0
OFFLINE_ALERT_S = 120.0
SAFETY_PAUSE_ALERT_S = 120.0
EQUITY_DROP_ALERT_PCT = Decimal("30")
STOPS_CHECK_INTERVAL_S = 300.0
REPEAT_ERROR_COUNT = 5
REPEAT_ERROR_WINDOW_S = 600.0
REPEAT_ERROR_THROTTLE_S = 3600.0
VIOLATION_THROTTLE_S = 900.0
DAILY_SUMMARY_UTC = (17, 15)
WEEKLY_SUMMARY_UTC = (17, 20)  # Friday
_JOURNAL_TABLE = "live_trade_journal"
_TELEGRAM_API = "https://api.telegram.org"
_CENT = Decimal("0.01")


def _dec(value: Any, default: str = "0") -> Decimal:
    try:
        return Decimal(str(value)) if value not in (None, "") else Decimal(default)
    except Exception:
        return Decimal(default)


def _money(value: Decimal) -> str:
    q = value.quantize(_CENT)
    return f"+${q}" if q > 0 else f"-${abs(q)}" if q < 0 else "$0.00"


# --- Sender -------------------------------------------------------------------


class OperatorTelegramSender:
    """Minimal private-chat sender with its own queue. Never raises."""

    def __init__(
        self,
        *,
        token: str | None,
        chat_id: str | None,
        post: Callable[[str, dict[str, Any]], Any] | None = None,
        max_attempts: int = 3,
    ) -> None:
        self._token = (token or "").strip()
        self._chat_id = (chat_id or "").strip()
        self._post = post
        self._max_attempts = max(1, max_attempts)
        self._queue: deque[str] = deque(maxlen=200)
        self._task: asyncio.Task[Any] | None = None

    @property
    def configured(self) -> bool:
        return bool(self._token and self._chat_id)

    def enqueue(self, text: str) -> None:
        self._queue.append(text)

    async def drain(self) -> None:
        while self._queue:
            text = self._queue.popleft()
            await self._send(text)

    async def _send(self, text: str) -> None:
        if not self.configured:
            return
        url = f"{_TELEGRAM_API}/bot{self._token}/sendMessage"
        payload = {
            "chat_id": self._chat_id,
            "text": text[:4000],
            "disable_web_page_preview": True,
        }
        delay = 1.0
        for attempt in range(1, self._max_attempts + 1):
            try:
                if self._post is not None:
                    resp = await self._post(url, payload)
                else:
                    async with httpx.AsyncClient(timeout=10.0) as client:
                        resp = await client.post(url, json=payload)
                status = int(getattr(resp, "status_code", 0) or 0)
                if 200 <= status < 300:
                    return
                logger.warning(
                    "operator_alert_send_http", status=status, attempt=attempt
                )
            except Exception as exc:
                # Never log the URL: it contains the bot token.
                logger.warning(
                    "operator_alert_send_failed",
                    error=type(exc).__name__,
                    attempt=attempt,
                )
            await asyncio.sleep(delay)
            delay *= 2


# --- Alerter (dedupe / throttle) -------------------------------------------------


class OperatorAlerter:
    def __init__(
        self,
        sender: OperatorTelegramSender,
        *,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._sender = sender
        self._clock = clock
        self._sent: dict[str, float] = {}
        self.history: deque[tuple[str, str]] = deque(maxlen=50)

    def alert(
        self, kind: str, text: str, *, key: str | None = None, throttle_s: float = 0.0
    ) -> bool:
        """Queue one alert. ``key`` + ``throttle_s`` suppress repeats."""
        dedupe = key or ""
        now = self._clock()
        if dedupe:
            last = self._sent.get(dedupe)
            if last is not None and (throttle_s <= 0 or now - last < throttle_s):
                return False
            self._sent[dedupe] = now
        message = f"QuantForg [{kind}]\n{text}"
        self.history.append((kind, message))
        logger.warning("operator_alert", kind=kind, text=text)
        self._sender.enqueue(message)
        _persist_alert(kind, text)
        return True


def _customer_broadcast(kind: str, **kw: Any) -> None:
    """Customer trade alert in a background thread; never blocks or raises."""
    try:
        from app.application.services import customer_telegram as ct

        if not ct.broadcast_enabled():
            return
        if kind == "open":
            text = ct.format_open(
                kw["side"], kw["symbol"], kw["entry"], kw["sl"], kw["tp"]
            )
        else:
            text = ct.format_close(
                kw["side"], kw["symbol"], kw["entry"], kw["exit_"], kw["r"]
            )
        import threading

        threading.Thread(
            target=ct.broadcast, args=(text,), name="customer-alerts", daemon=True
        ).start()
    except Exception:
        logger.warning("customer_broadcast_failed")


def _supabase_rest() -> tuple[str, str] | None:
    try:
        from app.application.services.ops_state_persistence import (
            _supabase_rest_config,
        )

        return _supabase_rest_config()
    except Exception:
        return None


def _persist_alert(kind: str, text: str) -> None:
    cfg = _supabase_rest()
    if cfg is None:
        return
    base, key = cfg
    try:
        httpx.post(
            f"{base}/ite_ops_alerts",
            headers={
                "apikey": key,
                "Authorization": f"Bearer {key}",
                "Prefer": "return=minimal",
            },
            json={
                "kind": f"operator:{kind}"[:64],
                "severity": "critical" if kind in _CRITICAL else "warning",
                "message": text[:2000],
            },
            timeout=5.0,
        )
    except Exception as exc:
        logger.info("operator_alert_persist_failed", error=type(exc).__name__)


_CRITICAL = frozenset(
    {"RULE VIOLATION", "GATEWAY OFFLINE", "MT5 OFFLINE", "DAILY STOP", "WEEKLY STOP"}
)


# --- Trade journal ------------------------------------------------------------------


@dataclass
class JournalEntry:
    ticket: int
    symbol: str
    side: str
    volume: Decimal
    entry_price: Decimal
    stop_loss: Decimal
    take_profit: Decimal
    spread: Decimal | None
    planned_risk_usd: Decimal | None
    equity_at_open: Decimal | None
    opened_at: datetime
    status: str = "OPEN"
    closed_at: datetime | None = None
    close_price: Decimal | None = None
    pnl: Decimal | None = None
    r_multiple: Decimal | None = None
    mfe: Decimal | None = None  # max favorable excursion (price units)
    mae: Decimal | None = None  # max adverse excursion (price units)
    account_mode: str | None = None  # demo, contest or real (from MT5)

    def update_excursion(self, price: Decimal) -> bool:
        """Track MFE/MAE from a live price. True when an extreme moved >= 0.50."""
        if price <= 0 or self.entry_price <= 0:
            return False
        move = price - self.entry_price
        if self.side.upper() == "SELL":
            move = -move
        fav = max(move, Decimal("0"))
        adv = max(-move, Decimal("0"))
        moved = False
        if self.mfe is None or fav > self.mfe:
            moved = moved or self.mfe is None or fav - self.mfe >= Decimal("0.50")
            self.mfe = fav
        if self.mae is None or adv > self.mae:
            moved = moved or self.mae is None or adv - self.mae >= Decimal("0.50")
            self.mae = adv
        return moved

    def to_row(self) -> dict[str, Any]:
        def s(v: Any) -> Any:
            if isinstance(v, Decimal):
                return str(v)
            if isinstance(v, datetime):
                return v.isoformat()
            return v

        return {k: s(v) for k, v in self.__dict__.items()}

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> JournalEntry:
        def d(k: str) -> Decimal | None:
            return _dec(row[k]) if row.get(k) not in (None, "") else None

        def t(k: str) -> datetime | None:
            raw = row.get(k)
            return datetime.fromisoformat(str(raw)) if raw else None

        return cls(
            ticket=int(row["ticket"]),
            symbol=str(row.get("symbol") or ""),
            side=str(row.get("side") or ""),
            volume=_dec(row.get("volume")),
            entry_price=_dec(row.get("entry_price")),
            stop_loss=_dec(row.get("stop_loss")),
            take_profit=_dec(row.get("take_profit")),
            spread=d("spread"),
            planned_risk_usd=d("planned_risk_usd"),
            equity_at_open=d("equity_at_open"),
            opened_at=t("opened_at") or datetime.now(UTC),
            status=str(row.get("status") or "OPEN"),
            closed_at=t("closed_at"),
            close_price=d("close_price"),
            pnl=d("pnl"),
            r_multiple=d("r_multiple"),
            mfe=d("mfe"),
            mae=d("mae"),
            account_mode=row.get("account_mode") or None,
        )


class TradeJournal:
    """Supabase-backed journal with an in-memory mirror (fail-open)."""

    def __init__(self, *, rest: tuple[str, str] | None = None) -> None:
        self._rest = rest
        self.entries: dict[int, JournalEntry] = {}

    def _headers(self) -> dict[str, str]:
        assert self._rest is not None
        key = self._rest[1]
        return {"apikey": key, "Authorization": f"Bearer {key}"}

    def load(self, *, since: datetime) -> None:
        if self._rest is None:
            return
        try:
            resp = httpx.get(
                f"{self._rest[0]}/{_JOURNAL_TABLE}",
                headers=self._headers(),
                params={
                    "select": "*",
                    "or": f"(status.eq.OPEN,closed_at.gte.{since.isoformat()})",
                },
                timeout=10.0,
            )
            if resp.status_code == 200:
                for row in resp.json():
                    entry = JournalEntry.from_row(row)
                    self.entries[entry.ticket] = entry
        except Exception as exc:
            logger.warning("trade_journal_load_failed", error=type(exc).__name__)

    def save(self, entry: JournalEntry) -> None:
        self.entries[entry.ticket] = entry
        if self._rest is None:
            return
        try:
            httpx.post(
                f"{self._rest[0]}/{_JOURNAL_TABLE}",
                headers={
                    **self._headers(),
                    "Prefer": "resolution=merge-duplicates,return=minimal",
                },
                params={"on_conflict": "ticket"},
                json=entry.to_row(),
                timeout=10.0,
            )
        except Exception as exc:
            logger.warning("trade_journal_save_failed", error=type(exc).__name__)

    def open_entries(self) -> list[JournalEntry]:
        return [e for e in self.entries.values() if e.status == "OPEN"]

    def closed_between(self, start: datetime, end: datetime) -> list[JournalEntry]:
        return sorted(
            (
                e
                for e in self.entries.values()
                if e.status == "CLOSED" and e.closed_at and start <= e.closed_at < end
            ),
            key=lambda e: e.closed_at or e.opened_at,
        )


def summarize(entries: list[JournalEntry]) -> dict[str, Any]:
    """Trades, win rate, average R, P/L and max drawdown of closed trades."""
    pnls = [e.pnl for e in entries if e.pnl is not None]
    rs = [e.r_multiple for e in entries if e.r_multiple is not None]
    wins = sum(1 for p in pnls if p > 0)
    total = sum(pnls, Decimal("0"))
    peak = Decimal("0")
    run = Decimal("0")
    max_dd = Decimal("0")
    for p in pnls:
        run += p
        peak = max(peak, run)
        max_dd = max(max_dd, peak - run)
    return {
        "trades": len(pnls),
        "wins": wins,
        "win_rate": (
            (Decimal(wins) / Decimal(len(pnls)) * 100).quantize(Decimal("0.1"))
            if pnls
            else None
        ),
        "avg_r": (
            (sum(rs, Decimal("0")) / Decimal(len(rs))).quantize(_CENT) if rs else None
        ),
        "pnl": total.quantize(_CENT),
        "max_dd": max_dd.quantize(_CENT),
    }


def format_summary(title: str, stats: dict[str, Any], equity: Decimal | None) -> str:
    wr = f"{stats['win_rate']}%" if stats["win_rate"] is not None else "n/a"
    ar = f"{stats['avg_r']}R" if stats["avg_r"] is not None else "n/a"
    eq = f"${equity.quantize(_CENT)}" if equity is not None else "n/a"
    return (
        f"{title}\n"
        f"Trades: {stats['trades']} (wins {stats['wins']}) | Win rate: {wr}\n"
        f"Average R: {ar} | P/L: {_money(stats['pnl'])}\n"
        f"Max drawdown (closed trades): ${stats['max_dd']} | Equity: {eq}"
    )


# --- Repeated-error counter -------------------------------------------------------


class RepeatedErrorHandler(logging.Handler):
    """Counts ERROR records per event; alerts at 5 within 10 minutes."""

    def __init__(self, alerter: OperatorAlerter) -> None:
        super().__init__(level=logging.ERROR)
        self._alerter = alerter
        self._events: dict[str, deque[float]] = {}

    def emit(self, record: logging.LogRecord) -> None:
        try:
            msg = record.msg
            event = msg.get("event") if isinstance(msg, dict) else record.getMessage()
            name = f"{record.name}:{str(event)[:80]}"
            if "operator_alert" in name:
                return
            now = time.monotonic()
            bucket = self._events.setdefault(name, deque())
            bucket.append(now)
            while bucket and now - bucket[0] > REPEAT_ERROR_WINDOW_S:
                bucket.popleft()
            if len(bucket) >= REPEAT_ERROR_COUNT:
                self._alerter.alert(
                    "REPEATED ERROR",
                    f"{len(bucket)}x in 10 min: {event}\nlogger: {record.name}",
                    key=f"err:{name}",
                    throttle_s=REPEAT_ERROR_THROTTLE_S,
                )
        except Exception:  # noqa: S110  # never let alerting break logging
            pass


# --- Watcher -----------------------------------------------------------------------


def shadow_bars_utc(
    rates: list[Any], *, now: datetime
) -> list[tuple[datetime, Decimal, Decimal, Decimal]]:
    """(UTC open time, high, low, spread) for MT5 M1 rates.

    MT5 bar times are broker server time; the offset (whole hours) is inferred
    from the newest bar against ``now`` so it stays right across DST.
    """
    rows = [r for r in rates if getattr(r, "open_time", None) is not None]
    if not rows:
        return []
    newest = max(r.open_time for r in rows)
    newest = newest if newest.tzinfo else newest.replace(tzinfo=UTC)
    offset = timedelta(hours=round((newest - now).total_seconds() / 3600))
    out = []
    for r in rows:
        t = r.open_time if r.open_time.tzinfo else r.open_time.replace(tzinfo=UTC)
        point = Decimal("0.001")
        spread = Decimal(int(getattr(r, "spread_points", 0) or 0)) * point
        out.append((t - offset, _dec(r.high), _dec(r.low), spread))
    return out


@dataclass
class _Down:
    since: float | None = None
    alerted: bool = False


@dataclass
class OperatorWatch:
    adapter: Any
    alerter: OperatorAlerter
    journal: TradeJournal
    clock: Callable[[], float] = time.monotonic
    now_utc: Callable[[], datetime] = field(default=lambda: datetime.now(UTC))
    _gateway: _Down = field(default_factory=_Down)
    _mt5: _Down = field(default_factory=_Down)
    _heartbeat: _Down = field(default_factory=_Down)
    _heartbeat_logged_at: float = -1e9
    _close_only_alerted: bool = False
    _stops_checked_at: float = -1e9
    _summary_marks: dict[str, str] = field(default_factory=dict)
    _shadow_seen: set[str] = field(default_factory=set)

    # -- public ------------------------------------------------------------------

    def startup(self, *, reason: str = "process start") -> None:
        sha = (os.environ.get("RAILWAY_GIT_COMMIT_SHA") or "")[:8] or "n/a"
        dep = (os.environ.get("RAILWAY_DEPLOYMENT_ID") or "")[:8] or "n/a"
        state = _ltc_state()
        self.journal.load(since=self.now_utc() - timedelta(days=8))
        self._summary_marks = _load_summary_marks()
        self.alerter.alert(
            "ROBOT RESTARTED",
            f"Robot process started ({reason}). commit {sha}, deployment {dep}.\n"
            f"Live Trading Control: {state}. Open journal trades: "
            f"{len(self.journal.open_entries())}.\n"
            "Positions are reconciled with MT5 before any new entry.",
        )

    def tick(self) -> None:
        """One synchronous pass (run in a worker thread). Never raises."""
        started = time.monotonic()
        try:
            self._tick()
        except Exception as exc:
            logger.warning("operator_watch_tick_failed", error=type(exc).__name__)
        took = time.monotonic() - started
        if took > 60.0:
            logger.warning("operator_watch_tick_slow", seconds=round(took, 1))

    # -- internals ---------------------------------------------------------------

    def _tick(self) -> None:
        now = self.clock()
        utc = self.now_utc()
        try:
            health = self.adapter.health()
            account = self.adapter.account_info()
            gateway_ok = True
        except Exception as exc:
            gateway_ok = False
            health = None
            account = None
            reason = type(exc).__name__
        self._track(
            self._gateway,
            ok=gateway_ok,
            now=now,
            down_kind="GATEWAY OFFLINE",
            up_kind="GATEWAY RECOVERED",
            what="Gateway https://gateway.quantforg.com is unreachable from Railway"
            + ("" if gateway_ok else f" ({reason})")
            + ". New entries are blocked until it returns.",
        )
        if not gateway_ok:
            return
        self._heartbeat_watch(now=now, utc=utc)
        mt5_ok = bool(getattr(health, "connected", False))
        self._track(
            self._mt5,
            ok=mt5_ok,
            now=now,
            down_kind="MT5 OFFLINE",
            up_kind="MT5 RECOVERED",
            what=(
                "MT5 terminal is not connected to the broker. New entries are blocked."
            ),
        )
        if mt5_ok:
            self._broker_entry_mode()
        equity = _dec(getattr(account, "equity", None))
        balance = _dec(getattr(account, "balance", None))
        positions = list(self.adapter.list_positions() or [])
        mode = str(getattr(account, "trade_mode", "") or "").lower()
        self._account_mode = mode if mode in {"demo", "contest", "real"} else None
        self._positions(positions, equity=equity, utc=utc)
        self._loss_streak()
        self._equity_drop(equity=equity, utc=utc)
        if now - self._stops_checked_at >= STOPS_CHECK_INTERVAL_S:
            self._stops_checked_at = now
            self._stops(balance=balance, utc=utc)
        self._summaries(equity=equity, utc=utc)
        self._shadow(utc=utc)

    def _heartbeat_watch(self, *, now: float, utc: datetime) -> None:
        """Alert when the gateway's own MT5 heartbeat stops advancing.

        16 Nov 2026: /account and /positions kept answering while the gateway
        heartbeat was frozen for 8+ hours and history hung; nothing alerted.
        """
        age = gateway_heartbeat_age_seconds(self.adapter, now_utc=utc)
        if now - self._heartbeat_logged_at >= 300.0:
            self._heartbeat_logged_at = now
            logger.info(
                "gateway_heartbeat_checked",
                age_s=None if age is None else int(age),
                stale=bool(age is not None and age > HEARTBEAT_STALE_AFTER_S),
                down_since=self._heartbeat.since,
                alerted=self._heartbeat.alerted,
            )
        if age is None:
            return
        self._track(
            self._heartbeat,
            ok=age <= HEARTBEAT_STALE_AFTER_S,
            now=now,
            down_kind="GATEWAY HEARTBEAT STALE",
            up_kind="GATEWAY HEARTBEAT RECOVERED",
            what=(
                f"Gateway MT5 heartbeat is {int(age // 60)} min old. History and the "
                "daily-loss check may fail; new entries are blocked. Restart the "
                "Windows gateway (docs/production/GATEWAY_RECOVERY_2026-11-16.md)."
            ),
        )

    def _shadow(self, *, utc: datetime) -> None:
        """Follow the open shadow trade with live prices (shadow mode only)."""
        from app.domain.institutional_trading.shadow_book import (
            get_shadow_book,
            persist_shadow_book,
            shadow_mode_enabled,
        )

        if not shadow_mode_enabled():
            return
        book = get_shadow_book()
        for trade in book.trades[-5:]:
            if trade.id in self._shadow_seen:
                continue
            self._shadow_seen.add(trade.id)
            risk = trade.planned_risk_usd.quantize(_CENT)
            pct = (
                (trade.planned_risk_usd / trade.equity * 100).quantize(_CENT)
                if trade.equity > 0
                else None
            )
            rr = trade.rr.quantize(_CENT) if trade.rr is not None else None
            self.alerter.alert(
                "SHADOW ORDER (not sent)",
                f"{trade.side} {trade.symbol} {trade.volume} @ {trade.entry}  "
                f"SL {trade.stop_loss}  TP {trade.take_profit}  "
                f"spread {trade.spread}" + chr(10) + f"planned risk ${risk} ({pct}% of "
                f"{_money(trade.equity)}), RR {rr}",
                key=f"shadow-open:{trade.id}",
            )
        open_trade = book.open_trade()
        if open_trade is None:
            return
        try:
            from app.domain.market_data.timeframe import Timeframe

            rates = list(
                self.adapter.copy_rates_from_pos(
                    open_trade.symbol, Timeframe("M1"), 0, 15
                )
                or []
            )
            tick = self.adapter.latest_tick(open_trade.symbol)
        except Exception as exc:
            logger.warning("shadow_update_failed", error=type(exc).__name__)
            return
        bars = shadow_bars_utc(rates, now=utc)
        closed = book.update(
            bars=bars,
            bid=_dec(getattr(tick, "bid", None)) or None,
            ask=_dec(getattr(tick, "ask", None)) or None,
            now=utc,
        )
        if closed is None:
            return
        persist_shadow_book(book)
        self.alerter.alert(
            "SHADOW TRADE CLOSED",
            f"{closed.side} {closed.symbol} @ {closed.entry} -> {closed.outcome} "
            f"{closed.exit_price}: P/L {_money(closed.pnl_usd or Decimal('0'))} "
            f"({closed.r_multiple}R). Not a real trade.",
            key=f"shadow-close:{closed.id}",
        )

    def _broker_entry_mode(self) -> None:
        """Alert once when XAUUSD becomes close-only, and once when entries resume."""
        from app.application.services.closeonly_symbol_router import read_trade_mode
        from app.domain.trading.gold_only import GOLD_SYMBOL

        mode = read_trade_mode(self.adapter, GOLD_SYMBOL)
        if mode == "closeonly":
            if self._close_only_alerted:
                return
            self._close_only_alerted = True
            self.alerter.alert(
                "BROKER CLOSE-ONLY",
                f"{GOLD_SYMBOL} is close-only. New entries are blocked until the "
                "broker restores full trading. Existing positions are left unchanged.",
            )
            return
        if self._close_only_alerted and mode in {"full", "longonly", "shortonly"}:
            self._close_only_alerted = False
            self.alerter.alert(
                "BROKER FULL MODE",
                f"{GOLD_SYMBOL} allows new entries again. Signal evaluation resumes "
                "on the next cycle.",
            )

    def _track(
        self, d: _Down, *, ok: bool, now: float, down_kind: str, up_kind: str, what: str
    ) -> None:
        if ok:
            if d.alerted and d.since is not None:
                minutes = (now - d.since) / 60.0
                self.alerter.alert(up_kind, f"Back online after {minutes:.1f} min.")
            d.since = None
            d.alerted = False
            return
        if d.since is None:
            d.since = now
        if not d.alerted and now - d.since >= OFFLINE_ALERT_S:
            d.alerted = True
            self.alerter.alert(
                down_kind, f"{what}\nOffline for {(now - d.since) / 60:.1f} min."
            )

    def _positions(
        self, positions: list[Any], *, equity: Decimal, utc: datetime
    ) -> None:
        open_now = {int(p.ticket): p for p in positions}
        for ticket, pos in open_now.items():
            entry = self.journal.entries.get(ticket)
            if entry is None or entry.status != "OPEN":
                entry = self._open(pos, equity=equity, utc=utc)
            self._violations(pos, entry, equity=equity)
            if entry.update_excursion(_dec(getattr(pos, "current_price", 0))):
                self.journal.save(entry)
        for entry in self.journal.open_entries():
            if entry.ticket not in open_now:
                self._close(entry, utc=utc)

    def _open(self, pos: Any, *, equity: Decimal, utc: datetime) -> JournalEntry:
        from app.domain.institutional_trading.owner_live_limits import planned_risk_usd

        spread: Decimal | None = None
        try:
            tick = self.adapter.latest_tick(pos.symbol)
            bid, ask = (
                _dec(getattr(tick, "bid", None)),
                _dec(getattr(tick, "ask", None)),
            )
            if bid > 0 and ask > 0:
                spread = ask - bid
        except Exception:
            spread = None
        sl = _dec(pos.stop_loss)
        risk = None
        if sl > 0:
            risk = planned_risk_usd(
                stop_distance=abs(_dec(pos.open_price) - sl),
                spread=spread or Decimal("0"),
                contract_size=Decimal("100"),
                volume=_dec(pos.volume),
            )
        entry = JournalEntry(
            ticket=int(pos.ticket),
            symbol=str(pos.symbol),
            side=str(pos.side).upper(),
            volume=_dec(pos.volume),
            entry_price=_dec(pos.open_price),
            stop_loss=sl,
            take_profit=_dec(pos.take_profit),
            spread=spread,
            planned_risk_usd=risk,
            equity_at_open=equity if equity > 0 else None,
            opened_at=getattr(pos, "opened_at", None) or utc,
            account_mode=getattr(self, "_account_mode", None),
        )
        self.journal.save(entry)
        _customer_broadcast(
            "open",
            side=entry.side,
            symbol=entry.symbol,
            entry=entry.entry_price,
            sl=entry.stop_loss,
            tp=entry.take_profit,
        )
        pct = (
            f" ({(risk / equity * 100).quantize(_CENT)}% of equity)"
            if risk is not None and equity > 0
            else ""
        )
        self.alerter.alert(
            "ORDER OPENED",
            f"#{entry.ticket} {entry.side} {entry.volume} {entry.symbol} "
            f"@ {entry.entry_price}\n"
            f"SL {entry.stop_loss} | TP {entry.take_profit} | spread "
            f"{spread.quantize(Decimal('0.001')) if spread is not None else 'n/a'}\n"
            f"Planned risk ${risk if risk is not None else 'n/a'}{pct}",
            key=f"open:{entry.ticket}",
        )
        return entry

    def _violations(self, pos: Any, entry: JournalEntry, *, equity: Decimal) -> None:
        from app.domain.institutional_trading.owner_live_limits import (
            max_planned_risk_usd,
        )
        from app.domain.institutional_trading.runtime_policy import (
            active_max_planned_risk_pct,
        )
        from app.domain.trading.gold_only import is_gold_symbol

        problems: list[str] = []
        if not is_gold_symbol(str(pos.symbol)):
            problems.append(f"non-Gold symbol {pos.symbol}")
        from app.domain.institutional_trading.runtime_policy import active_max_lot

        lot_cap = active_max_lot()
        if _dec(pos.volume) > lot_cap:
            problems.append(f"volume {pos.volume} > {lot_cap}")
        if _dec(pos.stop_loss) <= 0:
            problems.append("missing stop loss")
        if _dec(pos.take_profit) <= 0:
            problems.append("missing take profit")
        if entry.planned_risk_usd is not None and equity > 0:
            cap = max_planned_risk_usd(equity)
            if entry.planned_risk_usd > cap:
                problems.append(
                    f"planned risk ${entry.planned_risk_usd} > "
                    f"{active_max_planned_risk_pct()}% cap ${cap}"
                )
        for problem in problems:
            self.alerter.alert(
                "RULE VIOLATION",
                f"#{pos.ticket} {pos.symbol}: {problem}.\n"
                "Press Pause on /admin/live-trading and check the position in MT5.",
                key=f"viol:{pos.ticket}:{problem.split(' ')[0]}",
                throttle_s=VIOLATION_THROTTLE_S,
            )

    def _close(self, entry: JournalEntry, *, utc: datetime) -> None:
        try:
            deals = list(
                self.adapter.history_deals(
                    # Matched by ticket below, so the window can be wide: the
                    # open time may be server wall clock, hours ahead of UTC.
                    date_from=min(entry.opened_at, utc) - timedelta(days=1),
                    date_to=utc + timedelta(days=1),
                )
                or []
            )
        except Exception:
            return  # retry next tick
        outs = [
            d
            for d in deals
            if int(getattr(d, "position_id", 0) or 0) == entry.ticket
            and str(getattr(d, "deal_type", "")).lower()
            not in {"entry_in", "balance", "credit"}
        ]
        if not outs:
            return  # broker history not visible yet; retry next tick
        commission_known = all(getattr(d, "commission", None) is not None for d in outs)
        pnl = Decimal("0")
        for deal in outs:
            pnl += _dec(deal.profit) + _dec(deal.swap)
            if commission_known:
                pnl += _dec(deal.commission)
        last = max(outs, key=lambda d: d.time)
        entry_deal = next(
            (
                d
                for d in deals
                if int(getattr(d, "position_id", 0) or 0) == entry.ticket
                and str(getattr(d, "deal_type", "")).lower() == "entry_in"
            ),
            None,
        )
        if entry_deal is not None:
            # Same clock as the close time, so the trade never ends before it starts.
            entry.opened_at = entry_deal.time
        entry.status = "CLOSED"
        entry.closed_at = last.time
        entry.close_price = _dec(last.price)
        entry.pnl = pnl.quantize(_CENT)
        # A missing commission is not a zero tariff, so R is withheld.
        if commission_known and entry.planned_risk_usd and entry.planned_risk_usd > 0:
            entry.r_multiple = (pnl / entry.planned_risk_usd).quantize(_CENT)
        else:
            entry.r_multiple = None
        self.journal.save(entry)
        _customer_broadcast(
            "close",
            side=entry.side,
            symbol=entry.symbol,
            entry=entry.entry_price,
            exit_=entry.close_price,
            r=entry.r_multiple,
        )
        r = f"{entry.r_multiple}R" if entry.r_multiple is not None else "n/a"
        self.alerter.alert(
            "ORDER CLOSED",
            f"#{entry.ticket} {entry.side} {entry.volume} {entry.symbol}\n"
            f"Entry {entry.entry_price} -> exit {entry.close_price} | "
            f"SL {entry.stop_loss} | TP {entry.take_profit}\n"
            f"P/L {_money(entry.pnl)} ({r})"
            + ("" if commission_known else "\ncommission unknown"),
            key=f"close:{entry.ticket}",
        )

    def _loss_streak(self) -> None:
        from app.domain.institutional_trading.owner_live_limits import (
            OWNER_MAX_CONSECUTIVE_LOSSES,
        )

        if OWNER_MAX_CONSECUTIVE_LOSSES <= 0:
            return  # no loss-streak pause (owner 2026-10-23)
        try:
            from app.domain.institutional_trading.live_trading_control import (
                get_live_trading_controller,
            )

            ctrl = get_live_trading_controller()
            if not ctrl.loss_streak_cooldown_active():
                return
            until = ctrl.loss_streak_cooldown_until
        except Exception:
            return
        self.alerter.alert(
            "LOSS-STREAK PAUSE",
            f"{ctrl.consecutive_losses} consecutive losses: new entries paused until "
            f"{until.isoformat() if until else 'next UTC day'}.",
            key=f"streak:{until.isoformat() if until else ''}",
        )

    def _equity_drop(self, *, equity: Decimal, utc: datetime) -> None:
        from app.domain.institutional_trading.owner_live_limits import (
            OWNER_RISK_REFERENCE_USD,
        )

        ref = _dec(OWNER_RISK_REFERENCE_USD)
        if ref <= 0 or equity <= 0:
            return
        floor = ref * (Decimal("1") - EQUITY_DROP_ALERT_PCT / 100)
        if equity <= floor:
            self.alerter.alert(
                "EQUITY ALERT",
                f"Equity ${equity.quantize(_CENT)} is {EQUITY_DROP_ALERT_PCT}% or more "
                f"below the ${ref} reference (alert level ${floor.quantize(_CENT)}).",
                key=f"equity:{utc.date().isoformat()}",
            )

    def _stops(self, *, balance: Decimal, utc: datetime) -> None:
        from app.application.services.live_account_risk_tracker import (
            LiveAccountRiskTracker,
        )
        from app.domain.institutional_trading.owner_live_limits import (
            OWNER_DAILY_LOSS_PCT,
            daily_loss_exceeded,
        )
        from app.domain.institutional_trading.runtime_policy import (
            weekly_loss_limit_pct,
        )

        day = utc.replace(hour=0, minute=0, second=0, microsecond=0)
        week = day - timedelta(days=day.weekday())
        try:
            deals = list(
                self.adapter.history_deals(
                    date_from=week, date_to=utc + timedelta(days=1)
                )
                or []
            )
        except Exception:
            return
        daily = LiveAccountRiskTracker.daily_pnl_from_deals(
            deals, now=utc, ending_balance=balance
        )
        weekly = LiveAccountRiskTracker.trade_pnl_since(deals, since=week)
        if balance > 0 and daily_loss_exceeded(daily_pnl=daily, base_now=balance):
            self.alerter.alert(
                "DAILY STOP",
                f"Daily loss {_money(daily)} reached the "
                f"{OWNER_DAILY_LOSS_PCT}% daily stop. "
                "No new entries until 00:00 UTC.",
                key=f"daily:{day.date().isoformat()}",
            )
        # 0 = weekly limit off until an owner save sets a percent.
        week_cap = weekly_loss_limit_pct()
        if week_cap > 0 and balance > 0 and weekly < 0:
            pct = (-weekly) / (balance - weekly) * 100
            if pct > week_cap:
                self.alerter.alert(
                    "WEEKLY STOP",
                    f"Weekly loss {_money(weekly)} ({pct.quantize(_CENT)}%) "
                    "exceeds the "
                    f"{week_cap}% weekly stop. "
                    "No new entries until Monday 00:00 UTC.",
                    key=f"weekly:{week.date().isoformat()}",
                )

    def _summaries(self, *, equity: Decimal, utc: datetime) -> None:
        today = utc.date()
        h, m = DAILY_SUMMARY_UTC
        if (utc.hour, utc.minute) >= (h, m) and self._summary_marks.get(
            "daily"
        ) != today.isoformat():
            start = datetime.combine(today, datetime.min.time(), tzinfo=UTC)
            stats = summarize(
                self.journal.closed_between(start, start + timedelta(days=1))
            )
            self.alerter.alert(
                "DAILY SUMMARY",
                format_summary(
                    f"Daily summary {today.isoformat()} (UTC)", stats, equity
                ),
                key=f"daily_summary:{today.isoformat()}",
            )
            self._mark("daily", today)
        h, m = WEEKLY_SUMMARY_UTC
        if (
            today.weekday() == 4
            and (utc.hour, utc.minute) >= (h, m)
            and self._summary_marks.get("weekly") != today.isoformat()
        ):
            monday = today - timedelta(days=today.weekday())
            start = datetime.combine(monday, datetime.min.time(), tzinfo=UTC)
            stats = summarize(
                self.journal.closed_between(start, utc + timedelta(seconds=1))
            )
            self.alerter.alert(
                "WEEKLY SUMMARY",
                format_summary(
                    f"Weekly summary {monday.isoformat()} - {today.isoformat()}",
                    stats,
                    equity,
                ),
                key=f"weekly_summary:{today.isoformat()}",
            )
            self._mark("weekly", today)

    def _mark(self, which: str, day: date) -> None:
        self._summary_marks[which] = day.isoformat()
        try:
            from app.application.services.ops_state_persistence import save_ops_state

            save_ops_state({f"operator_last_{which}_summary": day.isoformat()})
        except Exception:
            logger.info("operator_summary_mark_persist_failed")


def _ltc_state() -> str:
    try:
        from app.domain.institutional_trading.live_trading_control import (
            get_live_trading_controller,
        )

        return str(get_live_trading_controller().snapshot_state())
    except Exception:
        return "unknown"


def _load_summary_marks() -> dict[str, str]:
    try:
        from app.application.services.ops_state_persistence import load_ops_state

        state = load_ops_state()
    except Exception:
        return {}
    marks: dict[str, str] = {}
    for which in ("daily", "weekly"):
        val = state.get(f"operator_last_{which}_summary")
        if val:
            marks[which] = str(val)
    return marks


# --- Wiring ----------------------------------------------------------------------


_watch: OperatorWatch | None = None


HEARTBEAT_STALE_AFTER_S = 300.0


def gateway_heartbeat_age_seconds(adapter: Any, *, now_utc: datetime) -> float | None:
    """Age of the gateway's ``mt5.last_heartbeat_at``; None when unreadable."""
    client = getattr(adapter, "client", None)
    fetch = getattr(client, "gateway_health", None)
    if not callable(fetch):
        return None
    try:
        payload = fetch() or {}
    except Exception:
        return None
    mt5 = payload.get("mt5") if isinstance(payload, dict) else None
    raw = (mt5 or {}).get("last_heartbeat_at") if isinstance(mt5, dict) else None
    if not raw:
        return None
    try:
        beat = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except ValueError:
        return None
    if beat.tzinfo is None:
        beat = beat.replace(tzinfo=UTC)
    return max(0.0, (now_utc - beat).total_seconds())


def get_operator_watch() -> OperatorWatch | None:
    return _watch


def is_private_chat_id(chat_id: object) -> bool:
    """True only for a private user chat (positive numeric Telegram id).

    Channels and groups use negative ids (``-100...``) or ``@username``; operator
    alerts (orders, daily stop, errors, restarts) must never go there.
    """
    text = str(chat_id or "").strip()
    return text.isdigit() and int(text) > 0


async def run_operator_watch(adapter: Any, settings: Any) -> None:
    """Long-running task started from the app lifespan. Never raises."""
    global _watch
    token_obj = getattr(settings, "telegram_bot_token", None)
    reveal = getattr(token_obj, "get_secret_value", None)
    token = reveal() if callable(reveal) else token_obj
    chat = getattr(settings, "telegram_operator_chat_id", "") or ""
    if chat and not is_private_chat_id(chat):
        logger.warning(
            "operator_chat_not_private_alerts_logged_only",
            hint="TELEGRAM_OPERATOR_CHAT_ID must be a private user chat id "
            "(positive number), never the public signals channel.",
        )
        chat = ""
    sender = OperatorTelegramSender(token=token, chat_id=chat)
    alerter = OperatorAlerter(sender)
    journal = TradeJournal(rest=_supabase_rest())
    watch = OperatorWatch(adapter=adapter, alerter=alerter, journal=journal)
    _watch = watch
    logging.getLogger().addHandler(RepeatedErrorHandler(alerter))
    logger.info("operator_watch_started", telegram_configured=sender.configured)
    await asyncio.to_thread(watch.startup)
    while True:
        try:
            await asyncio.to_thread(watch.tick)
            await sender.drain()
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.warning("operator_watch_loop_failed", error=type(exc).__name__)
        await asyncio.sleep(WATCH_INTERVAL_S)
