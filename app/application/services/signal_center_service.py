"""Signal Center — LIVE + research projection from existing scan / universe.

Read-only. Never fabricates signals. Never bypasses Trading Core.
Uses ``get_last_multi_asset_scan``, market-universe research scores, and
strategy diagnostics. Research never calls OMS.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from app.application.services.institutional_multi_asset_scanner import (
    get_last_multi_asset_scan,
)
from app.application.services.strategy_diagnostics import get_strategy_diagnostics_store
from app.application.services.symbol_management_service import (
    enabled_symbols_ordered,
    load_preferences,
)
from app.domain.institutional_trading.session_filter import classify_session_utc
from core.logging import get_logger

logger = get_logger(__name__)


def _research_can_execute() -> bool:
    """True only when the live-trading controller is ENABLED.

    Research never sets this. A BUY/SELL/QUALIFIED row is not authorization.
    """
    try:
        from app.domain.institutional_trading.live_trading_control import (
            get_live_trading_controller,
        )

        return get_live_trading_controller().research_can_execute()
    except Exception:
        return False


def _now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _xy(raw: Any) -> str | None:
    if not isinstance(raw, dict):
        return None
    score = raw.get("score")
    if score is None or score == "":
        return None
    try:
        return f"{int(score)}/{int(raw.get('max') or 100)}"
    except (TypeError, ValueError):
        return None


def _session() -> str:
    try:
        return classify_session_utc(datetime.now(UTC)).value
    except Exception:
        return "unknown"


def _parse_cycle_ts(row: dict[str, Any]) -> datetime | None:
    raw = row.get("recorded_at") or row.get("as_of") or row.get("ts") or row.get("time")
    if raw is None:
        return None
    text = str(raw).strip().replace("Z", "+00:00")
    try:
        ts = datetime.fromisoformat(text)
    except ValueError:
        return None
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=UTC)
    return ts.astimezone(UTC)


def _rolling_signal_metrics() -> dict[str, Any]:
    """Observe last diagnostic cycles. Never invents trades or 7d history."""
    try:
        snap = get_strategy_diagnostics_store().snapshot(limit=100)
    except Exception:
        return {
            "source": "strategy_diagnostics_ring",
            "max_cycles": 100,
            "note": "diagnostics unavailable",
            "windows": {},
        }
    cycles = [c for c in (snap.get("cycles") or []) if isinstance(c, dict)]
    from app.application.services.strategy_diagnostics import hourly_scan_rates

    hourly = hourly_scan_rates(cycles)
    windows: dict[str, Any] = {"1h": hourly}
    now = datetime.now(UTC)
    windows_s = {"4h": 14400, "24h": 86400, "7d": 604800}
    for name, span in windows_s.items():
        windows[name] = hourly_scan_rates(cycles, span_seconds=float(span), now=now)
    return {
        "source": "strategy_diagnostics_ring",
        "max_cycles": 100,
        "note": (
            "Ring is the last 100 ITE cycles. Empty 4h/24h/7d buckets mean "
            "that history is not in the in-memory ring — not zero opportunity. "
            "Opportunity PASS is not execution. TAKE is not an MT5 fill."
        ),
        "windows": windows,
        "statistics": snap.get("statistics") if isinstance(snap, dict) else None,
        "hourly": hourly,
    }


def _signal_badge(
    *,
    direction: str,
    quality: int,
    confidence: int,
    reject: bool,
) -> str:
    if reject or direction in {"", "NONE", "NO_TRADE", "WAIT"}:
        if direction == "WAIT":
            return "WAIT"
        return "No Trade"
    d = direction.upper()
    strength = min(quality, confidence)
    if d == "BUY":
        if strength >= 90:
            return "STRONG BUY"
        if strength >= 80:
            return "BUY"
        if strength >= 70:
            return "WEAK BUY"
        return "WAIT"
    if d == "SELL":
        if strength >= 90:
            return "STRONG SELL"
        if strength >= 80:
            return "SELL"
        if strength >= 70:
            return "WEAK SELL"
        return "WAIT"
    return "No Trade"


def _factors(score: dict[str, Any]) -> dict[str, Any]:
    f = score.get("factors")
    return f if isinstance(f, dict) else {}


_WAIT_REASON_LABELS: dict[str, str] = {
    "WAIT_NO_SNIPER_TRIGGER": "WAIT — no liquidity event or structure confirmation",
    "WAIT_NO_DIRECTIONAL_EDGE": "WAIT — no directional edge",
    "WAIT_NO_LIQUIDITY": "WAIT — no liquidity event",
    "NO_LIQUIDITY_EVENT": "WAIT — no liquidity event",
    "WAIT_NO_STRUCTURE": "WAIT — no structure confirmation",
    "NO_STRUCTURE_CONFIRMATION": "WAIT — no structure confirmation",
    "WAIT_NO_DISPLACEMENT": "WAIT — no displacement",
    "NO_DISPLACEMENT": "WAIT — no displacement",
    "WAIT_NO_MOMENTUM": "WAIT — no momentum",
    "NO_MOMENTUM": "WAIT — no momentum",
    "WAIT_NO_INVALIDATION": "WAIT — invalidation invalid",
    "INVALIDATION_INVALID": "WAIT — invalidation invalid",
    "WAIT_INSUFFICIENT_RR": "WAIT — RR too low",
    "RR_TOO_LOW": "WAIT — RR too low",
    "WAIT_CHASE": "WAIT — chase detected",
    "CHASE_DETECTED": "WAIT — chase detected",
    "WAIT_STALE_FVG": "WAIT — stale FVG",
    "WAIT_STALE": "WAIT — stale setup",
    "WAIT_ABNORMAL_SPREAD": "WAIT — abnormal spread",
    "WAIT_SPREAD": "WAIT — abnormal spread",
    "ABNORMAL_SPREAD": "WAIT — abnormal spread",
    "WAIT_CONFLICTING_BUY_SELL": "WAIT — BUY/SELL conflict",
    "WAIT_CONFLICT": "WAIT — BUY/SELL conflict",
    "WAIT_CONFIRMATION": "WAIT — insufficient confirmation",
    "BUY_SELL_CONFLICT": "WAIT — BUY/SELL conflict",
    "WAIT_NO_CLEAR_EDGE": "WAIT — no clear BUY/SELL edge",
    "WAIT_STALE_DATA": "WAIT — stale data",
    "STALE_DATA": "WAIT — stale data",
    "WAIT_SNIPER_INCOMPLETE": "WAIT — sniper setup incomplete",
    "SETUP_NOT_READY": "WAIT — opportunity score below threshold",
    "OPPORTUNITY_SCORE_BELOW_THRESHOLD": "WAIT — opportunity score below threshold",
    "WAIT_LOW_CONFIDENCE": "WAIT — confidence below gate",
    "WAIT_RR": "WAIT — RR too low",
    "WAIT_INVALIDATION": "WAIT — invalidation invalid",
}


def _block_code_from_reason(reason: str | None) -> str:
    wait_code = _wait_block_code(reason)
    if wait_code:
        return wait_code
    low = str(reason or "").lower()
    if _is_min_lot_constraint(reason):
        upper = str(reason or "").upper()
        if "MIN_LOT_EXCEEDS_RISK_BUDGET" in upper:
            return "MIN_LOT_EXCEEDS_RISK_BUDGET"
        if "MIN_LOT_INFEASIBLE" in upper:
            return "MIN_LOT_INFEASIBLE"
        return "MIN_LOT_CONSTRAINT"
    if "risk" in low:
        return "RISK_BLOCK"
    if "safety" in low or "kill" in low:
        return "SAFETY_BLOCK"
    if "portfolio" in low:
        return "PORTFOLIO_BLOCK"
    if "oms" in low:
        return "OMS_BLOCK"
    if "gateway" in low or "trade_mode" in low or "symbol unavailable" in low:
        return "SYMBOL_ROUTING_BLOCK"
    if "reconcil" in low or "unknown" in low:
        return "RECONCILIATION_REQUIRED"
    return "SAFETY_BLOCK"


def _wait_block_code(reason: str | None) -> str | None:
    upper = str(reason or "").upper()
    if not upper:
        return None
    for code in _WAIT_REASON_LABELS:
        if code in upper:
            return code
    if "NO CLEAR BUY/SELL" in upper or "BALANCED SCORES" in upper:
        return "WAIT_NO_DIRECTIONAL_EDGE"
    if "OPPORTUNITY_SCORE" in upper and "THRESHOLD" in upper:
        return "OPPORTUNITY_SCORE_BELOW_THRESHOLD"
    if upper.startswith("WAIT_") or " WAIT" in f" {upper}":
        token = upper.split(";")[0].split(":")[0].strip()
        return token or "WAIT"
    return None


def _is_strategy_wait(
    *,
    reason: str | None,
    signal_action: str | None,
    direction: str,
    reject: bool,
) -> bool:
    if _is_min_lot_constraint(reason):
        return False
    action = str(signal_action or "").upper()
    if action == "WAIT":
        return True
    if not reject:
        return False
    if _wait_block_code(reason):
        return True
    low = str(reason or "").lower()
    if any(
        token in low
        for token in ("risk", "safety", "kill", "portfolio", "oms", "gateway")
    ):
        return False
    return str(direction or "").upper() in {"BUY", "SELL"}


def _operator_signal_reason(
    *,
    signal_action: str,
    reason: str | None,
    sniper: dict[str, Any] | None,
) -> str:
    action = str(signal_action or "").upper()
    text = str(reason or "").strip()
    upper = text.upper()
    for code, label in _WAIT_REASON_LABELS.items():
        if code in upper:
            return label
    if "OPPORTUNITY_SCORE" in upper and "THRESHOLD" in upper:
        return "WAIT — opportunity score below threshold"
    sniper_reasons = []
    if isinstance(sniper, dict):
        raw = sniper.get("reasons")
        if isinstance(raw, (list, tuple)):
            sniper_reasons = [str(r) for r in raw if str(r).strip()]
    if action in {"BUY", "SELL"}:
        last = sniper_reasons[-1] if sniper_reasons else None
        if last:
            return f"{action} — {last}"
        return (
            "BUY — sniper setup confirmed"
            if action == "BUY"
            else "SELL — bearish liquidity sweep + BOS"
        )
    if action == "WAIT":
        if text:
            return text if text.upper().startswith("WAIT") else f"WAIT — {text}"
        if sniper_reasons:
            return str(sniper_reasons[-1])
        return "WAIT — setup not confirmed"
    return text or action or "NO_TRADE"


def _present(value: Any) -> bool:
    if value is None or value == "":
        return False
    return not (isinstance(value, (list, dict, tuple)) and len(value) == 0)


def _first_present(*values: Any) -> Any:
    for value in values:
        if _present(value):
            return value
    return None


def _is_min_lot_constraint(text: str | None) -> bool:
    low = str(text or "").lower()
    return any(
        token in low
        for token in (
            "min_lot_constraint",
            "min_lot_infeasible",
            "below_min_lot",
            "below broker volume_min",
            "below broker minimum",
            "reduced size below min_lot",
            "min_lot_exceeds_risk_budget",
            "min lot exceeds",
            "below broker min",
        )
    )


def _execution_classification(
    *,
    direction: str,
    reject: bool,
    reason: str | None,
    quality: int,
    confidence: int,
    signal_action: str | None = None,
) -> dict[str, str | None]:
    """Map sizing blocks to Signal Center lifecycle labels.

    VALID_SIGNAL -> EXECUTION_BLOCKED -> MIN_LOT_CONSTRAINT when a real
    directional setup exists but broker min volume exceeds safe risk.
    Strategy WAIT (sniper / opportunity) is not a Safety block.
    """
    min_lot = _is_min_lot_constraint(reason)
    directional = direction in {"BUY", "SELL"}
    strong_enough = quality >= 70 and confidence >= 70
    if min_lot and (directional or strong_enough or reject):
        upper = str(reason or "").upper()
        lot_code = (
            "MIN_LOT_EXCEEDS_RISK_BUDGET"
            if "MIN_LOT_EXCEEDS_RISK_BUDGET" in upper
            else (
                "MIN_LOT_INFEASIBLE"
                if "MIN_LOT_INFEASIBLE" in upper
                else "MIN_LOT_CONSTRAINT"
            )
        )
        return {
            "signal_state": "VALID_SIGNAL",
            "execution_state": "EXECUTION_BLOCKED",
            "block_code": lot_code,
            "decision": direction if directional else "EXECUTION_BLOCKED",
            "status": lot_code,
        }
    if _is_strategy_wait(
        reason=reason,
        signal_action=signal_action,
        direction=direction,
        reject=reject,
    ):
        code = _wait_block_code(reason) or "WAIT"
        return {
            "signal_state": "WAIT",
            "execution_state": None,
            "block_code": code,
            "decision": "WAIT",
            "status": code,
        }
    if directional and reject:
        code = _block_code_from_reason(reason)
        return {
            "signal_state": "VALID_SIGNAL",
            "execution_state": "EXECUTION_BLOCKED",
            "block_code": code,
            "decision": direction,
            "status": code,
        }
    if reject or direction in {"", "NONE", "NO_TRADE"}:
        return {
            "signal_state": "NO_TRADE",
            "execution_state": None,
            "block_code": (
                "NO_DIRECTION" if direction in {"", "NONE", "NO_TRADE"} else None
            ),
            "decision": "NO_TRADE",
            "status": "NO_TRADE",
        }
    return {
        "signal_state": "VALID_SIGNAL",
        "execution_state": "ELIGIBLE",
        "block_code": None,
        "decision": direction,
        "status": direction,
    }


def _row_from_score(
    score: dict[str, Any], *, strategy: str | None = None
) -> dict[str, Any]:
    factors = _factors(score)
    quality = int(score.get("trade_quality") or score.get("quality") or 0)
    confidence = int(score.get("ai_confidence") or score.get("confidence") or 0)
    reject = bool(score.get("reject"))
    direction = str(score.get("direction") or "NONE").upper()
    reason_early = (
        score.get("reject_reason")
        or score.get("reason")
        or score.get("summary")
        or score.get("blocking_gate")
    )
    # Min-lot blocks are execution constraints, not "missing signals".
    min_lot_block = _is_min_lot_constraint(str(reason_early or ""))
    _sniper_value = score.get("sniper_entry")
    sniper = _sniper_value if isinstance(_sniper_value, dict) else {}
    signal_action = str(
        score.get("signal_action")
        or (sniper.get("action") if isinstance(sniper, dict) else "")
        or ""
    ).upper()
    strategy_wait = _is_strategy_wait(
        reason=str(reason_early or ""),
        signal_action=signal_action,
        direction=direction,
        reject=reject,
    )
    if signal_action not in {"BUY", "SELL", "WAIT", "NO_TRADE"}:
        if min_lot_block and direction in {"BUY", "SELL"}:
            signal_action = direction
        elif strategy_wait:
            signal_action = "WAIT"
        elif direction in {"BUY", "SELL"} and not reject:
            signal_action = direction
        elif reject:
            signal_action = "NO_TRADE"
        else:
            signal_action = direction if direction in {"BUY", "SELL"} else "WAIT"
    # Keep BUY/SELL through execution blockers. Strategy WAIT is the operator signal.
    if min_lot_block and direction in {"BUY", "SELL"}:
        direction_out = direction
    elif strategy_wait:
        direction_out = "WAIT"
    else:
        direction_out = direction if direction in {"BUY", "SELL"} else "NONE"
    badge = _signal_badge(
        direction=direction_out,
        quality=quality,
        confidence=confidence,
        reject=False if direction_out in {"BUY", "SELL", "WAIT"} else reject,
    )
    if min_lot_block and direction in {"BUY", "SELL"}:
        badge = f"{direction} BLOCKED"
    elif strategy_wait:
        badge = "WAIT"
    elif reject and direction_out in {"BUY", "SELL"}:
        badge = f"{direction_out} BLOCKED"
    _indicators_value = score.get("indicators")
    indicators = _indicators_value if isinstance(_indicators_value, dict) else {}
    momentum = int(
        score.get("momentum")
        or factors.get("momentum")
        or factors.get("momentum_score")
        or 0
    )
    structure = int(
        score.get("structure")
        or score.get("structure_score")
        or factors.get("structure")
        or factors.get("structure_score")
        or 0
    )
    trend = str(
        score.get("trend")
        or factors.get("trend")
        or factors.get("h1_bias")
        or score.get("mtf_alignment")
        or "—"
    )
    atr = _first_present(
        score.get("atr"),
        factors.get("atr"),
        score.get("atr_pct"),
        indicators.get("atr"),
    )
    spread = _first_present(
        score.get("spread"),
        factors.get("spread"),
        score.get("spread_score"),
        indicators.get("spread"),
    )
    liquidity = _first_present(
        score.get("liquidity"),
        factors.get("liquidity"),
        factors.get("liquidity_sweep"),
    )
    risk = score.get("risk") or factors.get("risk") or score.get("risk_pct")
    rr = _first_present(
        score.get("rr"),
        score.get("expected_rr"),
        score.get("reward_risk"),
        factors.get("rr"),
    )
    hold = (
        score.get("expected_hold")
        or score.get("expected_hold_time")
        or score.get("hold_minutes")
        or factors.get("expected_hold")
    )
    price = _first_present(
        score.get("price"),
        score.get("mid"),
        score.get("bid"),
        score.get("ask"),
        indicators.get("mid"),
        indicators.get("bid"),
    )
    reason = score.get("reject_reason") or score.get("reason") or score.get("summary")
    operator_reason = _operator_signal_reason(
        signal_action=(
            direction_out if direction_out in {"BUY", "SELL", "WAIT"} else signal_action
        ),
        reason=str(reason or reason_early or ""),
        sniper=sniper if isinstance(sniper, dict) else None,
    )
    explanation = (
        score.get("ai_explanation")
        or score.get("explanation")
        or score.get("reasoning")
        or operator_reason
        or reason
    )
    exec_cls = _execution_classification(
        direction=direction if direction in {"BUY", "SELL"} else direction_out,
        reject=reject,
        reason=str(reason or reason_early or ""),
        quality=quality,
        confidence=confidence,
        signal_action=signal_action,
    )
    eligibility_trace = (
        score.get("eligibility_trace")
        if isinstance(score.get("eligibility_trace"), dict)
        else None
    )
    if (
        eligibility_trace
        and str(eligibility_trace.get("eligibility_status") or "").upper() == "FAIL"
        and not exec_cls.get("block_code")
    ):
        exec_cls = dict(exec_cls)
        exec_cls["block_code"] = str(
            eligibility_trace.get("first_failed_code")
            or eligibility_trace.get("eligibility_reason")
            or "NO_ELIGIBLE_SETUP"
        )
        exec_cls["execution_state"] = "NOT_ELIGIBLE"
    buy_score = int(score.get("buy_score") or score.get("bullish_score") or 0)
    sell_score = int(score.get("sell_score") or score.get("bearish_score") or 0)
    opportunity_score = score.get("opportunity_score")
    confluence = score.get("confluence")
    detail = {
        "structure": structure,
        "bos": factors.get("bos") or score.get("bos"),
        "choch": factors.get("choch") or score.get("choch"),
        "order_block": factors.get("order_block") or score.get("order_block"),
        "fvg": factors.get("fvg") or score.get("fvg"),
        "liquidity": liquidity,
        "trend": trend,
        "momentum": momentum,
        "atr": atr,
        "spread": spread,
        "risk": risk,
        "bid": score.get("bid"),
        "ask": score.get("ask"),
        "tick_time": score.get("tick_time") or score.get("server_time"),
        "quote_age_seconds": score.get("quote_age_seconds"),
        "bullish_score": buy_score,
        "bearish_score": sell_score,
        "opportunity_score": opportunity_score,
        "ai_confidence": confidence,
        "confluence": confluence,
        "bias": direction if direction in {"BUY", "SELL"} else None,
        "signal_action": signal_action,
        "sniper": sniper,
        "why_buy": score.get("why_buy") or factors.get("why_buy"),
        "why_sell": score.get("why_sell") or factors.get("why_sell"),
        "buy_components": score.get("buy_components")
        or (sniper.get("buy_components") if isinstance(sniper, dict) else None),
        "sell_components": score.get("sell_components")
        or (sniper.get("sell_components") if isinstance(sniper, dict) else None),
        "why_no_trade": reason if reject else score.get("why_no_trade"),
        "signal_state": exec_cls["signal_state"],
        "execution_state": exec_cls["execution_state"],
        "block_code": exec_cls["block_code"],
        "raw_factors": factors,
    }
    probability = (
        round((quality * 0.55 + confidence * 0.45), 1)
        if (not reject or min_lot_block)
        else 0.0
    )
    test_synthetic = bool(
        score.get("test_synthetic")
        or str(score.get("strategy") or "").upper() == "TEST_SYNTHETIC"
        or str(score.get("strategy_id") or "").upper() == "TEST_SYNTHETIC"
    )
    signal_id = score.get("signal_id")
    out_badge = f"TEST {badge}" if test_synthetic else badge
    return {
        "symbol": str(score.get("symbol") or "").upper(),
        "direction": direction_out,
        "badge": out_badge,
        "current_price": price,
        "confidence": confidence,
        "quality": quality,
        "momentum": momentum,
        "structure": structure,
        "trend": trend,
        "atr": atr,
        "spread": spread,
        "liquidity": liquidity,
        "risk": risk,
        "rr": rr,
        "expected_hold": hold,
        "time_generated": score.get("as_of") or score.get("scored_at") or _now_iso(),
        "session": score.get("session") or _session(),
        "strategy": strategy
        or score.get("strategy_id")
        or score.get("strategy")
        or "scalping",
        "probability": probability,
        "reasoning": str(operator_reason or reason or explanation or "")[:500] or None,
        "ai_explanation": str(explanation or operator_reason or reason or "")[:2000]
        or None,
        "reject": reject,
        "test_synthetic": test_synthetic,
        "signal_id": signal_id,
        "signal_state": exec_cls["signal_state"],
        "execution_state": exec_cls["execution_state"],
        "block_code": exec_cls["block_code"],
        "decision": exec_cls["decision"],
        "status": exec_cls["status"],
        "bullish_score": buy_score,
        "bearish_score": sell_score,
        "opportunity_score": opportunity_score,
        "opportunity_threshold": score.get("opportunity_threshold") or 70,
        "confluence": confluence,
        "first_blocker": (
            exec_cls["block_code"]
            if (reject or direction_out in {"WAIT", "NO_TRADE"})
            else None
        ),
        "pipeline": _pipeline_snapshot(
            decision=str(exec_cls["decision"] or direction_out),
            block_code=exec_cls["block_code"],
            sniper=sniper if isinstance(sniper, dict) else None,
            quote_age_seconds=score.get("quote_age_seconds"),
            tick_time=score.get("tick_time"),
            market_data_live=score.get("market_data_live"),
            buy_score=buy_score,
            sell_score=sell_score,
            opportunity_score=opportunity_score,
            opportunity_threshold=score.get("opportunity_threshold") or 70,
            order_status=score.get("order_status") or score.get("fill_status"),
            order_ticket=score.get("order_ticket") or score.get("ticket"),
            score_breakdown=(
                score.get("score_breakdown")
                if isinstance(score.get("score_breakdown"), dict)
                else None
            ),
            opportunity_audit=(
                score.get("opportunity_audit")
                if isinstance(score.get("opportunity_audit"), dict)
                else None
            ),
            candidate=direction if direction in {"BUY", "SELL"} else "NONE",
            spread=spread,
            atr=atr,
            market_regime=score.get("market_regime") or factors.get("volatility"),
            setup_state=score.get("setup_state")
            or (sniper.get("setup_state") if isinstance(sniper, dict) else None),
            opportunity_gate=score.get("opportunity_gate"),
            entry=score.get("entry"),
            stop_loss=score.get("stop_loss") or score.get("original_stop"),
            take_profit=score.get("take_profit"),
            sniper_tier=(
                sniper.get("sniper_tier") if isinstance(sniper, dict) else None
            )
            or score.get("sniper_tier"),
            entry_state=(
                sniper.get("entry_state") if isinstance(sniper, dict) else None
            )
            or score.get("entry_state"),
            operator_regime=score.get("operator_regime"),
            zone_timeframe=(
                sniper.get("zone_timeframe") if isinstance(sniper, dict) else None
            ),
            atr_timeframe=(
                sniper.get("atr_timeframe") if isinstance(sniper, dict) else None
            ),
            zone_atr=(sniper.get("zone_atr") if isinstance(sniper, dict) else None)
            or (sniper.get("atr_used") if isinstance(sniper, dict) else None),
            entry_state_chase=(
                (sniper.get("chase") or {}).get("entry_state")
                if isinstance(sniper, dict) and isinstance(sniper.get("chase"), dict)
                else None
            ),
            normalized_extension=(
                sniper.get("normalized_extension") if isinstance(sniper, dict) else None
            ),
            eligibility_trace=eligibility_trace,
        ),
        "detail": detail,
        "gauges": {
            "confidence": confidence,
            "quality": quality,
            "momentum": momentum,
            "rr": float(rr) if isinstance(rr, (int, float)) else None,
        },
    }


def _pipeline_snapshot(
    *,
    decision: str,
    block_code: str | None,
    sniper: dict[str, Any] | None,
    quote_age_seconds: Any,
    tick_time: Any,
    market_data_live: Any,
    buy_score: int,
    sell_score: int,
    opportunity_score: Any,
    opportunity_threshold: Any,
    order_status: Any = None,
    order_ticket: Any = None,
    score_breakdown: dict[str, Any] | None = None,
    opportunity_audit: dict[str, Any] | None = None,
    candidate: str = "NONE",
    spread: Any = None,
    atr: Any = None,
    market_regime: Any = None,
    setup_state: Any = None,
    opportunity_gate: Any = None,
    entry: Any = None,
    stop_loss: Any = None,
    take_profit: Any = None,
    sniper_tier: Any = None,
    entry_state: Any = None,
    operator_regime: Any = None,
    zone_timeframe: Any = None,
    atr_timeframe: Any = None,
    zone_atr: Any = None,
    entry_state_chase: Any = None,
    normalized_extension: Any = None,
    eligibility_trace: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Observe-only gate strip. Never invents Risk/Safety/OMS PASS on WAIT."""
    code = str(block_code or "").upper()
    action = str(decision or "").upper()
    execution_codes = {
        "RISK_BLOCK",
        "SAFETY_BLOCK",
        "OMS_BLOCK",
        "MIN_LOT_CONSTRAINT",
        "MIN_LOT_INFEASIBLE",
        "MIN_LOT_EXCEEDS_RISK_BUDGET",
        "SYMBOL_ROUTING_BLOCK",
        "PORTFOLIO_BLOCK",
    }
    eligibility_abort_codes = {
        "NO_ELIGIBLE_SETUP",
        "NO_EXECUTABLE_FOCUS",
        "NO_EXECUTABLE_SYMBOL",
        "SETUP_NOT_READY",
        "OPPORTUNITY_SCORE_BELOW_THRESHOLD",
        "DIRECTION_NONE",
        "SYMBOL_COOLDOWN_ACTIVE",
        "SYMBOL_UNIVERSE_MISMATCH",
        "PORTFOLIO_EXTRA_REJECT",
        "WAITING_NEXT_CYCLE",
    }
    reached_risk = code in execution_codes or (
        action in {"BUY", "SELL"}
        and code not in eligibility_abort_codes
        and not code.startswith("WAIT_")
    )
    age: float | None
    try:
        age = float(quote_age_seconds) if quote_age_seconds is not None else None
    except (TypeError, ValueError):
        age = None
    if market_data_live is False:
        data = "STALE"
    elif age is None:
        data = "LIVE" if tick_time or market_data_live else "UNKNOWN"
    elif age > 120:
        data = "STALE"
    else:
        data = "LIVE"
    sniper_passed = bool(sniper and sniper.get("passed"))
    if sniper_passed:
        sniper_state = "READY"
    elif sniper:
        sniper_state = "WAIT"
    else:
        sniper_state = "NOT_RUN"
    not_reached = "NOT_REACHED"
    risk_state = not_reached
    safety_state = not_reached
    oms_state = not_reached
    if reached_risk:
        if code in {
            "RISK_BLOCK",
            "MIN_LOT_CONSTRAINT",
            "MIN_LOT_INFEASIBLE",
            "MIN_LOT_EXCEEDS_RISK_BUDGET",
        }:
            risk_state = "BLOCK"
        else:
            risk_state = "READY"
        if code == "SAFETY_BLOCK":
            safety_state = "BLOCK"
        elif code not in {
            "RISK_BLOCK",
            "MIN_LOT_CONSTRAINT",
            "MIN_LOT_INFEASIBLE",
            "MIN_LOT_EXCEEDS_RISK_BUDGET",
        }:
            safety_state = "READY"
        if code == "OMS_BLOCK":
            oms_state = "BLOCK"
        elif action in {"BUY", "SELL"} and code not in execution_codes:
            oms_state = "READY"
    optimizer_state = not_reached
    if reached_risk and risk_state == "READY" and safety_state != "BLOCK":
        optimizer_state = "READY"
    health_code = code in {"EXECUTION_HEALTH_DEGRADED", "HEALTH_DEGRADED"}
    burst_code = code in {
        "EXECUTION_REJECT_BURST",
        "REJECT_BURST",
        "ENTRY_BURST",
        "AMBIGUOUS_ORDER_BURST",
        "EXECUTION_FAILURE_BURST",
    }
    if health_code and action in {"BUY", "SELL"}:
        risk_state = "READY"
        safety_state = "READY"
        optimizer_state = not_reached
        oms_state = not_reached
    if burst_code and action in {"BUY", "SELL"}:
        risk_state = "READY"
        safety_state = "READY"
        optimizer_state = not_reached
        oms_state = not_reached
    fill = str(order_status or "").upper()
    execution_lifecycle = None
    if fill in {"FILLED", "PARTIAL", "PARTIALLY_FILLED"}:
        execution_lifecycle = "FILLED"
    elif order_ticket:
        execution_lifecycle = "ORDER_SENT"
    elif action in {"BUY", "SELL"} and sniper_passed and code not in execution_codes:
        execution_lifecycle = "EXECUTION_READY"
    broker_state = not_reached
    mt5_state = not_reached
    if execution_lifecycle == "FILLED":
        broker_state = "ACK"
        mt5_state = "FILLED"
    elif execution_lifecycle == "ORDER_SENT":
        broker_state = "SUBMITTED"
        mt5_state = "PENDING"
    cand = str(candidate or "NONE").upper()
    if cand not in {"BUY", "SELL"}:
        cand = "NONE"
    take = action in {"BUY", "SELL"} and sniper_passed and code not in execution_codes
    if health_code and action in {"BUY", "SELL"}:
        blocker_category = "EXECUTION_HEALTH"
        execution_stage = "EXECUTION_HEALTH"
    elif burst_code and action in {"BUY", "SELL"}:
        blocker_category = "EXECUTION_REJECT_BURST"
        execution_stage = "EXECUTION_REJECT_BURST"
    elif not take and not reached_risk:
        blocker_category = "STRATEGY"
        execution_stage = "DECISION"
    elif code in eligibility_abort_codes:
        blocker_category = "ELIGIBILITY"
        execution_stage = "SCANNER"
    elif risk_state == "BLOCK":
        blocker_category = "RISK"
        execution_stage = "RISK"
    elif safety_state == "BLOCK":
        blocker_category = "SAFETY"
        execution_stage = "SAFETY"
    elif oms_state == "BLOCK":
        blocker_category = "OMS"
        execution_stage = "OMS"
    else:
        blocker_category = None
        execution_stage = None
    pillars = sniper.get("pillars") if isinstance(sniper, dict) else None
    return {
        "market": "OPEN" if market_data_live is not False else "UNKNOWN",
        "data": data,
        "data_age_seconds": age,
        "tick_time": tick_time,
        "market_data_valid": data == "LIVE",
        "buy_score": buy_score,
        "sell_score": sell_score,
        "candidate": cand,
        "opportunity_score": opportunity_score,
        "opportunity_threshold": opportunity_threshold,
        "opportunity_gate": (
            "PASS"
            if opportunity_gate == "PASS"
            or (
                opportunity_score is not None
                and opportunity_threshold is not None
                and _safe_int(opportunity_score) >= _safe_int(opportunity_threshold)
            )
            else "WAIT"
        ),
        "setup_state": str(
            setup_state
            or (
                "TAKE"
                if take
                else ((sniper or {}).get("setup_state") if sniper else None) or "WAIT"
            )
        ),
        "entry": entry,
        "stop": stop_loss,
        "target": take_profit,
        "score_breakdown": dict(score_breakdown or {}),
        "opportunity_audit": dict(opportunity_audit or {}),
        "structure_score_xy": _xy((opportunity_audit or {}).get("structure")),
        "liquidity_score_xy": _xy((opportunity_audit or {}).get("liquidity")),
        "zone_score_xy": _xy((opportunity_audit or {}).get("zone")),
        "displacement_score_xy": _xy((opportunity_audit or {}).get("displacement")),
        "timing_score_xy": _xy((opportunity_audit or {}).get("timing")),
        "rr_score_xy": _xy((opportunity_audit or {}).get("rr")),
        "freshness": (str((opportunity_audit or {}).get("freshness") or "") or None),
        "h1_context": "context-only",
        "decision": action,
        "final_decision": "TAKE" if take else "WAIT",
        "first_blocker": code or None,
        "sniper": sniper_state,
        "risk": risk_state,
        "safety": safety_state,
        "optimizer": optimizer_state,
        "optimizer_status": optimizer_state,
        "oms_status": oms_state,
        "blocker_category": blocker_category,
        "execution_stage": execution_stage,
        "blocker_reason": code or None,
        "forwarded_to_oms": bool(order_ticket)
        or execution_lifecycle in {"ORDER_SENT", "FILLED"},
        "ticket": order_ticket,
        "eligibility_status": (
            str((eligibility_trace or {}).get("eligibility_status") or "") or None
        ),
        "eligibility_reason": (
            str((eligibility_trace or {}).get("eligibility_reason") or "") or None
        ),
        "failed_predicates": list(
            (eligibility_trace or {}).get("failed_predicates") or []
        ),
        "passed_predicates": list(
            (eligibility_trace or {}).get("passed_predicates") or []
        ),
        "candidate_signal_id": (eligibility_trace or {}).get("candidate_signal_id"),
        "candidate_setup_id": (eligibility_trace or {}).get("candidate_setup_id"),
        "optimizer_reason": (eligibility_trace or {}).get("optimizer_reason"),
        "oms": oms_state,
        "broker": broker_state,
        "mt5": mt5_state,
        "execution_lifecycle": execution_lifecycle,
        "spread": spread,
        "atr": atr,
        "volatility_regime": market_regime,
        "market_regime": str(operator_regime or market_regime or "") or None,
        "sniper_tier": str(sniper_tier).upper() if sniper_tier else None,
        "entry_state": str(entry_state or entry_state_chase or "") or None,
        "zone_timeframe": zone_timeframe,
        "atr_timeframe": atr_timeframe,
        "zone_atr": zone_atr,
        "normalized_extension": normalized_extension,
        "original_stop": stop_loss,
        "original_invalidation": stop_loss,
        "chase_distance": (sniper or {}).get("chase_distance") if sniper else None,
        "fvg_age_bars": (sniper or {}).get("fvg_age_bars") if sniper else None,
        "buy_components": (
            dict(sniper.get("buy_components") or {})
            if isinstance(sniper, dict)
            and isinstance(sniper.get("buy_components"), dict)
            else {}
        ),
        "sell_components": (
            dict(sniper.get("sell_components") or {})
            if isinstance(sniper, dict)
            and isinstance(sniper.get("sell_components"), dict)
            else {}
        ),
        "independent_evidence": (
            list(sniper.get("independent_evidence") or [])
            if isinstance(sniper, dict)
            else []
        ),
        "confluence_class": (
            str(sniper.get("confluence_class") or "") or None
            if isinstance(sniper, dict)
            else None
        ),
        "setup_family": (
            str(sniper.get("setup_family") or "") or None
            if isinstance(sniper, dict)
            else None
        ),
        "stale_zone_ignored": (
            bool(sniper.get("stale_zone_ignored"))
            if isinstance(sniper, dict) and sniper.get("stale_zone_ignored") is not None
            else None
        ),
        "directional_edge": (
            sniper.get("directional_edge") if isinstance(sniper, dict) else None
        ),
        "edge_margin": sniper.get("edge_margin") if isinstance(sniper, dict) else None,
        "ltf_buy_score": (
            sniper.get("ltf_buy_score") if isinstance(sniper, dict) else None
        ),
        "ltf_sell_score": (
            sniper.get("ltf_sell_score") if isinstance(sniper, dict) else None
        ),
        "buy_families": (
            sniper.get("buy_families") if isinstance(sniper, dict) else None
        ),
        "sell_families": (
            sniper.get("sell_families") if isinstance(sniper, dict) else None
        ),
        "structure_timeframe": (
            sniper.get("structure_timeframe") if isinstance(sniper, dict) else None
        ),
        "entry_timeframe": (
            sniper.get("entry_timeframe") if isinstance(sniper, dict) else None
        ),
        "signal_age_ms": (
            sniper.get("signal_age_ms") if isinstance(sniper, dict) else None
        ),
        "zone_age_ms": sniper.get("zone_age_ms") if isinstance(sniper, dict) else None,
        "bars_since_structure_event": (
            sniper.get("bars_since_structure_event")
            if isinstance(sniper, dict)
            else None
        ),
        "bos": (
            bool(pillars.get("structure_confirmation"))
            if isinstance(pillars, dict)
            else None
        ),
        "liquidity_event": (
            bool(pillars.get("liquidity_event")) if isinstance(pillars, dict) else None
        ),
        "entry_zone": (
            bool(pillars.get("entry_zone")) if isinstance(pillars, dict) else None
        ),
        "not_chasing": (
            bool(pillars.get("not_chasing")) if isinstance(pillars, dict) else None
        ),
    }


