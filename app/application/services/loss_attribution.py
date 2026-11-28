"""Loss attribution: where do closed live trades win or lose? (read-only)

Groups closed journal trades by spread bucket, UTC session, side, hold time and
stop distance. A bucket with fewer than ``MIN_SAMPLE`` trades is reported as
"insufficient" so no conclusion is drawn from noise.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from typing import Any

import httpx

from app.application.services.edge_ledger import _dec, _rest, _when
from core.logging import get_logger

logger = get_logger(__name__)

MIN_SAMPLE = 8
_COLS = (
    "symbol,side,status,pnl,r_multiple,spread,entry_price,stop_loss,opened_at,closed_at"
)


def _spread_bucket(v: Decimal | None) -> str:
    if v is None:
        return "unknown"
    if v <= Decimal("0.20"):
        return "<=0.20"
    if v <= Decimal("0.35"):
        return "0.21-0.35"
    return ">0.35"


def _session(opened: datetime) -> str:
    h = opened.hour
    if h < 7:
        return "Asia 00-07"
    if h < 12:
        return "London 07-12"
    if h < 17:
        return "NY overlap 12-17"
    return "Late 17-24"


def _hold_bucket(opened: datetime, closed: datetime | None) -> str:
    if closed is None:
        return "unknown"
    m = (closed - opened).total_seconds() / 60
    if m < 2:
        return "<2 min"
    if m < 10:
        return "2-10 min"
    return ">10 min"


def _stop_bucket(entry: Decimal | None, stop: Decimal | None) -> str:
    if entry is None or stop is None:
        return "unknown"
    d = abs(entry - stop)
    if d < Decimal("1.5"):
        return "stop <1.5"
    if d < Decimal("3"):
        return "stop 1.5-3"
    return "stop >3"


def summarize_group(rows: list[tuple[Decimal, Decimal | None]]) -> dict[str, Any]:
    n = len(rows)
    out: dict[str, Any] = {"trades": n}
    if n < MIN_SAMPLE:
        out["verdict"] = "insufficient"
        return out
    pnls = [p for p, _ in rows]
    rs = [r for _, r in rows if r is not None]
    out.update(
        wins=sum(1 for p in pnls if p > 0),
        win_rate_pct=round(sum(1 for p in pnls if p > 0) / n * 100, 1),
        net_pnl_usd=float(sum(pnls, Decimal(0))),
        avg_r=round(float(sum(rs, Decimal(0)) / len(rs)), 2) if rs else None,
    )
    out["verdict"] = "positive" if sum(pnls, Decimal(0)) > 0 else "negative"
    return out


def attribute(rows: list[dict[str, Any]]) -> dict[str, Any]:
    dims: dict[str, dict[str, list[tuple[Decimal, Decimal | None]]]] = {
        k: defaultdict(list)
        for k in ("spread", "session", "side", "hold", "stop_distance")
    }
    total = 0
    for r in rows:
        if str(r.get("status") or "").upper() != "CLOSED":
            continue
        pnl, opened = _dec(r.get("pnl")), _when(r.get("opened_at"))
        if pnl is None or opened is None:
            continue
        total += 1
        item = (pnl, _dec(r.get("r_multiple")))
        closed = _when(r.get("closed_at"))
        dims["spread"][_spread_bucket(_dec(r.get("spread")))].append(item)
        dims["session"][_session(opened)].append(item)
        dims["side"][str(r.get("side") or "?").upper()].append(item)
        dims["hold"][_hold_bucket(opened, closed)].append(item)
        dims["stop_distance"][
            _stop_bucket(_dec(r.get("entry_price")), _dec(r.get("stop_loss")))
        ].append(item)
    return {
        "closed_trades": total,
        "min_sample": MIN_SAMPLE,
        "by": {
            dim: {k: summarize_group(v) for k, v in sorted(groups.items())}
            for dim, groups in dims.items()
        },
    }


def build_loss_attribution() -> dict[str, Any]:
    cfg = _rest()
    if cfg is None:
        return {"available": False}
    base, key = cfg
    headers = {"apikey": key, "Authorization": f"Bearer {key}"}
    rows: list[dict[str, Any]] = []
    try:
        with httpx.Client(timeout=15.0) as client:
            while len(rows) < 20000:
                page = client.get(
                    f"{base}/live_trade_journal",
                    headers=headers,
                    params={
                        "select": _COLS,
                        "status": "eq.CLOSED",
                        "symbol": "like.XAU*",
                        "order": "opened_at.asc",
                        "limit": "1000",
                        "offset": str(len(rows)),
                    },
                )
                page.raise_for_status()
                chunk = page.json()
                rows.extend(r for r in chunk if isinstance(r, dict))
                if len(chunk) < 1000:
                    break
    except Exception as exc:
        logger.warning("loss_attribution_fetch_failed", error=type(exc).__name__)
        return {"available": False}
    return {"available": True, **attribute(rows)}


def compare_periods(rows: list[dict[str, Any]], cutoff: datetime) -> dict[str, Any]:
    """Before/after a live change (e.g. stop_atr_multiplier 1.00 -> 1.50).

    Each side is judged only when it has MIN_SAMPLE trades.
    """
    before: list[tuple[Decimal, Decimal | None]] = []
    after: list[tuple[Decimal, Decimal | None]] = []
    for r in rows:
        if str(r.get("status") or "").upper() != "CLOSED":
            continue
        pnl, opened = _dec(r.get("pnl")), _when(r.get("opened_at"))
        if pnl is None or opened is None:
            continue
        (after if opened >= cutoff else before).append((pnl, _dec(r.get("r_multiple"))))
    return {
        "cutoff": cutoff.isoformat(),
        "before": summarize_group(before),
        "after": summarize_group(after),
    }