def _attach_execution_observability(
    pipe: dict[str, Any],
    last: dict[str, Any],
    *,
    symbol: str | None = None,
) -> None:
    """Expose genuine-execution flags. Never paints WAIT as a broker reject."""
    mcd = last.get("market_context_diagnostics")
    obs: dict[str, Any] = {}
    if isinstance(mcd, dict) and isinstance(mcd.get("execution_observability"), dict):
        obs = dict(mcd["execution_observability"])
    else:
        from app.domain.institutional_trading.phase_a.execution_reject import (
            execution_observability,
        )

        obs = execution_observability(
            abort_reason=last.get("abort_reason") or pipe.get("first_blocker"),
            forwarded_to_oms=bool(last.get("forwarded_to_oms")),
            oms_submit_called=bool(
                last.get("oms_message") or last.get("broker_retcode") is not None
            ),
            reject_reason=str(last.get("oms_message") or last.get("detail") or "")
            or None,
        )
    for key in (
        "execution_attempted",
        "oms_reached",
        "broker_reached",
        "mt5_reached",
        "broker_retcode",
        "mt5_retcode",
        "reject_source",
        "reject_reason",
        "reject_timestamp",
        "counted_toward_reject_burst",
    ):
        if key in {"broker_retcode", "mt5_retcode"}:
            val = obs.get(key)
            if val is None:
                val = last.get(key)
            if val is None:
                val = pipe.get(key)
            if val is not None:
                pipe[key] = val
            continue
        if key in obs:
            pipe[key] = obs.get(key)
        elif key in last and last.get(key) is not None:
            pipe[key] = last.get(key)
    live_burst = None
    try:
        from app.domain.institutional_trading.ai_scalping.live_health import (
            get_live_health_monitor,
        )

        live_burst = get_live_health_monitor().reject_burst_observability(symbol)
    except Exception:
        live_burst = None
    _phase_a_burst_value = pipe.get("reject_burst")
    phase_a_burst = (
        _phase_a_burst_value if isinstance(_phase_a_burst_value, dict) else None
    )
    if not isinstance(phase_a_burst, dict):
        try:
            from app.domain.institutional_trading.phase_a import get_phase_a_plane

            phase_a_burst = get_phase_a_plane().burst.snapshot().get("reject_burst")
        except Exception:
            phase_a_burst = None
    if isinstance(live_burst, dict):
        merged = dict(live_burst)
        if isinstance(phase_a_burst, dict):
            merged["phase_a"] = phase_a_burst
        pipe["reject_burst"] = merged
        pipe["reject_burst_count"] = live_burst.get("reject_burst_count")
        pipe["reject_burst_window_seconds"] = live_burst.get(
            "reject_burst_window_seconds"
        )
        last_ev = live_burst.get("last_execution_reject") or {}
        if (
            isinstance(last_ev, dict)
            and last_ev.get("at")
            and not pipe.get("reject_timestamp")
        ):
            pipe["reject_timestamp"] = last_ev.get("at")
    elif isinstance(phase_a_burst, dict):
        pipe["reject_burst"] = phase_a_burst
        pipe["reject_burst_count"] = phase_a_burst.get("count")
        pipe["reject_burst_window_seconds"] = phase_a_burst.get("window")


def _overlay_last_ite_cycle(
    row: dict[str, Any],
    last: dict[str, Any] | None,
) -> dict[str, Any]:
    """Bind Signal Center to the authoritative ITE cycle.

    Scanner TAKE + inferred OMS READY must not hide RISK_REJECTED / no ticket.
    """
    if not isinstance(last, dict) or not isinstance(row, dict):
        return row
    try:
        from app.application.services.research_execution_bridge import (
            overlay_cycle_matches_row,
        )

        if not overlay_cycle_matches_row(row, last):
            return row
    except Exception:
        logger.exception("overlay_cycle_symbol_match_failed")
        return row
    forwarded = bool(last.get("forwarded_to_oms"))
    blocked = last.get("execution_blocked")
    if not isinstance(blocked, dict):
        blocked = {}
        mcd = last.get("market_context_diagnostics")
        if isinstance(mcd, dict) and isinstance(mcd.get("execution_blocked"), dict):
            blocked = mcd["execution_blocked"]
    abort = str(blocked.get("reason_code") or last.get("abort_reason") or "").upper()
    human = str(
        blocked.get("human_reason")
        or last.get("oms_message")
        or last.get("detail")
        or last.get("abort_reason")
        or ""
    )
    if not human:
        reasons = last.get("decision_reasons") or last.get("risk_reasons")
        if isinstance(reasons, (list, tuple)):
            human = "; ".join(str(r) for r in reasons if str(r).strip())
    hay = f"{abort} {human} {last.get('oms_message') or ''}".upper()
    if "MAX_POSITION" in hay or "POSITIONS PER SYMBOL" in hay:
        abort = "MAX_POSITIONS_REACHED"
    if "EXECUTION_REJECT_BURST" in hay or (
        "REJECT_BURST" in hay and "RISK_REJECT" not in hay
    ):
        abort = "EXECUTION_REJECT_BURST"
    pipe = dict(row.get("pipeline") or {})
    if str(pipe.get("execution_lifecycle") or "").upper() == "FILLED":
        return row
    # Research BUY/SELL is not ITE TAKE. Last-cycle WAIT must not paint
    # EXECUTION_BLOCKED over a research QUALIFIED row.
    cycle_action = (
        str(last.get("decision_action") or last.get("action") or "").strip().upper()
    )
    cycle_outcome = str(last.get("cycle_outcome") or "").strip().lower()
    wait_action = cycle_action in {
        "WAIT",
        "NO_TRADE",
        "WATCH",
        "NONE",
        "HOLD",
    } or cycle_action.startswith("WAIT")
    wait_abort = abort.startswith("WAIT") or abort in {
        "NO_ELIGIBLE_SETUP",
        "NO_EXECUTABLE_SYMBOL",
        "NO_EXECUTABLE_FOCUS",
        "WAITING_NEXT_CYCLE",
        "SETUP_NOT_READY",
    }
    wait_outcome = cycle_outcome in {
        "waiting",
        "waiting_next_cycle",
        "no_eligible_setup",
        "no_snapshot",
    } or cycle_outcome.startswith("wait")
    hard_abort = abort in {
        "RISK_REJECTED",
        "SAFETY_BLOCKED",
        "KILL_SWITCH",
        "OMS_REJECTED",
        "MT5_REJECTED",
        "ORDER_SEND_ERROR",
        "MIN_LOT_CONSTRAINT",
        "MIN_LOT_INFEASIBLE",
        "MIN_LOT_EXCEEDS_RISK_BUDGET",
        "DAILY_LOSS_BLOCK",
        "EXECUTION_REJECT_BURST",
        "DECISION_HASH_UNVERIFIED",
        "EXECUTION_HEALTH_DEGRADED",
        "HEALTH_DEGRADED",
        "MAX_POSITIONS_REACHED",
        "OPTIMIZER_BLOCK",
        "EXECUTION_OPTIMIZER_DEFER",
        "SPREAD_UNACCEPTABLE",
        "SELF_PROTECTION",
        "EXECUTION_TIMEOUT",
        "MT5_NOT_READY",
    } or any(
        tok in abort
        for tok in (
            "RISK_REJECT",
            "SAFETY_BLOCK",
            "OMS_REJECT",
            "MT5_REJECT",
            "BROKER_REJECT",
            "KILL_SWITCH",
            "MIN_LOT",
            "DAILY_LOSS",
            "REJECT_BURST",
            "HASH_UNVERIFIED",
            "HEALTH_DEGRADED",
            "MAX_POSITION",
            "OPTIMIZER",
        )
    )
    strategy_wait = (wait_action or wait_abort or wait_outcome) and not hard_abort
    if strategy_wait and not forwarded:
        not_reached = "NOT_REACHED"
        pipe["risk"] = not_reached
        pipe["safety"] = not_reached
        pipe["optimizer"] = not_reached
        pipe["oms"] = not_reached
        pipe["broker"] = not_reached
        pipe["mt5"] = not_reached
        if abort:
            pipe["abort_reason"] = abort
            row["waiting_reason"] = human or abort
        row["pipeline"] = pipe
        return row
    pipe_decision = str(
        pipe.get("final_decision") or pipe.get("setup_state") or ""
    ).upper()
    take = cycle_action in {"BUY", "SELL", "TAKE"} or pipe_decision in {
        "BUY",
        "SELL",
        "TAKE",
    }
    mcd_early = last.get("market_context_diagnostics")
    if not isinstance(mcd_early, dict):
        mcd_early = {}
    if take and (
        "DAILY LOSS" in hay
        or "DAILY_LOSS" in hay
        or mcd_early.get("daily_loss_exceeded") is True
    ):
        abort = "DAILY_LOSS_BLOCK"
    if "EXECUTION_REJECT_BURST" in hay or (
        "REJECT_BURST" in hay and "RISK_REJECT" not in hay
    ):
        abort = "EXECUTION_REJECT_BURST"
    ticket = last.get("mt5_ticket")
    if forwarded and ticket:
        pipe["oms"] = "READY"
        pipe["broker"] = "SUBMITTED"
        pipe["mt5"] = "PENDING"
        pipe["execution_lifecycle"] = "ORDER_SENT"
        pipe["forwarded_to_oms"] = True
        pipe["ticket"] = ticket
        _attach_execution_observability(
            pipe,
            last,
            symbol=str(row.get("symbol") or "") or None,
        )
        row["pipeline"] = pipe
        row["execution_state"] = "ORDER_SENT"
        return row
    # WAIT never reached OMS. A later manage-only last_cycle
    # (NO_EXECUTABLE_SYMBOL) must not paint OMS BLOCK over strategy WAIT.
    if not take:
        return row
    if forwarded and not abort:
        pipe["oms"] = "READY"
        pipe["execution_lifecycle"] = "EXECUTING"
        pipe["forwarded_to_oms"] = True
        _attach_execution_observability(
            pipe,
            last,
            symbol=str(row.get("symbol") or "") or None,
        )
        row["pipeline"] = pipe
        return row
    if not abort:
        abort = "UNKNOWN_EXECUTION_ERROR"
        human = human or "TAKE reached Risk/Safety/OMS with no MT5 ticket"
    from app.domain.institutional_trading.operations.execution_chain_log import (
        bridge_abort_stage,
    )

    stage = str(blocked.get("stage") or "").upper()
    if abort == "DAILY_LOSS_BLOCK":
        stage = "RISK"
    elif abort == "EXECUTION_REJECT_BURST":
        stage = "EXECUTION_REJECT_BURST"
    elif (
        abort in {"EXECUTION_HEALTH_DEGRADED", "HEALTH_DEGRADED"}
        or abort == "DECISION_HASH_UNVERIFIED"
        or "DECISION_HASH_UNVERIFIED" in abort
    ):
        stage = "EXECUTION_HEALTH"
    elif not stage:
        stage = bridge_abort_stage(abort)
    not_reached = "NOT_REACHED"
    pipe["first_blocker"] = abort
    pipe["execution_lifecycle"] = "EXECUTION_BLOCKED"
    pipe["forwarded_to_oms"] = bool(forwarded)
    pipe["ticket"] = None
    if last.get("broker_retcode") is not None:
        pipe["broker_retcode"] = last.get("broker_retcode")
    if stage == "RISK":
        pipe["risk"] = "BLOCK"
        pipe["safety"] = not_reached
        pipe["optimizer"] = not_reached
        pipe["oms"] = not_reached
        pipe["broker"] = not_reached
        pipe["mt5"] = not_reached
    elif stage == "SAFETY":
        pipe["risk"] = "READY"
        pipe["safety"] = "BLOCK"
        pipe["optimizer"] = not_reached
        pipe["oms"] = not_reached
        pipe["broker"] = not_reached
        pipe["mt5"] = not_reached
    elif stage == "OPTIMIZER":
        pipe["risk"] = "READY"
        pipe["safety"] = "READY"
        pipe["optimizer"] = "WAIT"
        pipe["oms"] = not_reached
        pipe["broker"] = not_reached
        pipe["mt5"] = not_reached
    elif stage == "EXECUTION_HEALTH" or abort in {
        "EXECUTION_HEALTH_DEGRADED",
        "HEALTH_DEGRADED",
        "DECISION_HASH_UNVERIFIED",
        "HASH_STORE_UNAVAILABLE",
    }:
        pipe["risk"] = "READY"
        pipe["safety"] = "READY"
        pipe["optimizer"] = not_reached
        pipe["oms"] = not_reached
        pipe["broker"] = not_reached
        pipe["mt5"] = not_reached
        pipe["blocker_category"] = "EXECUTION_HEALTH"
        pipe["execution_stage"] = "EXECUTION_HEALTH"
    elif stage == "EXECUTION_REJECT_BURST" or abort in {
        "EXECUTION_REJECT_BURST",
        "REJECT_BURST",
        "ENTRY_BURST",
        "AMBIGUOUS_ORDER_BURST",
        "EXECUTION_FAILURE_BURST",
    }:
        pipe["risk"] = "READY"
        pipe["safety"] = "READY"
        pipe["optimizer"] = not_reached
        pipe["oms"] = not_reached
        pipe["broker"] = not_reached
        pipe["mt5"] = not_reached
        pipe["blocker_category"] = "EXECUTION_REJECT_BURST"
        pipe["execution_stage"] = "EXECUTION_REJECT_BURST"
        pipe["oms_status"] = not_reached
        pipe["broker_status"] = not_reached
        pipe["mt5_status"] = not_reached
        try:
            from app.domain.institutional_trading.phase_a import get_phase_a_plane

            burst_snap = get_phase_a_plane().burst.snapshot()
            pipe["reject_burst"] = burst_snap.get("reject_burst")
        except Exception:
            pipe["reject_burst"] = None
    elif stage in {"ELIGIBILITY", "DECISION", "STRATEGY", "MARKET", "SCANNER"}:
        pipe["oms"] = not_reached
        pipe["broker"] = not_reached
        pipe["mt5"] = not_reached
        scanner_abort = (
            abort
            in {
                "NO_ELIGIBLE_SETUP",
                "NO_EXECUTABLE_SYMBOL",
                "NO_EXECUTABLE_FOCUS",
                "WAITING_NEXT_CYCLE",
                "SYMBOL_COOLDOWN_ACTIVE",
                "SYMBOL_UNIVERSE_MISMATCH",
                "PORTFOLIO_EXTRA_REJECT",
            }
            or stage == "SCANNER"
        )
        if scanner_abort:
            pipe["risk"] = not_reached
            pipe["safety"] = not_reached
            pipe["optimizer"] = not_reached
    elif stage == "BROKER":
        pipe["oms"] = "READY"
        pipe["broker"] = "BLOCK"
        pipe["mt5"] = not_reached
    else:
        pipe["oms"] = "BLOCK"
        pipe["broker"] = not_reached
        pipe["mt5"] = not_reached
    row["pipeline"] = pipe
    row["first_blocker"] = abort
    row["block_code"] = abort
    row["execution_state"] = "EXECUTION_BLOCKED"
    row["status"] = abort
    if human:
        row["reasoning"] = human[:500]
        pipe["blocker_reason"] = human[:500]
    if abort == "MAX_POSITIONS_REACHED" and str(
        pipe.get("decision") or row.get("direction") or ""
    ).upper() in {"BUY", "SELL", "TAKE"}:
        pipe["final_decision"] = "TAKE"
        pipe["setup_state"] = "TAKE"
        row["status"] = "MAX_POSITIONS_REACHED"
    if abort == "DAILY_LOSS_BLOCK" and str(
        pipe.get("decision") or row.get("direction") or ""
    ).upper() in {"BUY", "SELL", "TAKE"}:
        pipe["final_decision"] = "TAKE"
        pipe["setup_state"] = "TAKE"
        row["status"] = "DAILY_LOSS_BLOCK"
    mcd = last.get("market_context_diagnostics")
    if isinstance(mcd, dict):
        for key in (
            "capacity_used",
            "capacity_max",
            "capacity_available",
            "capacity_label",
            "scale_in_eligible",
            "scale_in_block_reason",
            "open_directions",
            "quantforg_positions",
            "mt5_positions",
            "position_tickets",
            "daily_loss_pct",
            "daily_loss_limit_pct",
            "daily_loss_exceeded",
            "daily_loss_session_day",
            "daily_loss_resets_at",
            "daily_pnl",
        ):
            if mcd.get(key) is not None:
                row[key] = mcd[key]
                pipe[key] = mcd[key]
    _attach_execution_observability(
        pipe,
        last,
        symbol=str(row.get("symbol") or pipe.get("symbol") or "") or None,
    )
    row["pipeline"] = pipe
    row["rejection_reason"] = human[:500] if stage == "RISK" and human else abort
    row["rejection_stage"] = stage
    row["rejected_at"] = _now_iso()
    row["rejection_timestamp"] = row["rejected_at"]
    return row


def _merge_score_row(prev: dict[str, Any], incoming: dict[str, Any]) -> dict[str, Any]:
    merged = dict(prev)
    for key, value in incoming.items():
        if not _present(value):
            continue
        if not _present(merged.get(key)):
            merged[key] = value
            continue
        if key in {"trade_quality", "quality", "ai_confidence", "confidence"}:
            try:
                if int(value) >= int(merged.get(key) or 0):
                    merged[key] = value
            except (TypeError, ValueError):
                merged[key] = value
            continue
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            nested = dict(merged[key])
            nested.update({k: v for k, v in value.items() if _present(v)})
            merged[key] = nested
            continue
        if isinstance(value, list) and isinstance(merged.get(key), list):
            if len(value) >= len(merged[key]):
                merged[key] = value
            continue
        merged[key] = value
    return merged


def _scores_from_scan(scan: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    # Slim NOC rows first; richer portfolio/score rows overlay missing fields.
    for key in ("noc_rows", "ranked", "rows", "scores", "opportunity_ranked"):
        block = scan.get(key)
        if isinstance(block, list):
            for item in block:
                if isinstance(item, dict) and item.get("symbol"):
                    rows.append(item)
    best: dict[str, dict[str, Any]] = {}
    for row in rows:
        sym = str(row.get("symbol") or "").upper()
        if not sym:
            continue
        incoming = dict(row)
        incoming["symbol"] = sym
        prev = best.get(sym)
        best[sym] = incoming if prev is None else _merge_score_row(prev, incoming)
    return list(best.values())


def _honest_numeric(value: Any) -> Any:
    if value in (None, "", "UNKNOWN", "UNAVAILABLE", "—"):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _promote_pipeline_trade_levels(row: dict[str, Any]) -> dict[str, Any]:
    """Expose existing pipeline entry/SL/TP/opportunity on the signal row.

    Does not invent values — copies only what the pipeline already computed.
    """
    _pipe_value = row.get("pipeline")
    pipe = _pipe_value if isinstance(_pipe_value, dict) else {}
    if row.get("entry") in (None, "", "UNKNOWN"):
        entry = _honest_numeric(pipe.get("entry") or pipe.get("entry_price"))
        if entry is not None:
            row["entry"] = entry
            row["entry_candidate"] = entry
    if row.get("stop_loss") in (None, "", "UNKNOWN") and row.get("stop") in (
        None,
        "",
        "UNKNOWN",
    ):
        stop = _honest_numeric(
            pipe.get("stop") or pipe.get("stop_loss") or pipe.get("sl")
        )
        if stop is not None:
            row["stop"] = stop
            row["stop_loss"] = stop
            row["SL_candidate"] = stop
    if row.get("take_profit") in (None, "", "UNKNOWN") and row.get("target") in (
        None,
        "",
        "UNKNOWN",
    ):
        take = _honest_numeric(
            pipe.get("target") or pipe.get("take_profit") or pipe.get("tp")
        )
        if take is not None:
            row["target"] = take
            row["take_profit"] = take
            row["TP_candidate"] = take
    if row.get("opportunity_score") in (None, "", "UNKNOWN"):
        opp = pipe.get("opportunity_score")
        if isinstance(opp, (int, float)):
            row["opportunity_score"] = opp
    if row.get("rr") in (None, "", "UNKNOWN") and row.get("RR") in (
        None,
        "",
        "UNKNOWN",
    ):
        rr = _honest_numeric(
            pipe.get("rr") or pipe.get("RR") or pipe.get("risk_reward")
        )
        if rr is not None:
            row["rr"] = rr
            row["RR"] = rr
    return row


def _signal_type_from_row(row: dict[str, Any]) -> str | None:
    raw = (
        str(
            row.get("signal_type")
            or row.get("entry_type")
            or row.get("order_type")
            or ""
        )
        .strip()
        .upper()
    )
    if raw in {"MARKET", "LIMIT", "STOP"}:
        return raw
    return None


def _price_rr(direction: str, entry: Any, stop: Any, take: Any) -> float | None:
    from decimal import Decimal, InvalidOperation

    from app.domain.institutional_trading.live_trading_control import (
        price_reward_risk,
    )

    try:
        values = [Decimal(str(v)) for v in (entry, stop, take)]
    except (InvalidOperation, ValueError, TypeError):
        return None
    rr = price_reward_risk(direction, *values)
    return round(float(rr), 2) if rr is not None else None


def _row_from_research_opportunity(row: dict[str, Any]) -> dict[str, Any]:
    """Map market-universe opportunity / research signal into desk contract."""
    sym = str(row.get("broker_symbol") or row.get("symbol") or "").upper()
    direction = str(row.get("direction") or "NONE").upper()
    if direction not in {"BUY", "SELL", "WAIT"}:
        direction = "NONE"
    opp = row.get("opportunity_score")
    if opp is None:
        opp = row.get("opportunity")
    edge = row.get("directional_edge")
    if edge is None:
        edge = row.get("edge")
    rr = row.get("RR") if row.get("RR") not in (None, "UNKNOWN") else row.get("rr")
    entry = row.get("entry_candidate")
    if entry in (None, "UNKNOWN"):
        entry = row.get("entry") or row.get("entry_price")
    stop = row.get("SL_candidate")
    if stop in (None, "UNKNOWN"):
        stop = (
            row.get("sl_candidate")
            or row.get("stop_loss")
            or row.get("sl")
            or row.get("stop")
        )
    take = row.get("TP_candidate")
    if take in (None, "UNKNOWN"):
        take = (
            row.get("tp_candidate")
            or row.get("take_profit")
            or row.get("tp")
            or row.get("target")
        )
    price_rr = _price_rr(direction, entry, stop, take)
    if price_rr is not None:
        # The row's own entry/SL/TP win over a model-projected RR.
        rr = price_rr
    price = row.get("price")
    if price in (None, "UNKNOWN"):
        price = row.get("mid") or row.get("last") or row.get("last_price")
    bid = row.get("bid") if row.get("bid") not in (None, "UNKNOWN") else None
    ask = row.get("ask") if row.get("ask") not in (None, "UNKNOWN") else None
    if price in (None, "UNKNOWN") and bid is not None and ask is not None:
        try:
            price = (float(bid) + float(ask)) / 2.0
        except (TypeError, ValueError):
            price = None
    signal_type = _signal_type_from_row(row)
    quality = _safe_int(opp, 0) if isinstance(opp, (int, float)) else 0
    confidence = _safe_int(edge, 0) if isinstance(edge, (int, float)) else 0
    badge = _signal_badge(
        direction=direction if direction in {"BUY", "SELL", "WAIT"} else "NONE",
        quality=quality,
        confidence=confidence,
        reject=False,
    )
    as_of_raw = (
        row.get("features_as_of")
        or row.get("timestamp")
        or row.get("as_of")
        or row.get("data_timestamp")
        or row.get("market_timestamp")
    )
    as_of = str(as_of_raw) if as_of_raw not in (None, "", "UNKNOWN") else _now_iso()
    return {
        "symbol": sym,
        "canonical_symbol": row.get("canonical_symbol") or sym,
        "broker_symbol": row.get("broker_symbol") or sym,
        "direction": direction if direction in {"BUY", "SELL", "WAIT"} else "NONE",
        "badge": badge,
        "quality": quality if isinstance(opp, (int, float)) else None,
        "confidence": confidence if isinstance(edge, (int, float)) else None,
        "opportunity_score": opp if isinstance(opp, (int, float)) else None,
        "directional_edge": edge if isinstance(edge, (int, float)) else None,
        "rr": _honest_numeric(rr),
        "RR": _honest_numeric(rr),
        "entry": _honest_numeric(entry),
        "entry_candidate": _honest_numeric(entry),
        "stop": _honest_numeric(stop),
        "stop_loss": _honest_numeric(stop),
        "SL_candidate": _honest_numeric(stop),
        "target": _honest_numeric(take),
        "take_profit": _honest_numeric(take),
        "TP_candidate": _honest_numeric(take),
        "price": _honest_numeric(price),
        "mid": _honest_numeric(price),
        "bid": _honest_numeric(bid),
        "ask": _honest_numeric(ask),
        "signal_type": signal_type,
        "entry_type": signal_type,
        "asset_class": str(row.get("asset_class") or "OTHER").lower(),
        "session": row.get("session"),
        "market_regime": (
            (row.get("evidence") or {}).get("REGIME")
            if isinstance(row.get("evidence"), dict)
            else row.get("regime")
        ),
        "regime": (
            (row.get("evidence") or {}).get("REGIME")
            if isinstance(row.get("evidence"), dict)
            else row.get("regime")
        ),
        "research_rank_score": row.get("research_rank_score"),
        "board_status": row.get("board_status"),
        "qualified_research": row.get("qualified_research"),
        "as_of": as_of,
        "time_generated": as_of,
        "freshness": row.get("data_freshness") or row.get("freshness"),
        "data_state": row.get("data_state") or row.get("data_quality"),
        "reasoning": row.get("reason") or row.get("blocker"),
        "ai_explanation": row.get("reason") or row.get("explanation"),
        "setup_state": row.get("setup_state") or row.get("setup"),
        "structure_score": row.get("structure_score"),
        "momentum_score": row.get("momentum_score"),
        "volatility_score": row.get("volatility_score"),
        "zone_score": row.get("zone_score"),
        "liquidity_score": row.get("liquidity_score"),
        "invalidation": row.get("invalidation")
        or (
            (row.get("evidence") or {}).get("INVALIDATION")
            if isinstance(row.get("evidence"), dict)
            else None
        ),
        "evidence": (
            row.get("evidence") if isinstance(row.get("evidence"), dict) else {}
        ),
        "blocker": row.get("blocker") or row.get("first_authoritative_blocker"),
        "research_only": True,
        "authorizes_trade": False,
        "kind": "RESEARCH_SIGNAL",
        "source_layer": "market_universe_research",
        "pipeline": {
            "directional_edge": edge if isinstance(edge, (int, float)) else None,
            "setup_state": row.get("setup_state"),
            "market_regime": (
                (row.get("evidence") or {}).get("REGIME")
                if isinstance(row.get("evidence"), dict)
                else row.get("regime")
            ),
            "structure_score": row.get("structure_score"),
            "momentum_score": row.get("momentum_score"),
            "volatility_score": row.get("volatility_score"),
            "final_decision": "WAIT",
            "forwarded_to_oms": False,
            "research_can_execute": False,
            "ALLOW_LIVE_PROMOTION": False,
        },
    }


def _research_universe_feed() -> dict[str, Any]:
    """Load cached market-universe research; soft-build when cache empty."""
    try:
        from app.application.services.market_universe_service import (
            MarketUniverseService,
            get_last_market_universe_snapshot,
            resolve_runtime_mt5_adapter,
        )

        snap = get_last_market_universe_snapshot()
        if snap is None:
            adapter, diag = resolve_runtime_mt5_adapter()
            snap = MarketUniverseService().snapshot(
                refresh=False,
                mt5_adapter=adapter,
                adapter_resolution=diag,
            )
        return snap if isinstance(snap, dict) else {}
    except Exception:
        logger.exception("signal_center_research_universe_unavailable")
        return {}


def _merge_research_into_signals(
    signals: list[dict[str, Any]],
    *,
    research_snap: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Prefer research board rows for multi-symbol coverage; keep scan rows."""
    meta: dict[str, Any] = {
        "research_source": "market_universe",
        "catalogue_source": research_snap.get("catalogue_source"),
        "research_stage": research_snap.get("research_stage"),
        "symbols_scanned": None,
        "research_signal_n": None,
        "scanner_status": "UNKNOWN",
    }
    obs = research_snap.get("observability")
    if isinstance(obs, dict):
        meta["symbols_scanned"] = obs.get("symbols_scored")
        meta["research_signal_n"] = obs.get("research_signal_count")
        if obs.get("catalogue_source") == "LIVE_BROKER":
            meta["scanner_status"] = "ACTIVE"
        elif obs.get("catalogue_source") in {"UNAVAILABLE", "ERROR", "MOCK"}:
            meta["scanner_status"] = "UNAVAILABLE"
    board = research_snap.get("opportunity_board")
    board_rows = []
    if isinstance(board, dict):
        board_rows = [
            r
            for r in (board.get("live_ranked") or board.get("rows") or [])
            if isinstance(r, dict)
        ]
    rs = research_snap.get("research_signals")
    if isinstance(rs, dict) and not board_rows:
        board_rows = [r for r in (rs.get("signals") or []) if isinstance(r, dict)]
        if isinstance(rs.get("n"), int):
            meta["research_signal_n"] = rs.get("n")
        elif rs.get("n") == "UNAVAILABLE":
            meta["scanner_status"] = "UNAVAILABLE"
            meta["research_signal_n"] = None

    if not board_rows:
        if meta["scanner_status"] == "UNKNOWN" and research_snap:
            meta["scanner_status"] = (
                "NO_ACTIVE_SIGNALS"
                if research_snap.get("catalogue_source") == "LIVE_BROKER"
                else meta["scanner_status"]
            )
        return signals, meta

    by_sym: dict[str, dict[str, Any]] = {}
    for row in signals:
        sym = str(row.get("symbol") or "").upper()
        if sym:
            by_sym[sym] = row
    for raw in board_rows:
        projected = _row_from_research_opportunity(raw)
        sym = str(projected.get("symbol") or "").upper()
        if not sym:
            continue
        existing = by_sym.get(sym)
        if existing is None:
            by_sym[sym] = projected
            continue
        # Enrich scan row with research fields without inventing values.
        for key in (
            "opportunity_score",
            "directional_edge",
            "rr",
            "RR",
            "entry",
            "entry_candidate",
            "stop",
            "stop_loss",
            "SL_candidate",
            "target",
            "take_profit",
            "TP_candidate",
            "price",
            "mid",
            "bid",
            "ask",
            "signal_type",
            "entry_type",
            "research_rank_score",
            "session",
            "regime",
            "market_regime",
            "asset_class",
            "freshness",
            "data_state",
            "canonical_symbol",
            "broker_symbol",
            "reasoning",
            "ai_explanation",
            "kind",
            "research_only",
            "authorizes_trade",
            "as_of",
            "time_generated",
            "evidence",
            "structure_score",
            "momentum_score",
            "volatility_score",
            "zone_score",
            "liquidity_score",
            "blocker",
            "board_status",
            "qualified_research",
            "invalidation",
            "setup_state",
        ):
            if key == "qualified_research":
                if projected.get("qualified_research") is True:
                    existing["qualified_research"] = True
                continue
            if key == "board_status":
                projected_status = projected.get("board_status")
                if projected_status not in (None, "", "UNKNOWN"):
                    existing["board_status"] = projected_status
                continue
            if existing.get(key) in (None, "", "UNKNOWN") and projected.get(
                key
            ) not in (None, "", "UNKNOWN"):
                existing[key] = projected[key]
        by_sym[sym] = existing
    meta["scanner_status"] = "ACTIVE"
    if meta["symbols_scanned"] is None:
        meta["symbols_scanned"] = len(by_sym)
    return list(by_sym.values()), meta


def list_live_signals(
    *,
    q: str = "",
    direction: str | None = None,
    asset_class: str | None = None,
    strong_only: bool = False,
    high_confidence: bool = False,
    enabled_only: bool = True,
    active_only: bool = False,
) -> dict[str, Any]:
    from app.application.services.trend_live_executor import trend_live_enabled

    if trend_live_enabled():
        # QuantForg 2.0: the Signals page shows the live trend strategy.
        try:
            from app.application.services.trend_signal_feed import (
                signal_center_payload,
            )

            payload = signal_center_payload()
            if direction and payload.get("items"):
                wanted = direction.strip().upper()
                payload["items"] = [
                    i for i in payload["items"] if i.get("direction") == wanted
                ]
            return payload
        except Exception:
            logger.exception("trend_signal_center_failed")
    scan = get_last_multi_asset_scan() or {}
    prefs = load_preferences()
    enabled = set(enabled_symbols_ordered(prefs)) if enabled_only else set()
    # If operator has never saved prefs, show all scan symbols (backward compatible).
    manage_active = bool(prefs)

    scores = _scores_from_scan(scan)
    scan_trace = (
        scan.get("eligibility_trace")
        if isinstance(scan.get("eligibility_trace"), dict)
        else None
    )
    if scan_trace:
        for score in scores:
            score.setdefault("eligibility_trace", scan_trace)
            score.setdefault("eligibility_status", scan_trace.get("eligibility_status"))
            score.setdefault("eligibility_reason", scan_trace.get("eligibility_reason"))
    as_of = str(scan.get("as_of") or _now_iso())
    strategy = None
    try:
        _best_value = scan.get("best")
        best = _best_value if isinstance(_best_value, dict) else {}
        strategy = best.get("strategy_id") or best.get("strategy")
    except Exception:
        strategy = None

    from app.domain.institutional_trading.ai_scalping.asset_class import (
        desk_symbol_code,
    )

    def _enabled_match(sym: str) -> bool:
        """Desk-aware: prefs for XAUUSD also show catalogue XAUUSD_I rows."""
        if not enabled:
            return True
        if sym in enabled:
            return True
        desk = desk_symbol_code(sym)
        if desk and desk in enabled:
            return True
        return any(desk_symbol_code(e) == desk for e in enabled if desk)

    signals: list[dict[str, Any]] = []
    for score in scores:
        sym = str(score.get("symbol") or "").upper()
        if not sym:
            continue
        if manage_active and enabled_only and enabled and not _enabled_match(sym):
            continue
        score = dict(score)
        score.setdefault("as_of", as_of)
        score.setdefault("session", scan.get("session") or _session())
        row = _row_from_score(score, strategy=strategy)
        desk = desk_symbol_code(sym)
        pref = prefs.get(sym) or (prefs.get(desk) if desk else None) or {}
        row["asset_class"] = str(pref.get("asset_class") or "other")
        # Explicit empty-state for NO_TRADE so UI never looks "broken".
        # Preserve MIN_LOT_CONSTRAINT execution blocks (valid signal, blocked).
        if row.get("block_code") in {
            "MIN_LOT_CONSTRAINT",
            "MIN_LOT_EXCEEDS_RISK_BUDGET",
        }:
            row.setdefault("decision", "EXECUTION_BLOCKED")
            row.setdefault("status", str(row.get("block_code") or "MIN_LOT_CONSTRAINT"))
        elif not row.get("direction") or str(row.get("direction")).upper() in {
            "",
            "NONE",
            "NO_TRADE",
        }:
            row.setdefault("decision", "NO_TRADE")
            row.setdefault("status", "NO_TRADE")
        signals.append(row)

    research_snap = _research_universe_feed()
    signals, research_meta = _merge_research_into_signals(
        signals, research_snap=research_snap
    )
    research_as_of = str(research_snap.get("as_of") or "")
    if research_as_of:
        as_of = research_as_of

    catalogue_src = str(
        research_meta.get("catalogue_source")
        or research_snap.get("catalogue_source")
        or ""
    ).upper()
    # Only treat explicit broker-down sources as catalogue_down.
    # Empty catalogue_source means research feed did not attach metadata yet;
    # live-scan WAIT/BUY/SELL rows must still surface (do not treat "" as down).
    catalogue_down = catalogue_src in {"UNAVAILABLE", "ERROR", "MOCK"}

    # Enrich with latest strategy diagnostics when scan empty for a symbol.
    # Never invent a ghost signal while the broker catalogue is down.
    if not signals and not catalogue_down:
        try:
            snap = get_strategy_diagnostics_store().snapshot(limit=40)
            latest = snap.get("latest") if isinstance(snap, dict) else None
            if isinstance(latest, dict) and latest.get("symbol"):
                signals.append(
                    _row_from_score(
                        {
                            "symbol": latest.get("symbol"),
                            "direction": latest.get("decision_action")
                            or latest.get("action")
                            or "NONE",
                            "trade_quality": (
                                (latest.get("quality") or {}).get("score")
                                if isinstance(latest.get("quality"), dict)
                                else latest.get("quality")
                            ),
                            "ai_confidence": (
                                (latest.get("confluence") or {}).get("score")
                                if isinstance(latest.get("confluence"), dict)
                                else latest.get("confluence")
                            ),
                            "reject": str(latest.get("cycle_outcome") or "")
                            .upper()
                            .find("EXEC")
                            < 0,
                            "reason": (
                                (latest.get("rejection") or {}).get("primary_label")
                                if isinstance(latest.get("rejection"), dict)
                                else None
                            ),
                            "explanation": latest.get("explain"),
                            "as_of": latest.get("recorded_at") or as_of,
                        }
                    )
                )
        except Exception:
            logger.exception("signal_center_diagnostics_fallback_failed")

    if catalogue_down:
        # Drop NONE/DISCOVERED/zero-score ghosts; keep real BUY/SELL/WAIT with scores.
        def _honest_while_catalogue_down(s: Any) -> bool:
            if not isinstance(s, dict):
                return False
            direction = str(s.get("direction") or "").upper()
            if direction not in {"BUY", "SELL", "WAIT"}:
                return False
            opp = s.get("opportunity_score")
            if isinstance(opp, bool) or not isinstance(opp, (int, float)):
                return False
            return float(opp) > 0

        signals = [s for s in signals if _honest_while_catalogue_down(s)]
        if research_meta.get("scanner_status") != "UNAVAILABLE":
            research_meta["scanner_status"] = "UNAVAILABLE"

    last_cycle = None
    open_symbols: list[str] = []
    try:
        from app.application.services.institutional_ite_runtime import get_ite_runtime

        runtime = get_ite_runtime()
        if runtime is not None:
            st = runtime.status() or {}
            raw_last = st.get("last_cycle")
            last_cycle = raw_last if isinstance(raw_last, dict) else None
            try:
                from app.domain.institutional_trading.operations import (
                    quantforg_position_cap as _q2142,
                )

                engine_position_rows = _q2142.engine_position_rows
                quantforg_open_symbols = _q2142.quantforg_open_symbols

                open_symbols = sorted(
                    quantforg_open_symbols(
                        engine_position_rows(runtime.position_management.engine)
                    )
                )
            except Exception:
                open_symbols = []
    except Exception:
        last_cycle = None
    if last_cycle:
        signals = [_overlay_last_ite_cycle(s, last_cycle) for s in signals]

    auth = {
        "live_trading_state": "DISABLED",
        "orders_may_submit": False,
        "live_authorization": "LIVE_DISABLED",
        "research_can_execute": False,
    }
    research_focus: list[str] = []
    from app.application.services.research_execution_bridge import (
        is_active_signal_card,
        live_authorization_snapshot,
        research_live_focus_symbols,
        signal_card_lifecycle,
        signal_execution_status,
    )

    try:
        auth = live_authorization_snapshot()
        research_focus = research_live_focus_symbols()
    except Exception:
        logger.exception("signal_center_live_authorization_failed")

    scan_eligible: list[str] = []
    try:
        scan_snap = get_last_multi_asset_scan() or {}
        scan_eligible = [
            str(s).strip().upper()
            for s in (scan_snap.get("eligible_symbols") or [])
            if str(s).strip()
        ]
    except Exception:
        scan_eligible = []

    for row in signals:
        if not isinstance(row, dict):
            continue
        _promote_pipeline_trade_levels(row)
        status = signal_execution_status(
            row,
            live_state=str(auth.get("live_trading_state") or ""),
            orders_ok=bool(auth.get("orders_may_submit")),
            research_focus=research_focus,
            open_symbols=open_symbols,
        )
        row["execution_status"] = status
        card = signal_card_lifecycle(
            row,
            execution_status=status,
            scan_eligible=scan_eligible,
        )
        row["signal_lifecycle"] = card["lifecycle"]
        row["card_status"] = card["card_status"]
        if card.get("reason") and not row.get("block_code"):
            row["block_code"] = card["reason"]
        row["waiting_reason"] = card.get("reason") or None
        if str(card["card_status"]).upper() in {"REJECTED", "EXPIRED", "CANCELLED"}:
            row["rejection_reason"] = (
                row.get("rejection_reason") or card.get("reason") or status
            )
            row["rejection_stage"] = row.get("rejection_stage") or status
            row.setdefault("rejected_at", _now_iso())
            row["rejection_timestamp"] = row.get("rejected_at")
        forwarded = bool(
            (row.get("pipeline") or {}).get("forwarded_to_oms")
            if isinstance(row.get("pipeline"), dict)
            else False
        )
        ticket_n = 0
        try:
            raw_ticket = (
                (row.get("pipeline") or {}).get("ticket")
                if isinstance(row.get("pipeline"), dict)
                else row.get("ticket")
            )
            ticket_n = int(raw_ticket) if raw_ticket not in (None, "", "0", 0) else 0
        except (TypeError, ValueError):
            ticket_n = 0
        row["lifecycle_trace"] = {
            "SIGNAL_CREATED": True,
            "SIGNAL_QUALIFIED": bool(
                row.get("qualified_research")
                or str(row.get("board_status") or "").upper() == "QUALIFIED"
                or str((row.get("pipeline") or {}).get("final_decision") or "").upper()
                == "TAKE"
            ),
            "EXECUTION_ELIGIBLE": status == "LIVE_ELIGIBLE",
            "EXECUTION_HANDOFF": forwarded or status == "LIVE_ELIGIBLE",
            "OMS_SUBMITTED": forwarded,
            "OMS_ACCEPTED": forwarded and ticket_n <= 0 and status == "ORDER_SUBMITTED",
            "OMS_REJECTED": str(card["lifecycle"]).upper() == "OMS_REJECTED",
            "MT5_SUBMIT": forwarded,
            "MT5_ACCEPTED": ticket_n > 0,
            "MT5_REJECTED": str(card["lifecycle"]).upper()
            in {"BROKER_REJECTED", "EXECUTION_ERROR"},
            "TICKET_CONFIRMED": ticket_n > 0,
            "FINAL_STATUS": card["card_status"],
            "stage": row.get("rejection_stage") or status,
            "reason": card.get("reason") or row.get("rejection_reason"),
            "symbol": row.get("symbol"),
            "signal_id": row.get("signal_id"),
            "timestamp": row.get("rejected_at") or row.get("as_of") or _now_iso(),
        }
        row["live_eligible"] = status == "LIVE_ELIGIBLE"
        row["kind"] = (
            "LIVE_OPPORTUNITY"
            if status not in {"RESEARCH_ONLY", "EXPIRED"}
            else "RESEARCH_SIGNAL"
        )
        if status != "ORDER_SUBMITTED" and status != "POSITION_OPEN":
            row["would_submit_order"] = False
        row["authorizes_trade"] = False

    if active_only:
        signals = [s for s in signals if is_active_signal_card(s)]

    try:
        from app.domain.trading.gold_only import gold_only_enabled, is_gold_symbol

        if gold_only_enabled():
            signals = [
                s
                for s in signals
                if is_gold_symbol(str(s.get("symbol") or s.get("broker_symbol") or ""))
            ]
    except Exception:  # noqa: S110  # policy import is best-effort
        pass

    qn = (q or "").strip().upper()
    if qn:
        signals = [s for s in signals if qn in s["symbol"]]
    if direction:
        d = direction.strip().upper()
        if d in {"BUY", "SELL", "NONE", "WAIT", "NO_TRADE", "NO TRADE"}:
            if d in {"NO_TRADE", "NO TRADE"}:
                signals = [s for s in signals if s["badge"] == "No Trade"]
            elif d == "WAIT":
                signals = [s for s in signals if s["badge"] == "WAIT"]
            else:
                signals = [s for s in signals if s["direction"] == d]
    if asset_class:
        ac = asset_class.strip().lower()
        if ac not in {"all", "*"}:
            signals = [
                s for s in signals if str(s.get("asset_class") or "").lower() == ac
            ]
    if strong_only:
        signals = [
            s
            for s in signals
            if s["badge"] in {"STRONG BUY", "STRONG SELL", "BUY", "SELL"}
        ]
    if high_confidence:
        signals = [s for s in signals if int(s.get("confidence") or 0) >= 80]

    signals.sort(
        key=lambda s: (
            0 if s["direction"] in {"BUY", "SELL"} else 1,
            -(
                float(s["research_rank_score"])
                if isinstance(s.get("research_rank_score"), (int, float))
                else -1.0
            ),
            -int(s.get("quality") or 0),
            -int(s.get("confidence") or 0),
            s["symbol"],
        )
    )

    buy_n = sum(1 for s in signals if s["direction"] == "BUY")
    sell_n = sum(1 for s in signals if s["direction"] == "SELL")
    wait_n = sum(
        1
        for s in signals
        if s["direction"] == "WAIT" or str(s.get("badge") or "") == "WAIT"
    )
    none_n = sum(1 for s in signals if s["badge"] == "No Trade")
    confs = [int(s["confidence"]) for s in signals if s.get("confidence") is not None]
    quals = [int(s["quality"]) for s in signals if s.get("quality") is not None]
    all_prefs = load_preferences()
    test_synthetic = (
        bool(scan.get("test_synthetic"))
        or str(scan.get("source") or "").upper() == "TEST_SYNTHETIC"
    )
    rolling = _rolling_signal_metrics()
    _hourly_value = rolling.get("hourly")
    hourly = _hourly_value if isinstance(_hourly_value, dict) else {}
    last_take = None
    last_fill = None
    for item in signals:
        _pipe_value = item.get("pipeline")
        pipe = _pipe_value if isinstance(_pipe_value, dict) else {}
        if (
            last_take is None
            and str(pipe.get("final_decision") or "").upper() == "TAKE"
        ):
            last_take = {
                "symbol": item.get("symbol"),
                "direction": item.get("direction"),
                "setup_state": pipe.get("setup_state"),
                "blocker": item.get("first_blocker"),
            }
        if last_fill is None and str(pipe.get("mt5") or "").upper() == "FILLED":
            last_fill = {
                "symbol": item.get("symbol"),
                "direction": item.get("direction"),
                "ticket": pipe.get("ticket") or item.get("ticket"),
            }
    scan_universe = list(scan.get("universe") or [])
    research_n = research_meta.get("symbols_scanned")
    universe_size = (
        research_n
        if isinstance(research_n, int)
        else (len(scan_universe) if scan_universe else len(signals))
    )
    universe_label = (
        research_meta.get("catalogue_source")
        if research_meta.get("catalogue_source")
        else ("live_multi_asset_scan" if scan_universe else "UNAVAILABLE")
    )
    scanner_status = str(research_meta.get("scanner_status") or "UNKNOWN")
    if scanner_status == "UNKNOWN" and signals:
        scanner_status = "ACTIVE"
    elif scanner_status == "UNKNOWN" and not signals and not scan_universe:
        scanner_status = "UNAVAILABLE"
    elif (
        scanner_status in {"ACTIVE", "NO_ACTIVE_SIGNALS"}
        and scanner_status != "UNAVAILABLE"
        and not any(s["direction"] in {"BUY", "SELL"} for s in signals)
    ):
        scanner_status = "NO_ACTIVE_SIGNALS"
    research_analysis: dict[str, Any] = {}
    try:
        from app.application.services.research_analysis_worker import (
            get_research_analysis_health,
        )

        research_analysis = get_research_analysis_health()
    except Exception:
        research_analysis = {
            "status": "UNAVAILABLE",
            "authorizes_trade": False,
            "forwarded_to_oms": False,
        }
    skip_reasons: list[str] = []
    degraded = str(research_analysis.get("degraded_reason") or "")
    if degraded == "broker_catalogue_unavailable":
        skip_reasons.append(
            "Market data unavailable — Gateway offline or broker catalogue empty"
        )
    elif research_analysis.get("last_error"):
        skip_reasons.append(str(research_analysis.get("last_error"))[:200])
    if scanner_status == "NO_ACTIVE_SIGNALS" and not skip_reasons:
        skip_reasons.append("No qualifying XAUUSD BUY/SELL setup currently exists")
    try:
        from app.domain.trading.subsystem_status import build_subsystem_status
        from core.config.settings import get_settings

        settings = get_settings()
        gw_url = bool((getattr(settings, "mt5_gateway_base_url", None) or "").strip())
        cat = str(
            research_analysis.get("catalogue_source")
            or research_meta.get("catalogue_source")
            or ""
        ).upper()
        catalogue_live = cat == "LIVE_BROKER"
        subsystem_status = build_subsystem_status(
            gateway_url_configured=gw_url,
            gateway_online=catalogue_live,
            gateway_reachable=catalogue_live,
            worker_status=str(research_analysis.get("status") or ""),
            catalogue_source=cat,
            research_last_error=(
                str(research_analysis.get("last_error"))
                if research_analysis.get("last_error")
                else None
            ),
            signal_count=len(signals),
            execution_enabled=bool(getattr(settings, "execution_enabled", False)),
            gateway_execution_enabled=False,
            orders_may_submit=bool(auth.get("orders_may_submit")),
        )
    except Exception:
        subsystem_status = {
            "research": {
                "status": str(research_analysis.get("status") or "UNKNOWN"),
                "detail": research_analysis.get("last_error"),
            }
        }
    return {
        "as_of": as_of,
        "session": _session(),
        "source": (
            "TEST_SYNTHETIC"
            if test_synthetic
            else (
                "market_universe_research"
                if research_meta.get("catalogue_source")
                else "live_multi_asset_scan"
            )
        ),
        "fabricated": bool(test_synthetic),
        "test_synthetic": bool(test_synthetic),
        "signal_id": scan.get("signal_id"),
        "scan_note": scan.get("note") or research_snap.get("note"),
        "universe_size": universe_size,
        "scanner_status": scanner_status,
        "research_can_execute": auth.get(
            "research_can_execute", _research_can_execute()
        ),
        "orders_may_submit": bool(auth.get("orders_may_submit")),
        "live_trading_state": auth.get("live_trading_state"),
        "live_authorization": auth.get("live_authorization"),
        "allow_live_promotion": False,
        # Personal MT5 login is not required to call research APIs; live Gold
        # OHLC still needs the Windows Gateway broker catalogue today.
        "broker_required_for_research": False,
        "broker_catalogue_required_for_gold_md": True,
        "skip_reasons": skip_reasons,
        "subsystem_status": subsystem_status,
        "research_meta": research_meta,
        "research_analysis": research_analysis,
        "dashboard": {
            "total_symbols": universe_size,
            "enabled_symbols": len(enabled) if manage_active else universe_size,
            "buy_signals": buy_n,
            "sell_signals": sell_n,
            "wait": wait_n,
            "no_trade": none_n,
            "average_confidence": round(sum(confs) / len(confs), 1) if confs else None,
            "average_quality": round(sum(quals) / len(quals), 1) if quals else None,
            "managed_prefs": len(all_prefs),
            "universe": universe_label,
            "scanner_status": scanner_status,
            "research_analysis_status": research_analysis.get("status"),
            "scans_per_hour": hourly.get("scans_per_hour"),
            "candidates_per_hour": hourly.get("candidate_setups_per_hour"),
            "takes_per_hour": hourly.get("take_per_hour"),
            "executions_per_hour": hourly.get("executions_per_hour"),
            "SETUP_FORMING_per_hour": hourly.get("SETUP_FORMING_per_hour"),
            "SETUP_READY_per_hour": hourly.get("SETUP_READY_per_hour"),
            "CHASING_per_hour": hourly.get("CHASING_per_hour"),
            "STALE_per_hour": hourly.get("STALE_per_hour"),
            "CONFLICT_per_hour": hourly.get("CONFLICT_per_hour"),
            "WAIT_per_hour": hourly.get("WAIT_per_hour"),
            "Risk_blocks_per_hour": hourly.get("Risk_blocks_per_hour"),
            "Safety_blocks_per_hour": hourly.get("Safety_blocks_per_hour"),
            "OMS_submissions_per_hour": hourly.get("OMS_submissions_per_hour"),
            "Broker_submissions_per_hour": hourly.get("Broker_submissions_per_hour"),
            "MT5_tickets_per_hour": hourly.get("MT5_tickets_per_hour"),
            "setup_ready_count": hourly.get("setup_ready_count"),
            "take_count": hourly.get("take_count"),
            "WAIT_CHASE_count": hourly.get("WAIT_CHASE_count"),
            "last_valid_take": last_take,
            "last_executed_trade": last_fill,
        },
        "rolling": rolling,
        "count": len(signals),
        "items": signals,
    }


def get_signal(symbol: str) -> dict[str, Any] | None:
    code = (symbol or "").strip().upper()
    if not code:
        return None
    payload = list_live_signals(q=code, enabled_only=False, active_only=False)
    for item in payload.get("items") or []:
        if item.get("symbol") == code:
            found: dict[str, Any] = item
            return found
    return None
