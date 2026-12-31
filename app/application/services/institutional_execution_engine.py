"""Institutional Execution Engine — single observable order pipeline.

One path for prepare / check / submit / cancel / OMS actions.
Never bypasses EXECUTION_ENABLED. Never invents broker fills.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field, replace
from decimal import Decimal
from typing import Any
from uuid import UUID

from app.application.services.execution_gateway import ExecutionGateway
from app.application.services.execution_intelligence import ExecutionIntelligenceService
from app.application.services.execution_safety import ExecutionSafetyService
from app.application.services.live_account_risk_tracker import (
    LiveAccountRiskTracker,
    get_live_account_risk_tracker,
)
from app.application.services.mt5_order_validation import MT5OrderValidationService
from app.application.services.risk_engine import RiskCheckInput, RiskEngine
from app.domain.entities.execution_gateway import ExecutionResult
from app.domain.entities.execution_safety import ExecutionDecisionRecord
from app.domain.entities.mt5_order import OrderIntent
from app.domain.enums.execution import ExecutionDecision, ExecutionOutcome
from app.domain.enums.order import OrderSide, OrderType
from app.domain.enums.risk import PositionSizingMethod, RiskDecision
from app.domain.exceptions.base import ValidationError
from app.domain.execution_engine.journal import ExecutionJournalStore
from app.domain.execution_engine.pipeline import STAGE_TO_LIFECYCLE, PipelineStage
from app.domain.execution_engine.reasons import humanize_reason, humanize_reasons
from app.domain.institutional_trading.owner_live_limits import (
    evaluate_owner_entry,
    max_aggregate_risk_usd,
    max_planned_risk_usd,
    presend_owner_violations,
    price_unit_value,
    stop_shrink_violation,
)
from app.domain.institutional_trading.shadow_book import (
    get_shadow_book,
    persist_shadow_book,
    shadow_mode_enabled,
    utc_now as utc_now_shadow,
)
from app.domain.value_objects.mt5_order import (
    LotSize,
    MagicNumber,
    Slippage,
    StopLoss,
    TakeProfit,
)
from core.logging import get_logger

logger = get_logger(__name__)


def _default_oms_risk_engine() -> RiskEngine:
    """OMS RiskEngine consumes ITE MAX_DAILY_LOSS_PCT — never a parallel 5% cap."""
    from app.application.services.institutional_decision_pipeline import (
        oms_risk_engine_from_ite,
    )

    return oms_risk_engine_from_ite()


@dataclass
class PipelineStageRecord:
    stage: str
    status: str  # ok | failed | skipped | blocked
    reason: str
    elapsed_ms: float
    meta: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "stage": self.stage,
            "status": self.status,
            "reason": self.reason,
            "elapsed_ms": round(self.elapsed_ms, 3),
            "meta": dict(self.meta),
        }


@dataclass
class PipelineResult:
    """Observable outcome of one institutional pipeline run."""

    request_id: str
    action: str
    outcome: str
    message: str
    stages: list[PipelineStageRecord]
    rejection_reasons: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    checks: dict[str, bool] = field(default_factory=dict)
    calculated_risk: dict[str, object] = field(default_factory=dict)
    execution_result: ExecutionResult | None = None
    journal_entry: dict[str, Any] | None = None
    decision: str | None = None
    latency_ms: float = 0.0
    idempotent_replay: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "request_id": self.request_id,
            "action": self.action,
            "outcome": self.outcome,
            "message": self.message,
            "decision": self.decision,
            "stages": [s.to_dict() for s in self.stages],
            "rejection_reasons": list(self.rejection_reasons),
            "warnings": list(self.warnings),
            "checks": dict(self.checks),
            "calculated_risk": dict(self.calculated_risk),
            "execution": (
                self.execution_result.to_dict() if self.execution_result else None
            ),
            "journal_entry": self.journal_entry,
            "latency_ms": round(self.latency_ms, 3),
            "idempotent_replay": self.idempotent_replay,
        }


def parse_order_intent(
    *,
    symbol: str,
    side: str,
    order_type: str,
    volume: str,
    price: str | None = None,
    stop_loss: str | None = None,
    take_profit: str | None = None,
    slippage: int = 10,
    magic: int = 0,
    comment: str = "",
    position: int = 0,
    order_ticket: int = 0,
    oms_kind: str = "",
    plan_price: str | None = None,
) -> OrderIntent:
    from app.domain.trading.gold_only import (
        DISABLED_AUTONOMOUS_SYMBOL,
        DisabledAutonomousSymbolError,
        require_gold_trading_symbol,
    )

    try:
        # Hard Gold-only at order-intent boundary (not UI-only).
        symbol_u = require_gold_trading_symbol(symbol)
        return OrderIntent(
            symbol=symbol_u,
            side=OrderSide(side.strip().lower()),
            order_type=OrderType(order_type.strip().lower()),
            volume=LotSize.of(volume),
            price=Decimal(str(price)) if price else None,
            stop_loss=StopLoss.of(stop_loss) if stop_loss else None,
            take_profit=TakeProfit.of(take_profit) if take_profit else None,
            slippage=Slippage.of(slippage),
            magic=MagicNumber.of(magic),
            comment=comment,
            position=int(position or 0),
            order_ticket=int(order_ticket or 0),
            oms_kind=(oms_kind or "").strip().lower(),
            plan_price=Decimal(str(plan_price)) if plan_price else None,
        )
    except DisabledAutonomousSymbolError as exc:
        raise ValidationError(
            humanize_reason(str(exc)) if str(exc) else "Invalid order intent",
            code=DISABLED_AUTONOMOUS_SYMBOL,
            details={
                "error": str(exc),
                "code": DISABLED_AUTONOMOUS_SYMBOL,
                "component": "validation.intent",
                "symbol": symbol,
            },
        ) from exc
    except (ValidationError, ValueError) as exc:
        raise ValidationError(
            humanize_reason(str(exc)) if str(exc) else "Invalid order intent",
            details={"error": str(exc), "component": "validation.intent"},
        ) from exc


def mask_account_login(login: int | str | None) -> str | None:
    """Mask MT5 login for logs — never emit the full account number."""
    if login is None or login == "":
        return None
    text = str(login).strip()
    if not text:
        return None
    if len(text) <= 3:
        return "***"
    return f"{text[:2]}***{text[-2:]}"


def retcode_description(retcode: int | None) -> str | None:
    """Human MT5 retcode text. None when order_send was never called."""
    if retcode is None:
        return None
    try:
        from app.domain.entities.execution_gateway import map_retcode_to_outcome

        _, _, message = map_retcode_to_outcome(int(retcode))
        return message
    except (TypeError, ValueError):
        return None


def _opt_positive_decimal(value: object) -> Decimal | None:
    try:
        if value is None:
            return None
        parsed = Decimal(str(value))
    except (TypeError, ValueError, ArithmeticError):
        return None
    return parsed if parsed.is_finite() and parsed > 0 else None


def _ticks_from_symbol_info(info: object) -> tuple[Decimal | None, Decimal | None]:
    tick_size = _opt_positive_decimal(
        getattr(info, "trade_tick_size", None) or getattr(info, "tick_size", None)
    )
    tick_value = _opt_positive_decimal(
        getattr(info, "trade_tick_value", None) or getattr(info, "tick_value", None)
    )
    return tick_size, tick_value


def _is_manage_intent(intent: OrderIntent) -> bool:
    manage_kinds = {"sltp", "modify_sltp", "close", "partial_close"}
    return intent.oms_kind in manage_kinds or int(intent.position or 0) > 0


def _explicit_risk_reducing(intent: OrderIntent) -> bool:
    """Close / partial close / SLTP only. A position ticket alone is not enough."""
    return intent.oms_kind in {"sltp", "modify_sltp", "close", "partial_close"}


def _verified_protective(intent: OrderIntent, positions: list[Any]) -> bool:
    """True when the intent can only act on, never add to, an open trade.

    Entry limits (open positions, sizing, aggregate risk) are for new trades.
    A close must match the ticket, take the opposite side and not exceed its
    volume. A stop move was already measured against the owner cap by the
    safety gate.
    """
    if not _explicit_risk_reducing(intent):
        return False
    ticket = int(intent.position or 0)
    trade = next((p for p in positions if int(p.ticket) == ticket), None)
    if ticket <= 0 or trade is None:
        return False
    if intent.oms_kind in {"sltp", "modify_sltp"}:
        return bool(str(trade.side).lower() == intent.side.value)
    return bool(
        str(trade.side).lower() != intent.side.value
        and intent.volume.value <= trade.volume
    )


def broker_submit_block_reason(
    intent: OrderIntent,
    user_id: UUID | str | None = None,
) -> str | None:
    """Block broker submission. None means this intent may be sent.

    Kill switch armed, or an unreadable control plane, blocks every submit.
    orders_may_submit false blocks new entries and still allows an explicit
    risk-reducing close or stop update when the kill switch is confirmed clear.
    Phase 3: household emergency stops / risk allocate new entries only.
    """
    try:
        from app.domain.institutional_trading.execution.kill_switch import KillSwitch
        from app.domain.institutional_trading.operations.control_plane import (
            get_control_plane,
        )

        armed = bool(KillSwitch(plane=get_control_plane()).enabled)
    except Exception:
        return "KILL_SWITCH: control plane unreadable — broker submit blocked"
    if armed:
        return "KILL_SWITCH: kill switch armed — OMS receives nothing"
    if _explicit_risk_reducing(intent):
        return None
    try:
        from app.domain.institutional_trading.live_trading_control import (
            get_live_trading_controller,
            orders_may_submit,
        )

        allowed = orders_may_submit(get_live_trading_controller().snapshot_state())
    except Exception:
        return "AUTO_TRADING_BLOCKED: live controller unreadable — new entries blocked"
    if not allowed:
        return "AUTO_TRADING_BLOCKED: orders_may_submit is false — new entries blocked"
    # Phase 3 thin hook — household stops / allocate; fail-open on import errors.
    try:
        from app.domain.portfolio_household.risk_allocation import (
            household_new_entry_block_reason,
        )

        uid: UUID | None = None
        if isinstance(user_id, UUID):
            uid = user_id
        elif user_id:
            uid = UUID(str(user_id))
        hh_block = household_new_entry_block_reason(user_id=uid, intent=intent)
        if hh_block:
            return hh_block
    except Exception:
        # Fail-open on household hook errors; RiskEngine remains authoritative.
        return None
    return None


def order_attempt_execution_result(
    *,
    order_send_reached: bool,
    ticket: int | None,
    outcome: str,
    retcode: int | None,
    message: str,
) -> str:
    """Honest fill/fail label — never call a failed send a fill."""
    success = (outcome or "").strip().lower() in {"success", "filled", "done"}
    if success and ticket:
        return f"FILLED ticket={ticket}"
    if success and not ticket:
        return "OMS reported success without MT5 ticket"
    if order_send_reached:
        rc = f"retcode={retcode}" if retcode is not None else "retcode=null"
        return f"ORDER_SEND_FAILED {rc} {message}".strip()
    return f"NO BROKER ORDER WAS SUBMITTED: {message}".strip()


@dataclass
class InstitutionalExecutionEngine:
    """Single execution pipeline — validation → risk → gate → broker → journal."""

    gateway: ExecutionGateway
    safety: ExecutionSafetyService
    order_validation: MT5OrderValidationService
    intelligence: ExecutionIntelligenceService
    journal: ExecutionJournalStore
    risk_engine: RiskEngine = field(default_factory=_default_oms_risk_engine)
    risk_tracker: LiveAccountRiskTracker = field(
        default_factory=get_live_account_risk_tracker
    )
    gateway_name: str = "execution-gateway"
    broker_name: str = "mt5"

    def _observe(
        self,
        *,
        user_id: str,
        request_id: str,
        symbol: str,
        side: str,
        order_type: str,
        volume: str,
        stage: PipelineStage,
        reason: str,
        meta: dict[str, Any] | None = None,
    ) -> None:
        lifecycle = STAGE_TO_LIFECYCLE[stage]
        self.intelligence.observe(
            user_id=user_id,
            request_id=request_id,
            symbol=symbol,
            side=side,
            order_type=order_type,
            volume=volume,
            state=lifecycle.value,
            reason=reason,
            source="institutional_execution_engine",
            meta={"pipeline_stage": stage.value, **(meta or {})},
            force=True,
        )

    def _record_order_attempt(
        self,
        *,
        intent: OrderIntent,
        request: Any,
        constraints: Any,
        login: int | None,
        oms_result: str,
        execution_result: str,
        mt5_retcode: int | None,
        broker_comment: str,
        mt5_ticket: int | None,
        order_send_reached: bool,
    ) -> None:
        filling = ""
        tif = ""
        price = ""
        sl = ""
        tp = ""
        broker_symbol = intent.symbol
        if request is not None:
            filling = str(getattr(request, "type_filling", "") or "")
            tif = str(getattr(request, "type_time", "") or "")
            price = str(getattr(request, "price", "") or "")
            sl = str(getattr(request, "stop_loss", "") or "")
            tp = str(getattr(request, "take_profit", "") or "")
            broker_symbol = str(getattr(request, "symbol", "") or intent.symbol)
        elif intent.stop_loss is not None:
            sl = str(intent.stop_loss.value)
        if intent.take_profit is not None and not tp:
            tp = str(intent.take_profit.value)
        if intent.price is not None and not price:
            price = str(intent.price)
        if constraints is not None:
            from app.application.services.mt5_order_validation import _filling_label

            if not filling:
                filling = _filling_label(
                    int(getattr(constraints, "filling_mode", 0) or 0),
                    execution_mode=str(
                        getattr(constraints, "execution_mode", "") or ""
                    ),
                )
            broker_symbol = str(getattr(constraints, "symbol", "") or broker_symbol)
        logger.info(
            "ORDER_ATTEMPT",
            symbol=intent.symbol,
            side=intent.side.value,
            volume=str(intent.volume.value),
            price=price or None,
            sl=sl or None,
            tp=tp or None,
            order_type=intent.order_type.value,
            filling_mode=filling or None,
            time_in_force=tif or None,
            broker_symbol=broker_symbol,
            account_login_masked=mask_account_login(login),
            mt5_retcode=mt5_retcode,
            retcode_description=retcode_description(mt5_retcode),
            broker_comment=broker_comment or None,
            oms_result=oms_result,
            execution_result=execution_result,
            order_send_reached=bool(order_send_reached),
            mt5_ticket=mt5_ticket,
        )

    def _stage(
        self,
        stages: list[PipelineStageRecord],
        *,
        stage: PipelineStage,
        status: str,
        reason: str,
        t0: float,
        meta: dict[str, Any] | None = None,
    ) -> PipelineStageRecord:
        rec = PipelineStageRecord(
            stage=stage.value,
            status=status,
            reason=reason,
            elapsed_ms=(time.perf_counter() - t0) * 1000.0,
            meta=dict(meta or {}),
        )
        stages.append(rec)
        return rec

    def evaluate_safety(
        self,
        *,
        user_id: UUID,
        request_id: str,
        intent: OrderIntent,
        connected: bool,
        login: int | None,
        recent: list[ExecutionDecisionRecord],
        existing: ExecutionDecisionRecord | None = None,
    ) -> ExecutionDecisionRecord:
        record = self.safety.decide(
            user_id=user_id,
            request_id=request_id,
            intent=intent,
            connected=connected,
            login=login,
            recent=recent,
            existing_by_request_id=existing,
        )
        if not record.rejection_reasons:
            return record
        human = humanize_reasons(record.rejection_reasons)
        return ExecutionDecisionRecord.record(
            user_id=record.user_id,
            request_id=record.request_id,
            decision=record.decision,
            symbol=record.symbol,
            side=record.side,
            order_type=record.order_type,
            volume=record.volume,
            rejection_reasons=human,
            warnings=list(record.warnings),
            calculated_risk=dict(record.calculated_risk),
            checks=dict(record.checks),
            request_fingerprint=record.request_fingerprint,
            request_snapshot=dict(record.request_snapshot),
            idempotent_replay=record.idempotent_replay,
            entity_id=record.id,
        )

    def run_submit(
        self,
        *,
        user_id: UUID,
        request_id: str,
        intent: OrderIntent,
        connected: bool,
        login: int | None,
        recent_decisions: list[ExecutionDecisionRecord],
        existing_decision: ExecutionDecisionRecord | None = None,
        skip_broker: bool = False,
        action: str = "submit",
    ) -> tuple[PipelineResult, ExecutionDecisionRecord | None]:
        """Full institutional submit pipeline (optionally stop before broker)."""
        t_pipeline = time.perf_counter()
        stages: list[PipelineStageRecord] = []
        uid = str(user_id)
        symbol = intent.symbol
        side = intent.side.value
        order_type = intent.order_type.value
        volume = str(intent.volume.value)

        t0 = time.perf_counter()
        self._observe(
            user_id=uid,
            request_id=request_id,
            symbol=symbol,
            side=side,
            order_type=order_type,
            volume=volume,
            stage=PipelineStage.DRAFT,
            reason="order draft created",
            meta={"action": action},
        )
        self._stage(
            stages,
            stage=PipelineStage.DRAFT,
            status="ok",
            reason="Draft accepted",
            t0=t0,
        )

        t0 = time.perf_counter()
        check_res: Any = None
        request: Any = None
        constraints: Any = None
        try:
            canonical = self.order_validation.resolve_canonical_broker_symbol(
                intent.symbol
            )
            if canonical:
                intent = self.order_validation._intent_with_symbol(intent, canonical)
                symbol = intent.symbol
            intent, norm_notes = self.order_validation.normalize_intent(intent)
            volume = str(intent.volume.value)
            constraints = self.order_validation.constraints_for(intent.symbol)
            ok_vol, msg_vol = self.order_validation.validate_volume(intent, constraints)
            request = self.order_validation.build_order_request(intent)
            ok_stops, msg_stops = self.order_validation.validate_stops(
                intent, constraints, entry_price=request.price
            )
            val_reasons: list[str] = list(norm_notes)
            manage_kinds = {"sltp", "modify_sltp", "close", "partial_close"}
            is_manage = intent.oms_kind in manage_kinds or int(intent.position or 0) > 0
            # Fail closed BEFORE order_check when broker only allows closes.
            # Prevents gateway HTTP 500 (ValueError) from masking MT5 retcode 10044.
            trade_mode = str(constraints.trade_mode or "").strip().lower()
            if trade_mode in {"closeonly", "close_only"} and not is_manage:
                validation_ok = False
                ok_check = False
                check_res = None
                closeonly_reason = (
                    f"Broker {intent.symbol} trade_mode={trade_mode} "
                    f"(current={trade_mode}, required=full). "
                    "MT5 rejects new entries with retcode 10044: "
                    "Only position closing is allowed."
                )
                val_reasons.append(closeonly_reason)
                logger.warning("Rejected because: %s", closeonly_reason)
                logger.warning(
                    "oms_validation_abort",
                    result="FAIL",
                    function="InstitutionalExecutionEngine.run_submit",
                    file=("app/application/services/institutional_execution_engine.py"),
                    line=309,
                    condition=(
                        "trade_mode in {'closeonly','close_only'} and not is_manage"
                    ),
                    current=trade_mode,
                    required="full",
                    reason=closeonly_reason,
                )
            else:
                check_res = self.order_validation.adapter.order_check(request)
                ok_check = check_res.ok
                validation_ok = ok_vol and ok_stops and ok_check
                if not ok_check:
                    val_reasons.append(
                        check_res.comment
                        or f"MT5 order_check retcode {check_res.retcode}"
                    )
            if not ok_vol:
                validation_ok = False
                val_reasons.append(msg_vol)
            if not ok_stops:
                validation_ok = False
                val_reasons.append(msg_stops)
            if not connected:
                validation_ok = False
                val_reasons.append("broker connection not active")
            if (
                not constraints.trade_allowed
                and not is_manage
                and not any("retcode 10044" in r for r in val_reasons)
            ):
                validation_ok = False
                val_reasons.append(
                    f"symbol not tradable (trade_mode={trade_mode or 'unknown'}, "
                    f"trade_allowed={constraints.trade_allowed})"
                )
            if (
                not constraints.market_open
                and intent.order_type is OrderType.MARKET
                and intent.oms_kind not in {"sltp", "modify_sltp"}
            ):
                validation_ok = False
                val_reasons.append("market closed")
        except (OSError, RuntimeError, ValueError, ValidationError) as exc:
            validation_ok = False
            val_reasons = [str(exc)]

        human_val = humanize_reasons(val_reasons)
        if not validation_ok:
            self._observe(
                user_id=uid,
                request_id=request_id,
                symbol=symbol,
                side=side,
                order_type=order_type,
                volume=volume,
                stage=PipelineStage.REJECTED,
                reason="; ".join(human_val) or "validation failed",
            )
            self._stage(
                stages,
                stage=PipelineStage.VALIDATION,
                status="failed",
                reason="; ".join(human_val) or "Validation failed",
                t0=t0,
                meta={
                    "component": "validation",
                    "order_check_retcode": getattr(check_res, "retcode", None),
                    "order_check_comment": getattr(check_res, "comment", None),
                    "request": (
                        request.to_dict() if request is not None else intent.to_dict()
                    ),
                },
            )
            result = PipelineResult(
                request_id=request_id,
                action=action,
                outcome="rejected",
                message="; ".join(human_val) or "Validation failed",
                stages=stages,
                rejection_reasons=human_val,
                latency_ms=(time.perf_counter() - t_pipeline) * 1000.0,
            )
            result.journal_entry = self._write_journal(result, intent, None, uid)
            self._record_order_attempt(
                intent=intent,
                request=request,
                constraints=constraints,
                login=login,
                oms_result="rejected",
                execution_result=order_attempt_execution_result(
                    order_send_reached=False,
                    ticket=None,
                    outcome="rejected",
                    retcode=None,
                    message=result.message,
                ),
                mt5_retcode=None,
                broker_comment=result.message,
                mt5_ticket=None,
                order_send_reached=False,
            )
            return result, None

        self._observe(
            user_id=uid,
            request_id=request_id,
            symbol=symbol,
            side=side,
            order_type=order_type,
            volume=volume,
            stage=PipelineStage.VALIDATION,
            reason="order validated",
        )
        self._stage(
            stages,
            stage=PipelineStage.VALIDATION,
            status="ok",
            reason="Validation passed",
            t0=t0,
            meta={
                "component": "validation",
                "order_check_retcode": getattr(check_res, "retcode", None),
                "order_check_comment": getattr(check_res, "comment", None),
                "request": (
                    request.to_dict() if request is not None else intent.to_dict()
                ),
                "constraints": constraints.to_dict() if constraints else {},
            },
        )

        t0 = time.perf_counter()
        decision = self.evaluate_safety(
            user_id=user_id,
            request_id=request_id,
            intent=intent,
            connected=connected,
            login=login,
            recent=recent_decisions,
            existing=existing_decision,
        )
        risk_ok = decision.decision is not ExecutionDecision.REJECT
        self._stage(
            stages,
            stage=PipelineStage.RISK_CHECK,
            status="ok" if risk_ok else "failed",
            reason=(
                "Risk approved"
                if decision.decision is ExecutionDecision.ALLOW
                else (
                    "; ".join(decision.rejection_reasons)
                    if decision.rejection_reasons
                    else decision.decision.value
                )
            ),
            t0=t0,
            meta={"decision": decision.decision.value, "checks": dict(decision.checks)},
        )
        self._observe(
            user_id=uid,
            request_id=request_id,
            symbol=symbol,
            side=side,
            order_type=order_type,
            volume=volume,
            stage=(PipelineStage.RISK_CHECK if risk_ok else PipelineStage.REJECTED),
            reason=f"safety={decision.decision.value}",
            meta={"decision": decision.decision.value},
        )

        t0 = time.perf_counter()
        if decision.decision is ExecutionDecision.REJECT:
            self._stage(
                stages,
                stage=PipelineStage.EXECUTION_CHECK,
                status="failed",
                reason="; ".join(decision.rejection_reasons)
                or "Execution check rejected",
                t0=t0,
            )
            self._observe(
                user_id=uid,
                request_id=request_id,
                symbol=symbol,
                side=side,
                order_type=order_type,
                volume=volume,
                stage=PipelineStage.REJECTED,
                reason="; ".join(decision.rejection_reasons) or "rejected",
            )
            result = PipelineResult(
                request_id=request_id,
                action=action,
                outcome="rejected",
                message="; ".join(decision.rejection_reasons)
                or "Execution check rejected",
                stages=stages,
                rejection_reasons=list(decision.rejection_reasons),
                warnings=list(decision.warnings),
                checks=dict(decision.checks),
                calculated_risk=dict(decision.calculated_risk),
                decision=decision.decision.value,
                latency_ms=(time.perf_counter() - t_pipeline) * 1000.0,
                idempotent_replay=decision.idempotent_replay,
            )
            result.journal_entry = self._write_journal(result, intent, None, uid)
            return result, decision

        if decision.decision is ExecutionDecision.RETRY:
            self._stage(
                stages,
                stage=PipelineStage.EXECUTION_CHECK,
                status="blocked",
                reason="; ".join(decision.rejection_reasons) or "Retry required",
                t0=t0,
            )
            result = PipelineResult(
                request_id=request_id,
                action=action,
                outcome="retry",
                message="; ".join(decision.rejection_reasons) or "Retry required",
                stages=stages,
                rejection_reasons=list(decision.rejection_reasons),
                warnings=list(decision.warnings),
                checks=dict(decision.checks),
                calculated_risk=dict(decision.calculated_risk),
                decision=decision.decision.value,
                latency_ms=(time.perf_counter() - t_pipeline) * 1000.0,
                idempotent_replay=decision.idempotent_replay,
            )
            result.journal_entry = self._write_journal(result, intent, None, uid)
            return result, decision

        # Fail-closed EXECUTION_ENABLED gate before Risk sizing so missing SL /
        # min-lot cannot mask the authoritative disabled outcome.
        if not skip_broker and not bool(
            getattr(self.gateway.adapter, "execution_enabled", False)
        ):
            t0 = time.perf_counter()
            exec_result = ExecutionResult.disabled(request_id=request_id, symbol=symbol)
            blocked = humanize_reasons([exec_result.message])[0]
            self._stage(
                stages,
                stage=PipelineStage.EXECUTION_CHECK,
                status="blocked",
                reason=blocked,
                t0=t0,
                meta={"execution_enabled": False, "retcode": exec_result.retcode},
            )
            self._observe(
                user_id=uid,
                request_id=request_id,
                symbol=symbol,
                side=side,
                order_type=order_type,
                volume=volume,
                stage=PipelineStage.REJECTED,
                reason=blocked,
            )
            result = PipelineResult(
                request_id=request_id,
                action=action,
                outcome=exec_result.outcome.value,
                message=exec_result.message,
                stages=stages,
                rejection_reasons=[blocked],
                warnings=list(decision.warnings),
                checks=dict(decision.checks),
                calculated_risk=dict(decision.calculated_risk),
                execution_result=exec_result,
                decision=decision.decision.value,
                latency_ms=(time.perf_counter() - t_pipeline) * 1000.0,
                idempotent_replay=decision.idempotent_replay,
            )
            result.journal_entry = self._write_journal(result, intent, exec_result, uid)
            return result, decision

        # Authoritative Risk Engine — never skip on live submit path
        t0 = time.perf_counter()
        risk_reject: list[str] = []
        # Equity for the owner's dynamic 14% planned-risk cap (band check below).
        owner_band_equity: Decimal | None = None
        known_fee: Decimal | None = None
        # (equity, contract size, stops-level distance, ..., commission).
        owner_presend_ctx: (
            tuple[
                Decimal,
                Decimal,
                Decimal,
                Decimal | None,
                Decimal | None,
                bool,
                Decimal,
                Decimal | None,
                Decimal | None,
                Any,
                Decimal | None,
                Decimal | None,
            ]
            | None
        ) = None
        monthly_for_owner: Decimal | None = None
        try:
            account = self.gateway.adapter.account_snapshot()
            from app.domain.institutional_trading.owner_live_limits import (
                resolve_entry_commission,
            )

            known_fee = resolve_entry_commission(
                intent.symbol, getattr(account, "commission", None)
            )
            owner_band_equity = account.equity
            positions = list(self.gateway.adapter.list_positions())
            entry = Decimal("0")
            try:
                tick = self.gateway.adapter.latest_tick(intent.symbol)
                entry = (
                    Decimal(str(tick.bid))
                    if intent.side is OrderSide.SELL
                    else Decimal(str(tick.ask))
                )
                spread_val = Decimal(str(tick.ask)) - Decimal(str(tick.bid))
            except (OSError, RuntimeError, ValueError):
                spread_val = None
            live_entry = entry
            # Market orders fill at the live bid/ask: check against it, not the
            # (seconds-old) signal price. The signal price stays authoritative
            # for pending orders and when no live tick is available.
            if intent.price is not None and (
                intent.order_type is not OrderType.MARKET or entry <= 0
            ):
                entry = intent.price
            if (
                intent.order_type is OrderType.MARKET
                and live_entry > 0
                and not _is_manage_intent(intent)
            ):
                # Compare with the price the stop was planned from (scan),
                # not the order's own price: robot market intents carry the
                # plan price separately (2026-10-23, trade 3).
                drift = stop_shrink_violation(
                    side=intent.side.value,
                    signal_price=intent.plan_price or intent.price,
                    live_price=live_entry,
                    stop_loss=(intent.stop_loss.value if intent.stop_loss else None),
                )
                if drift:
                    risk_reject = [drift]
            stop_dist = None
            if intent.stop_loss is not None and entry > 0:
                stop_dist = abs(entry - intent.stop_loss.value)
            if entry <= 0:
                risk_reject = [
                    "Risk Engine unavailable — fail-closed: "
                    "entry price unresolved from tick/intent"
                ]
            else:
                # Authoritative peak (persisted HWM) + daily PnL from MT5 deals.
                deals: list[Any] = []
                history_failed = False
                try:
                    from datetime import UTC, datetime, timedelta

                    day_start = datetime.now(UTC).replace(
                        hour=0, minute=0, second=0, microsecond=0
                    )
                    deals = list(
                        self.gateway.adapter.history_deals(
                            date_from=day_start,
                            date_to=datetime.now(UTC) + timedelta(days=1),
                        )
                    )
                except (OSError, RuntimeError, ValueError, TypeError, AttributeError):
                    history_failed = True
                if history_failed and not _explicit_risk_reducing(intent):
                    raise RuntimeError(
                        "DEAL_HISTORY_UNAVAILABLE: deal history retrieval failed; "
                        "new entries blocked"
                    )
                from app.domain.institutional_trading.owner_live_limits import (
                    DailyLossContext,
                )

                daily_ctx: DailyLossContext = DailyLossContext(
                    trusted=False, source="deal_history_unavailable"
                )
                if history_failed:
                    # Do not call resolve_for_risk(deals=[]). An empty day would
                    # clear the daily stop while a close is still allowed.
                    peak = account.equity if account.equity > 0 else account.balance
                    daily_pnl = Decimal("0")
                else:
                    peak, daily_pnl = self.risk_tracker.resolve_for_risk(
                        login=int(account.login or 0),
                        equity=account.equity,
                        balance=account.balance,
                        deals=deals,
                    )
                    try:
                        daily_ctx = self.risk_tracker.daily_loss_context(
                            deals,
                            balance=account.balance,
                            equity=account.equity,
                        )
                    except Exception as exc:
                        daily_ctx = DailyLossContext(
                            trusted=False, source=f"daily_context_failed: {exc}"
                        )
                    from app.domain.institutional_trading import broker_clock

                    if daily_ctx.trusted and broker_clock.offset() is None:
                        # Deal times are MT5 server wall clock; without the
                        # observed offset the UTC day boundary is unknown.
                        daily_ctx = DailyLossContext(
                            trusted=False, source="mt5_server_clock_unknown"
                        )
                from app.domain.entities.risk_engine import contract_size_for_symbol

                live_constraints = self.order_validation.constraints_for(intent.symbol)
                live_cs = (
                    live_constraints.contract_size
                    if live_constraints.contract_size > 0
                    else contract_size_for_symbol(intent.symbol, default=Decimal("0"))
                )
                live_tick_size: Decimal | None = None
                live_tick_value: Decimal | None = None
                try:
                    info = self.order_validation.adapter.symbol_info(intent.symbol)
                    live_tick_size, live_tick_value = _ticks_from_symbol_info(info)
                    info_cs = _opt_positive_decimal(
                        getattr(info, "contract_size", None)
                    )
                    if info_cs is not None:
                        live_cs = info_cs
                except (OSError, RuntimeError, ValueError, TypeError, AttributeError):
                    pass
                from app.application.services.runtime_policy_store import (
                    install_cycle_policy as _install_user_policy,
                )
                from app.domain.institutional_trading.operations import (
                    live_prefs_tighten as _live_prefs,
                )
                from app.domain.institutional_trading.runtime_policy import (
                    active_daily_loss_pct,
                    active_max_lot,
                    active_max_open_positions,
                    active_max_planned_risk_pct,
                )

                # Every limit below comes from the submitting user's own
                # effective profile (never another user's, never the shared
                # owner document). Unreadable profile -> CONFIG_UNAVAILABLE.
                _install_user_policy(user_id)
                live_cfg = replace(
                    self.risk_engine.config,
                    min_lot=live_constraints.min_volume,
                    lot_step=live_constraints.volume_step,
                    # Profile max lot, never above the broker maximum.
                    max_lot=min(live_constraints.max_volume, active_max_lot()),
                    fixed_lot=min(live_constraints.max_volume, active_max_lot()),
                    max_open_positions=active_max_open_positions(),
                    max_risk_per_trade_pct=active_max_planned_risk_pct(),
                    max_daily_loss_pct=active_daily_loss_pct(),
                    contract_size=live_cs,
                )
                # Customer Risk Center prefs may only tighten ceilings.
                live_cfg = _live_prefs.tighten_live_risk_config_for_user(
                    live_cfg, user_id
                )
                live_risk = RiskEngine(config=live_cfg)
                point = (
                    live_constraints.point
                    if live_constraints.point > 0
                    else Decimal("0")
                )
                slip_points = Decimal(int(intent.slippage.value or 0))
                slip_price = (
                    slip_points * point
                    if point > 0 and slip_points > 0
                    else Decimal("0")
                )
                fit_tick = (
                    live_tick_size
                    if live_tick_size is not None and live_tick_size > 0
                    else (point if point > 0 else None)
                )
                assessment = live_risk.evaluate(
                    RiskCheckInput(
                        user_id=user_id,
                        request_id=request_id,
                        symbol=intent.symbol,
                        side=intent.side.value,
                        requested_lots=intent.volume.value,
                        stop_loss_distance=stop_dist,
                        sizing_method=PositionSizingMethod.FIXED_LOT,
                        entry_price=entry,
                        spread=spread_val,
                        contract_size=live_cs,
                        tick_size=live_tick_size,
                        tick_value=live_tick_value,
                        slippage=slip_price,
                        commission=known_fee,
                        # stop_dist is |fill price - SL| unless a market
                        # order had no live tick and fell back to the signal.
                        stop_measured_from_fill=(
                            intent.order_type is not OrderType.MARKET or live_entry > 0
                        ),
                    ),
                    account=account,
                    positions=positions,
                    peak_equity=peak if peak > 0 else None,
                    daily_pnl=daily_pnl,
                )
                # Log TEST MODE override on the live trade path only.
                try:
                    from app.domain.institutional_trading.risk_lock_override import (
                        log_risk_lock_overridden,
                        risk_lock_override_enabled,
                    )

                    warn_txt = " ".join(assessment.warnings or ())
                    if (
                        risk_lock_override_enabled()
                        and "daily loss lock overridden" in warn_txt.lower()
                    ):
                        dd = assessment.drawdown or {}
                        loss_pct = dd.get("daily_loss_pct")
                        log_risk_lock_overridden(
                            current_daily_loss_pct=(
                                loss_pct
                                if isinstance(loss_pct, (int, float, str, Decimal))
                                or loss_pct is None
                                else str(loss_pct)
                            ),
                        )
                except Exception:  # noqa: S110  # best-effort optional path
                    pass
                if _verified_protective(intent, positions):
                    # Entry limits must not trap an open trade.
                    pass
                elif assessment.decision is RiskDecision.REJECT:
                    risk_reject = list(assessment.reasons) or ["Risk Engine REJECT"]
                    # Belt-and-suspenders: strip daily-loss if still present.
                    from app.domain.institutional_trading.risk_lock_override import (
                        apply_daily_loss_lock_override,
                    )

                    dd2 = assessment.drawdown or {}
                    loss_pct2 = dd2.get("daily_loss_pct")
                    remaining, did_override = apply_daily_loss_lock_override(
                        risk_reject,
                        current_daily_loss_pct=(
                            loss_pct2
                            if isinstance(loss_pct2, (int, float, str, Decimal))
                            or loss_pct2 is None
                            else str(loss_pct2)
                        ),
                        log=True,
                    )
                    if did_override:
                        risk_reject = remaining
                elif assessment.decision is RiskDecision.REDUCE_SIZE:
                    approved = assessment.approved_lots
                    if approved is None or approved <= 0:
                        risk_reject = list(assessment.reasons) or [
                            "Risk Engine REDUCE_SIZE without approved lots"
                        ]
                    elif approved != intent.volume.value:
                        intent = replace(intent, volume=LotSize.of(str(approved)))
                        volume = str(intent.volume.value)
                else:
                    approved = assessment.approved_lots
                    if approved is None or approved <= 0:
                        risk_reject = list(assessment.reasons) or [
                            "Risk Engine ALLOW without approved lots"
                        ]
                    elif approved != intent.volume.value:
                        intent = replace(intent, volume=LotSize.of(str(approved)))
                        volume = str(intent.volume.value)
                if not risk_reject and not _is_manage_intent(intent):
                    intent, _post_notes = self.order_validation.normalize_intent(intent)
                    volume = str(intent.volume.value)
                    post_constraints = self.order_validation.constraints_for(
                        intent.symbol
                    )
                    ok_final_vol, msg_final_vol = self.order_validation.validate_volume(
                        intent, post_constraints
                    )
                    if not ok_final_vol:
                        risk_reject = [
                            f"final volume invalid after Risk approval: {msg_final_vol}"
                        ]
                if not risk_reject and not _is_manage_intent(intent):
                    # Final owner guard on the exact intent that goes to the broker.
                    from app.application.services.runtime_policy_store import (
                        install_cycle_policy,
                    )

                    # Final guard uses the submitting user's own profile.
                    installed = install_cycle_policy(user_id)
                    owner_min_stop = live_constraints.point * Decimal(
                        live_constraints.stops_level
                    )
                    user_caps = _live_prefs.load_user_live_caps(user_id)
                    from app.application.services.robot_control_service import (
                        entry_block as _robot_entry_block,
                    )

                    robot_block = _robot_entry_block(user_id=user_id, login=login)
                    if robot_block:
                        risk_reject = [robot_block]
                    elif not installed.ok:
                        risk_reject = [
                            "CONFIG_UNAVAILABLE: runtime trading policy "
                            "could not be read"
                        ]
                    elif not user_caps.available:
                        risk_reject = [
                            "USER_RISK_UNAVAILABLE: the account owner's saved risk "
                            f"settings could not be read ({user_caps.reason}); "
                            "new entries are blocked"
                        ]
                    else:
                        weekly_raw = getattr(account, "weekly_pnl", None)
                        weekly_known = bool(getattr(account, "weekly_pnl_known", True))
                        weekly_for_owner = (
                            None
                            if (not weekly_known or weekly_raw is None)
                            else Decimal(str(weekly_raw))
                        )
                        monthly_raw = getattr(account, "monthly_pnl", None)
                        monthly_for_owner = (
                            None if monthly_raw is None else Decimal(str(monthly_raw))
                        )
                        peak_raw = getattr(account, "peak_equity", None)
                        peak_known = bool(getattr(account, "peak_equity_known", False))
                        peak_for_owner = (
                            None if peak_raw is None else Decimal(str(peak_raw))
                        )
                        money_cs = price_unit_value(
                            contract_size=live_cs,
                            tick_size=live_tick_size,
                            tick_value=live_tick_value,
                        )
                        if money_cs <= 0:
                            money_cs = live_cs
                        risk_reject = evaluate_owner_entry(
                            symbol=intent.symbol,
                            side=intent.side.value,
                            volume=intent.volume.value,
                            entry=entry,
                            stop_loss=(
                                intent.stop_loss.value if intent.stop_loss else None
                            ),
                            take_profit=(
                                intent.take_profit.value if intent.take_profit else None
                            ),
                            spread=spread_val,
                            contract_size=money_cs,
                            equity=account.equity,
                            min_stop_distance=owner_min_stop,
                            weekly_pnl=weekly_for_owner,
                            peak_equity=peak_for_owner,
                            peak_known=peak_known,
                            slippage=slip_price,
                            tick_size=fit_tick,
                            commission=known_fee,
                            # Owner structure SL already embeds the spread buffer.
                            stop_includes_spread_buffer=True,
                            daily=daily_ctx,
                            user_planned_risk_pct=user_caps.planned_risk_pct,
                            user_daily_loss_pct=user_caps.daily_loss_pct,
                            monthly_pnl=monthly_for_owner,
                        )
                        owner_presend_ctx = (
                            account.equity,
                            money_cs,
                            owner_min_stop,
                            weekly_for_owner,
                            peak_for_owner,
                            peak_known,
                            slip_price,
                            fit_tick,
                            known_fee,
                            daily_ctx,
                            user_caps.planned_risk_pct,
                            user_caps.daily_loss_pct,
                        )
        except (OSError, RuntimeError, ValueError, TypeError, ArithmeticError) as exc:
            risk_reject = [f"Risk Engine unavailable — fail-closed: {exc}"]

        self._stage(
            stages,
            stage=PipelineStage.RISK_CHECK,
            status="failed" if risk_reject else "ok",
            reason=("; ".join(risk_reject) if risk_reject else "Risk Engine PASS"),
            t0=t0,
            meta={"component": "risk_engine"},
        )
        if risk_reject:
            try:
                from app.domain.institutional_trading.ai_scalping.strategies.cycle_activity import (  # noqa: E501
                    record_blocked_by_risk,
                )

                sid = None
                for blob in (
                    getattr(decision, "checks", None),
                    getattr(decision, "calculated_risk", None),
                    getattr(intent, "metadata", None),
                ):
                    if isinstance(blob, dict) and blob.get("strategy_id"):
                        sid = str(blob.get("strategy_id"))
                        break
                record_blocked_by_risk(
                    strategy_id=sid,
                    reason="; ".join(risk_reject)[:300],
                )
            except Exception:  # noqa: S110 — monitoring must not block risk reject path
                pass
            self._observe(
                user_id=uid,
                request_id=request_id,
                symbol=symbol,
                side=side,
                order_type=order_type,
                volume=volume,
                stage=PipelineStage.REJECTED,
                reason="; ".join(risk_reject),
            )
            result = PipelineResult(
                request_id=request_id,
                action=action,
                outcome="rejected",
                message="; ".join(risk_reject),
                stages=stages,
                rejection_reasons=risk_reject,
                warnings=list(decision.warnings),
                checks=dict(decision.checks),
                calculated_risk=dict(decision.calculated_risk),
                decision=ExecutionDecision.REJECT.value,
                latency_ms=(time.perf_counter() - t_pipeline) * 1000.0,
                idempotent_replay=decision.idempotent_replay,
            )
            result.journal_entry = self._write_journal(result, intent, None, uid)
            return result, decision

        self._stage(
            stages,
            stage=PipelineStage.EXECUTION_CHECK,
            status="ok",
            reason="Policy passed — broker send still gated by EXECUTION_ENABLED",
            t0=t0,
            meta={"execution_enabled": bool(self.gateway.adapter.execution_enabled)},
        )
        self._observe(
            user_id=uid,
            request_id=request_id,
            symbol=symbol,
            side=side,
            order_type=order_type,
            volume=volume,
            stage=PipelineStage.EXECUTION_CHECK,
            reason="execution check passed",
        )

        if skip_broker:
            result = PipelineResult(
                request_id=request_id,
                action=action,
                outcome="prepared",
                message="Pipeline prepared — broker submission skipped",
                stages=stages,
                warnings=list(decision.warnings),
                checks=dict(decision.checks),
                calculated_risk=dict(decision.calculated_risk),
                decision=decision.decision.value,
                latency_ms=(time.perf_counter() - t_pipeline) * 1000.0,
                idempotent_replay=decision.idempotent_replay,
            )
            result.journal_entry = self._write_journal(result, intent, None, uid)
            return result, decision

        if not _is_manage_intent(intent) and intent.volume.value > 0:
            from app.domain.entities.risk_engine import contract_size_for_symbol
            from app.domain.institutional_trading.operations import (
                min_lot_feasibility as _q1228,
            )

            actual_planned_sl_band_reason = _q1228.actual_planned_sl_band_reason
            format_planned_sl_reject_detail = _q1228.format_planned_sl_reject_detail
            lot_dollar_risk = _q1228.lot_dollar_risk

            stop_for_band = Decimal("0")
            entry_for_band = Decimal("0")
            if intent.price is not None and intent.price > 0:
                entry_for_band = intent.price
            else:
                try:
                    tick = self.gateway.adapter.latest_tick(intent.symbol)
                    entry_for_band = (
                        Decimal(str(tick.bid))
                        if intent.side is OrderSide.SELL
                        else Decimal(str(tick.ask))
                    )
                except (OSError, RuntimeError, ValueError, TypeError):
                    entry_for_band = Decimal("0")
            if intent.stop_loss is not None and entry_for_band > 0:
                stop_for_band = abs(entry_for_band - intent.stop_loss.value)
            if stop_for_band > 0:
                try:
                    band_constraints = self.order_validation.constraints_for(
                        intent.symbol
                    )
                    band_cs = (
                        band_constraints.contract_size
                        if band_constraints.contract_size > 0
                        else contract_size_for_symbol(
                            intent.symbol, default=Decimal("0")
                        )
                    )
                    if band_cs <= 0:
                        fail_closed = (
                            "INVALID_BROKER_SPEC: contract_size missing "
                            f"for {intent.symbol}"
                        )
                        self._observe(
                            user_id=uid,
                            request_id=request_id,
                            symbol=symbol,
                            side=side,
                            order_type=order_type,
                            volume=str(intent.volume.value),
                            stage=PipelineStage.REJECTED,
                            reason=fail_closed,
                        )
                        result = PipelineResult(
                            request_id=request_id,
                            action=action,
                            outcome="rejected",
                            message=fail_closed,
                            stages=stages,
                            rejection_reasons=[fail_closed],
                            warnings=list(decision.warnings),
                            checks=dict(decision.checks),
                            calculated_risk=dict(decision.calculated_risk),
                            decision=ExecutionDecision.REJECT.value,
                            latency_ms=(time.perf_counter() - t_pipeline) * 1000.0,
                            idempotent_replay=decision.idempotent_replay,
                        )
                        result.journal_entry = self._write_journal(
                            result, intent, None, uid
                        )
                        return result, decision
                    band_tick_size: Decimal | None = None
                    band_tick_value: Decimal | None = None
                    try:
                        band_info = self.order_validation.adapter.symbol_info(
                            intent.symbol
                        )
                        band_tick_size, band_tick_value = _ticks_from_symbol_info(
                            band_info
                        )
                        info_cs = _opt_positive_decimal(
                            getattr(band_info, "contract_size", None)
                        )
                        if info_cs is not None:
                            band_cs = info_cs
                    except (
                        OSError,
                        RuntimeError,
                        ValueError,
                        TypeError,
                        AttributeError,
                    ):
                        pass
                    actual = lot_dollar_risk(
                        intent.volume.value,
                        stop_distance=stop_for_band,
                        contract_size=band_cs,
                        tick_size=band_tick_size,
                        tick_value=band_tick_value,
                    )
                    from app.domain.institutional_trading.operations import (
                        min_lot_feasibility as _qf_min_lot_feasibility,
                    )

                    entry_book_exposure = _qf_min_lot_feasibility.entry_book_exposure

                    open_risk_unknown = False
                    open_risk = Decimal("0")
                    try:
                        open_positions = list(self.gateway.adapter.list_positions())
                        exposure = entry_book_exposure(
                            open_positions,
                            contract_size_for=lambda symbol: contract_size_for_symbol(
                                str(symbol or intent.symbol),
                                default=band_cs if band_cs > 0 else Decimal("100"),
                            ),
                        )
                        open_risk_unknown = exposure.blocked
                        if not open_risk_unknown:
                            open_risk = exposure.measured_usd
                    except (
                        OSError,
                        RuntimeError,
                        ValueError,
                        TypeError,
                        AttributeError,
                    ):
                        open_risk_unknown = True
                    # Per-trade ceiling is 20% of equity. The open book, including
                    # this entry, is capped at 30%. A failed position read is
                    # not treated as zero open risk.
                    owner_cap = (
                        max_planned_risk_usd(owner_band_equity)
                        if owner_band_equity is not None and owner_band_equity > 0
                        else None
                    )
                    book_cap = (
                        max_aggregate_risk_usd(owner_band_equity)
                        if owner_band_equity is not None and owner_band_equity > 0
                        else None
                    )
                    band_reason: str | None
                    if open_risk_unknown or owner_cap is None or book_cap is None:
                        band_reason = "OPEN_PLANNED_RISK_UNAVAILABLE"
                    else:
                        remaining_cap = max(book_cap - open_risk, Decimal("0"))
                        band_reason = actual_planned_sl_band_reason(
                            actual,
                            per_trade_max=owner_cap,
                            remaining_portfolio_risk=remaining_cap,
                        )
                    if band_reason is not None:
                        detail = format_planned_sl_reject_detail(
                            reason=band_reason,
                            symbol=intent.symbol,
                            volume=intent.volume.value,
                            actual=actual,
                            stop_distance=stop_for_band,
                            min_lot=band_constraints.min_volume,
                            lot_step=band_constraints.volume_step,
                            max_lot=band_constraints.max_volume,
                        )
                        logger.info(
                            "planned_initial_sl_risk_rejected",
                            symbol=intent.symbol,
                            calculated_volume=str(intent.volume.value),
                            actual_planned_initial_sl_risk=str(actual),
                            initial_sl_distance=str(stop_for_band),
                            broker_volume_min=str(band_constraints.min_volume),
                            broker_volume_step=str(band_constraints.volume_step),
                            broker_volume_max=str(band_constraints.max_volume),
                            rejection_reason=band_reason,
                            stage="pre_order_send",
                        )
                        self._stage(
                            stages,
                            stage=PipelineStage.RISK_CHECK,
                            status="failed",
                            reason=detail,
                            t0=t0,
                            meta={"component": "pre_order_send_planned_sl_band"},
                        )
                        self._observe(
                            user_id=uid,
                            request_id=request_id,
                            symbol=symbol,
                            side=side,
                            order_type=order_type,
                            volume=str(intent.volume.value),
                            stage=PipelineStage.REJECTED,
                            reason=detail,
                        )
                        result = PipelineResult(
                            request_id=request_id,
                            action=action,
                            outcome="rejected",
                            message=detail,
                            stages=stages,
                            rejection_reasons=[detail],
                            warnings=list(decision.warnings),
                            checks=dict(decision.checks),
                            calculated_risk=dict(decision.calculated_risk),
                            decision=ExecutionDecision.REJECT.value,
                            latency_ms=(time.perf_counter() - t_pipeline) * 1000.0,
                            idempotent_replay=decision.idempotent_replay,
                        )
                        result.journal_entry = self._write_journal(
                            result, intent, None, uid
                        )
                        return result, decision
                    tp_for_band = (
                        intent.take_profit.value
                        if intent.take_profit is not None
                        else Decimal("0")
                    )
                    tp_dist = (
                        abs(tp_for_band - entry_for_band)
                        if tp_for_band > 0 and entry_for_band > 0
                        else Decimal("0")
                    )
                    from app.domain.institutional_trading.runtime_policy import (
                        active_min_reward_risk,
                    )

                    rr_floor = active_min_reward_risk()
                    below_floor = False
                    if rr_floor >= Decimal("1"):
                        below_floor = tp_dist <= stop_for_band
                        fail_closed = (
                            "TP_PROFIT_NOT_GREATER_THAN_SL_LOSS: "
                            f"tp_distance={tp_dist} sl_distance={stop_for_band}"
                        )
                    else:
                        gross = (
                            tp_dist / stop_for_band
                            if stop_for_band > 0
                            else Decimal("0")
                        )
                        below_floor = tp_dist <= 0 or gross < rr_floor
                        fail_closed = (
                            "OWNER_MIN_RR: "
                            f"tp_distance={tp_dist} sl_distance={stop_for_band} "
                            f"floor={rr_floor}"
                        )
                    if below_floor:
                        self._observe(
                            user_id=uid,
                            request_id=request_id,
                            symbol=symbol,
                            side=side,
                            order_type=order_type,
                            volume=str(intent.volume.value),
                            stage=PipelineStage.REJECTED,
                            reason=fail_closed,
                        )
                        result = PipelineResult(
                            request_id=request_id,
                            action=action,
                            outcome="rejected",
                            message=fail_closed,
                            stages=stages,
                            rejection_reasons=[fail_closed],
                            warnings=list(decision.warnings),
                            checks=dict(decision.checks),
                            calculated_risk=dict(decision.calculated_risk),
                            decision=ExecutionDecision.REJECT.value,
                            latency_ms=(time.perf_counter() - t_pipeline) * 1000.0,
                            idempotent_replay=decision.idempotent_replay,
                        )
                        result.journal_entry = self._write_journal(
                            result, intent, None, uid
                        )
                        return result, decision
                    logger.info(
                        "pre_order_send_planned_sl_ok",
                        symbol=intent.symbol,
                        final_volume=str(intent.volume.value),
                        planned_initial_sl_risk_usd=str(actual),
                        stop_distance=str(stop_for_band),
                        tp_distance=str(tp_dist),
                        contract_size=str(band_cs),
                    )
                except Exception:
                    logger.exception("pre_order_send_planned_sl_band_failed")
                    fail_closed = (
                        "pre_order_send planned SL band unavailable — fail closed"
                    )
                    self._observe(
                        user_id=uid,
                        request_id=request_id,
                        symbol=symbol,
                        side=side,
                        order_type=order_type,
                        volume=str(intent.volume.value),
                        stage=PipelineStage.REJECTED,
                        reason=fail_closed,
                    )
                    result = PipelineResult(
                        request_id=request_id,
                        action=action,
                        outcome="rejected",
                        message=fail_closed,
                        stages=stages,
                        rejection_reasons=[fail_closed],
                        warnings=list(decision.warnings),
                        checks=dict(decision.checks),
                        calculated_risk=dict(decision.calculated_risk),
                        decision=ExecutionDecision.REJECT.value,
                        latency_ms=(time.perf_counter() - t_pipeline) * 1000.0,
                        idempotent_replay=decision.idempotent_replay,
                    )
                    result.journal_entry = self._write_journal(
                        result, intent, None, uid
                    )
                    return result, decision
            else:
                fail_closed = "pre_order_send missing valid initial stop — fail closed"
                self._observe(
                    user_id=uid,
                    request_id=request_id,
                    symbol=symbol,
                    side=side,
                    order_type=order_type,
                    volume=str(intent.volume.value),
                    stage=PipelineStage.REJECTED,
                    reason=fail_closed,
                )
                result = PipelineResult(
                    request_id=request_id,
                    action=action,
                    outcome="rejected",
                    message=fail_closed,
                    stages=stages,
                    rejection_reasons=[fail_closed],
                    warnings=list(decision.warnings),
                    checks=dict(decision.checks),
                    calculated_risk=dict(decision.calculated_risk),
                    decision=ExecutionDecision.REJECT.value,
                    latency_ms=(time.perf_counter() - t_pipeline) * 1000.0,
                    idempotent_replay=decision.idempotent_replay,
                )
                result.journal_entry = self._write_journal(result, intent, None, uid)
                return result, decision

        if (
            not _explicit_risk_reducing(intent)
            and not str(intent.client_order_id or "").strip()
        ):
            intent = replace(intent, client_order_id=str(request_id or "").strip()[:64])
        t0 = time.perf_counter()
        send_request = self.gateway.prepare(intent)
        if (
            not _is_manage_intent(intent)
            and intent.volume.value > 0
            and send_request.volume != intent.volume.value
        ):
            fail_closed = (
                "final volume mutated after Risk approval: "
                f"approved={intent.volume.value} prepared={send_request.volume}"
            )
            self._observe(
                user_id=uid,
                request_id=request_id,
                symbol=symbol,
                side=side,
                order_type=order_type,
                volume=str(intent.volume.value),
                stage=PipelineStage.REJECTED,
                reason=fail_closed,
            )
            result = PipelineResult(
                request_id=request_id,
                action=action,
                outcome="rejected",
                message=fail_closed,
                stages=stages,
                rejection_reasons=[fail_closed],
                warnings=list(decision.warnings),
                checks=dict(decision.checks),
                calculated_risk=dict(decision.calculated_risk),
                decision=ExecutionDecision.REJECT.value,
                latency_ms=(time.perf_counter() - t_pipeline) * 1000.0,
                idempotent_replay=decision.idempotent_replay,
            )
            result.journal_entry = self._write_journal(result, intent, None, uid)
            return result, decision
        # Final owner check on the same tick the market request is built from,
        # immediately before order_send (2026-10-23 slippage review).
        presend_request = None
        presend_log: dict[str, str] = {}
        if (
            intent.order_type is OrderType.MARKET
            and not _is_manage_intent(intent)
            and owner_presend_ctx is not None
        ):
            try:
                presend_tick = self.gateway.adapter.latest_tick(intent.symbol)
                presend_request = self.gateway.prepare(intent, tick=presend_tick)
                p_bid = Decimal(str(presend_tick.bid))
                p_ask = Decimal(str(presend_tick.ask))
                presend_log = {
                    "check_bid": str(p_bid),
                    "check_ask": str(p_ask),
                    "check_spread": str(p_ask - p_bid),
                    "check_price": str(presend_request.price),
                    "plan_price": str(intent.plan_price),
                    "sl": str(presend_request.stop_loss),
                    "tp": str(presend_request.take_profit),
                }
                (
                    p_equity,
                    p_cs,
                    p_min_stop,
                    p_weekly,
                    p_peak,
                    p_peak_known,
                    p_slip,
                    p_tick,
                    p_fee,
                    p_daily,
                    p_user_risk,
                    p_user_daily,
                ) = owner_presend_ctx
                # Mirror evaluate_owner_entry on the LIVE structure path:
                # SL already embeds the owner spread buffer.
                presend_reject = presend_owner_violations(
                    symbol=intent.symbol,
                    side=intent.side.value,
                    volume=presend_request.volume,
                    request_price=presend_request.price,
                    bid=p_bid,
                    ask=p_ask,
                    stop_loss=presend_request.stop_loss,
                    take_profit=presend_request.take_profit,
                    plan_price=intent.plan_price,
                    contract_size=p_cs,
                    equity=p_equity,
                    min_stop_distance=p_min_stop,
                    weekly_pnl=p_weekly,
                    peak_equity=p_peak,
                    peak_known=p_peak_known,
                    slippage=p_slip,
                    tick_size=p_tick,
                    commission=p_fee,
                    stop_includes_spread_buffer=True,
                    daily=p_daily,
                    user_planned_risk_pct=p_user_risk,
                    user_daily_loss_pct=p_user_daily,
                    monthly_pnl=monthly_for_owner,
                )
            except (
                OSError,
                RuntimeError,
                ValueError,
                TypeError,
                ArithmeticError,
            ) as exc:
                presend_request = None
                presend_reject = [
                    f"PRESEND owner check unavailable, fail-closed: {exc}"
                ]
            logger.info(
                "owner_presend_check",
                symbol=intent.symbol,
                side=intent.side.value,
                result="REFUSED" if presend_reject else "PASS",
                reasons="; ".join(presend_reject),
                **presend_log,
            )
            if presend_reject:
                self._observe(
                    user_id=uid,
                    request_id=request_id,
                    symbol=symbol,
                    side=side,
                    order_type=order_type,
                    volume=volume,
                    stage=PipelineStage.REJECTED,
                    reason="; ".join(presend_reject),
                )
                self._stage(
                    stages,
                    stage=PipelineStage.RISK_CHECK,
                    status="failed",
                    reason="; ".join(presend_reject),
                    t0=t0,
                    meta={"component": "owner_presend_check", **presend_log},
                )
                result = PipelineResult(
                    request_id=request_id,
                    action=action,
                    outcome="rejected",
                    message="; ".join(presend_reject),
                    stages=stages,
                    rejection_reasons=presend_reject,
                    warnings=list(decision.warnings),
                    checks=dict(decision.checks),
                    calculated_risk=dict(decision.calculated_risk),
                    decision=ExecutionDecision.REJECT.value,
                    latency_ms=(time.perf_counter() - t_pipeline) * 1000.0,
                    idempotent_replay=decision.idempotent_replay,
                )
                result.journal_entry = self._write_journal(result, intent, None, uid)
                return result, decision
        if shadow_mode_enabled() and not _is_manage_intent(intent):
            # Shadow mode (owner 2026-10-24): every live check has passed; the
            # entry is recorded on paper at the checked price, never sent.
            shadow_reason = self._shadow_entry(
                intent=intent,
                request=presend_request,
                presend_log=presend_log,
                equity=owner_presend_ctx[0] if owner_presend_ctx else None,
            )
            self._observe(
                user_id=uid,
                request_id=request_id,
                symbol=symbol,
                side=side,
                order_type=order_type,
                volume=volume,
                stage=PipelineStage.REJECTED,
                reason=shadow_reason,
            )
            result = PipelineResult(
                request_id=request_id,
                action=action,
                outcome="rejected",
                message=shadow_reason,
                stages=stages,
                rejection_reasons=[shadow_reason],
                warnings=list(decision.warnings),
                checks=dict(decision.checks),
                calculated_risk=dict(decision.calculated_risk),
                decision=ExecutionDecision.REJECT.value,
                latency_ms=(time.perf_counter() - t_pipeline) * 1000.0,
                idempotent_replay=decision.idempotent_replay,
            )
            result.journal_entry = self._write_journal(result, intent, None, uid)
            return result, decision
        submit_block = broker_submit_block_reason(intent, user_id=uid)
        if submit_block:
            self._observe(
                user_id=uid,
                request_id=request_id,
                symbol=symbol,
                side=side,
                order_type=order_type,
                volume=volume,
                stage=PipelineStage.REJECTED,
                reason=submit_block,
            )
            result = PipelineResult(
                request_id=request_id,
                action=action,
                outcome="rejected",
                message=submit_block,
                stages=stages,
                rejection_reasons=[submit_block],
                warnings=list(decision.warnings),
                checks=dict(decision.checks),
                calculated_risk=dict(decision.calculated_risk),
                decision=ExecutionDecision.REJECT.value,
                latency_ms=(time.perf_counter() - t_pipeline) * 1000.0,
                idempotent_replay=decision.idempotent_replay,
            )
            result.journal_entry = self._write_journal(result, intent, None, uid)
            return result, decision
        self._observe(
            user_id=uid,
            request_id=request_id,
            symbol=symbol,
            side=side,
            order_type=order_type,
            volume=volume,
            stage=PipelineStage.BROKER_SUBMISSION,
            reason="submitting to broker via Execution Gateway",
        )
        if presend_request is not None and known_fee is not None:
            presend_request = replace(presend_request, commission=known_fee)
        exec_result = self.gateway.submit(
            intent,
            user_id=user_id,
            request_id=request_id,
            request=presend_request,
        )
        if presend_log:
            # Check price vs fill on every robot market order (calibrates
            # OWNER_RR_SLIPPAGE_BUFFER).
            fill_move = ""
            if exec_result.price and presend_request is not None:
                fill_move = str(exec_result.price - presend_request.price)
            logger.info(
                "order_fill_vs_check",
                symbol=intent.symbol,
                side=intent.side.value,
                outcome=exec_result.outcome.value,
                retcode=exec_result.retcode,
                fill_price=str(exec_result.price),
                fill_minus_check=fill_move,
                deal_ticket=exec_result.deal_ticket,
                **presend_log,
            )
        _ = self.gateway.drain_events()
        self._stage(
            stages,
            stage=PipelineStage.BROKER_SUBMISSION,
            status=(
                "ok"
                if exec_result.outcome
                not in {ExecutionOutcome.FAILED, ExecutionOutcome.DISABLED}
                else "failed"
            ),
            reason=exec_result.message,
            t0=t0,
            meta={
                "component": "gateway.mt5_order_send",
                "outcome": exec_result.outcome.value,
                "retcode": exec_result.retcode,
                "comment": exec_result.message,
                "order_ticket": exec_result.order_ticket,
                "deal_ticket": exec_result.deal_ticket,
                "request": intent.to_dict(),
                "response": exec_result.to_dict(),
            },
        )

        if exec_result.outcome is ExecutionOutcome.DISABLED:
            blocked = humanize_reasons([exec_result.message])[0]
            self._observe(
                user_id=uid,
                request_id=request_id,
                symbol=symbol,
                side=side,
                order_type=order_type,
                volume=volume,
                stage=PipelineStage.REJECTED,
                reason=blocked,
            )
            self._stage(
                stages,
                stage=PipelineStage.REJECTED,
                status="blocked",
                reason=blocked,
                t0=t0,
            )
            result = PipelineResult(
                request_id=request_id,
                action=action,
                outcome=exec_result.outcome.value,
                message=exec_result.message,
                stages=stages,
                rejection_reasons=[blocked],
                warnings=list(decision.warnings),
                checks=dict(decision.checks),
                calculated_risk=dict(decision.calculated_risk),
                execution_result=exec_result,
                decision=decision.decision.value,
                latency_ms=(time.perf_counter() - t_pipeline) * 1000.0,
            )
            result.journal_entry = self._write_journal(result, intent, exec_result, uid)
            self._record_order_attempt(
                intent=intent,
                request=request,
                constraints=constraints,
                login=login,
                oms_result=exec_result.outcome.value,
                execution_result=order_attempt_execution_result(
                    order_send_reached=False,
                    ticket=exec_result.order_ticket,
                    outcome=exec_result.outcome.value,
                    retcode=exec_result.retcode,
                    message=exec_result.message,
                ),
                mt5_retcode=exec_result.retcode,
                broker_comment=exec_result.message,
                mt5_ticket=exec_result.order_ticket,
                order_send_reached=False,
            )
            return result, decision

        if exec_result.outcome is ExecutionOutcome.SUCCESS:
            self._observe(
                user_id=uid,
                request_id=request_id,
                symbol=symbol,
                side=side,
                order_type=order_type,
                volume=volume,
                stage=PipelineStage.BROKER_ACCEPTANCE,
                reason="broker accepted order",
                meta={"ticket": exec_result.order_ticket},
            )
            self._stage(
                stages,
                stage=PipelineStage.BROKER_ACCEPTANCE,
                status="ok",
                reason="Broker accepted",
                t0=t0,
                meta={"ticket": exec_result.order_ticket},
            )
            if intent.order_type is OrderType.MARKET:
                self._observe(
                    user_id=uid,
                    request_id=request_id,
                    symbol=symbol,
                    side=side,
                    order_type=order_type,
                    volume=volume,
                    stage=PipelineStage.BROKER_FILL,
                    reason="broker fill reported",
                    meta={
                        "price": str(exec_result.price),
                        "deal": exec_result.deal_ticket,
                    },
                )
                self._stage(
                    stages,
                    stage=PipelineStage.BROKER_FILL,
                    status="ok",
                    reason=f"Filled @ {exec_result.price}",
                    t0=t0,
                )
            for post in (
                PipelineStage.PORTFOLIO_UPDATE,
                PipelineStage.HISTORY,
                PipelineStage.JOURNAL,
                PipelineStage.ANALYTICS,
            ):
                self._observe(
                    user_id=uid,
                    request_id=request_id,
                    symbol=symbol,
                    side=side,
                    order_type=order_type,
                    volume=volume,
                    stage=post,
                    reason=f"post-trade {post.value}",
                )
                self._stage(
                    stages,
                    stage=post,
                    status="ok",
                    reason=f"{post.value} marked for clients (invalidate / refresh)",
                    t0=t0,
                )
        elif exec_result.outcome is ExecutionOutcome.CANCELLED:
            self._observe(
                user_id=uid,
                request_id=request_id,
                symbol=symbol,
                side=side,
                order_type=order_type,
                volume=volume,
                stage=PipelineStage.CANCELLED,
                reason=exec_result.message,
            )
            self._stage(
                stages,
                stage=PipelineStage.CANCELLED,
                status="ok",
                reason=exec_result.message,
                t0=t0,
            )
        else:
            self._observe(
                user_id=uid,
                request_id=request_id,
                symbol=symbol,
                side=side,
                order_type=order_type,
                volume=volume,
                stage=PipelineStage.REJECTED,
                reason=exec_result.message,
            )
            self._stage(
                stages,
                stage=PipelineStage.REJECTED,
                status="failed",
                reason=exec_result.message,
                t0=t0,
            )

        result = PipelineResult(
            request_id=request_id,
            action=action,
            outcome=exec_result.outcome.value,
            message=exec_result.message,
            stages=stages,
            warnings=list(decision.warnings),
            checks=dict(decision.checks),
            calculated_risk=dict(decision.calculated_risk),
            execution_result=exec_result,
            decision=decision.decision.value,
            latency_ms=(time.perf_counter() - t_pipeline) * 1000.0,
            rejection_reasons=(
                humanize_reasons([exec_result.message])
                if exec_result.outcome
                in {ExecutionOutcome.FAILED, ExecutionOutcome.DISABLED}
                else []
            ),
        )
        result.journal_entry = self._write_journal(result, intent, exec_result, uid)
        # DISABLED is excluded by the local outcome type. Compare through
        # object so a runtime DISABLED value still withholds the send.
        outcome_flag: object = exec_result.outcome
        send_reached = outcome_flag is not ExecutionOutcome.DISABLED
        self._record_order_attempt(
            intent=intent,
            request=request,
            constraints=constraints,
            login=login,
            oms_result=exec_result.outcome.value,
            execution_result=order_attempt_execution_result(
                order_send_reached=send_reached,
                ticket=exec_result.order_ticket,
                outcome=exec_result.outcome.value,
                retcode=exec_result.retcode,
                message=exec_result.message,
            ),
            mt5_retcode=exec_result.retcode if send_reached else None,
            broker_comment=exec_result.message,
            mt5_ticket=exec_result.order_ticket,
            order_send_reached=send_reached,
        )
        return result, decision

    def _shadow_entry(
        self,
        *,
        intent: OrderIntent,
        request: Any,
        presend_log: dict[str, str],
        equity: Decimal | None,
    ) -> str:
        """Record a shadow entry, or say why not. Never calls the broker."""
        if request is None or not presend_log or equity is None:
            return (
                "SHADOW_MODE: entry not recorded (no same-tick pre-send check); "
                "nothing sent"
            )
        book = get_shadow_book()
        bid = Decimal(presend_log["check_bid"])
        ask = Decimal(presend_log["check_ask"])
        planned = (
            (abs(request.price - request.stop_loss) + (ask - bid))
            * Decimal("100")
            * request.volume
        )
        blocked = book.entry_block_reason(
            equity=equity, now=utc_now_shadow(), planned_risk_usd=planned
        )
        if blocked:
            return f"{blocked}; nothing sent"
        trade = book.record_entry(
            symbol=intent.symbol,
            side=intent.side.value,
            volume=request.volume,
            entry=request.price,
            stop_loss=request.stop_loss,
            take_profit=request.take_profit,
            bid=bid,
            ask=ask,
            equity=book.shadow_equity(equity),
            plan_price=intent.plan_price,
        )
        persist_shadow_book(book)
        return (
            f"SHADOW_MODE: recorded {trade.id} {trade.side} @ {trade.entry}; not sent"
        )

    def run_cancel(
        self,
        *,
        user_id: UUID,
        request_id: str,
        ticket: int,
        symbol: str = "",
        connected: bool,
    ) -> PipelineResult:
        """Cancel a pending order through the same gated gateway."""
        t_pipeline = time.perf_counter()
        stages: list[PipelineStageRecord] = []
        uid = str(user_id)
        side = "cancel"
        order_type = "pending"
        volume = "0"

        t0 = time.perf_counter()
        self._observe(
            user_id=uid,
            request_id=request_id,
            symbol=symbol or f"ticket:{ticket}",
            side=side,
            order_type=order_type,
            volume=volume,
            stage=PipelineStage.DRAFT,
            reason=f"cancel draft ticket={ticket}",
        )
        self._stage(
            stages,
            stage=PipelineStage.DRAFT,
            status="ok",
            reason=f"Cancel pending ticket {ticket}",
            t0=t0,
        )

        if not connected:
            reason = humanize_reasons(["broker connection not active"])[0]
            self._stage(
                stages,
                stage=PipelineStage.VALIDATION,
                status="failed",
                reason=reason,
                t0=t0,
            )
            result = PipelineResult(
                request_id=request_id,
                action="cancel",
                outcome="rejected",
                message=reason,
                stages=stages,
                rejection_reasons=[reason],
                latency_ms=(time.perf_counter() - t_pipeline) * 1000.0,
            )
            result.journal_entry = self.journal.record(
                user_id=uid,
                request_id=request_id,
                latency_ms=result.latency_ms,
                gateway=self.gateway_name,
                broker=self.broker_name,
                order_id=None,
                ticket=ticket,
                volume=volume,
                price="0",
                slippage=None,
                commission=None,
                swap=None,
                reason=reason,
                execution_result="rejected",
                symbol=symbol,
                side=side,
                order_type=order_type,
                action="cancel",
                stages=[s.to_dict() for s in stages],
            )
            return result

        t0 = time.perf_counter()
        self._observe(
            user_id=uid,
            request_id=request_id,
            symbol=symbol or f"ticket:{ticket}",
            side=side,
            order_type=order_type,
            volume=volume,
            stage=PipelineStage.BROKER_SUBMISSION,
            reason="cancel via Execution Gateway",
        )
        exec_result = self.gateway.cancel(
            ticket, user_id=user_id, request_id=request_id, symbol=symbol
        )
        _ = self.gateway.drain_events()
        self._stage(
            stages,
            stage=PipelineStage.BROKER_SUBMISSION,
            status=(
                "ok" if exec_result.outcome is ExecutionOutcome.SUCCESS else "failed"
            ),
            reason=exec_result.message,
            t0=t0,
            meta={"outcome": exec_result.outcome.value, "retcode": exec_result.retcode},
        )
        if exec_result.outcome is ExecutionOutcome.SUCCESS:
            self._observe(
                user_id=uid,
                request_id=request_id,
                symbol=symbol or f"ticket:{ticket}",
                side=side,
                order_type=order_type,
                volume=volume,
                stage=PipelineStage.CANCELLED,
                reason="pending order cancelled",
            )
            self._stage(
                stages,
                stage=PipelineStage.CANCELLED,
                status="ok",
                reason="Cancelled",
                t0=t0,
            )
        elif exec_result.outcome is ExecutionOutcome.DISABLED:
            self._observe(
                user_id=uid,
                request_id=request_id,
                symbol=symbol or f"ticket:{ticket}",
                side=side,
                order_type=order_type,
                volume=volume,
                stage=PipelineStage.REJECTED,
                reason=humanize_reasons([exec_result.message])[0],
            )

        result = PipelineResult(
            request_id=request_id,
            action="cancel",
            outcome=exec_result.outcome.value,
            message=exec_result.message,
            stages=stages,
            execution_result=exec_result,
            latency_ms=(time.perf_counter() - t_pipeline) * 1000.0,
            rejection_reasons=(
                humanize_reasons([exec_result.message])
                if exec_result.outcome
                in {ExecutionOutcome.FAILED, ExecutionOutcome.DISABLED}
                else []
            ),
        )
        result.journal_entry = self.journal.record(
            user_id=uid,
            request_id=request_id,
            latency_ms=result.latency_ms,
            gateway=self.gateway_name,
            broker=self.broker_name,
            order_id=(
                str(exec_result.order_ticket) if exec_result.order_ticket else None
            ),
            ticket=ticket,
            volume=volume,
            price=str(exec_result.price),
            slippage=None,
            commission=None,
            swap=None,
            reason=result.message,
            execution_result=result.outcome,
            symbol=symbol,
            side=side,
            order_type=order_type,
            action="cancel",
            stages=[s.to_dict() for s in stages],
        )
        return result

    def _write_journal(
        self,
        result: PipelineResult,
        intent: OrderIntent,
        exec_result: ExecutionResult | None,
        user_id: str,
    ) -> dict[str, Any]:
        slip = None
        if exec_result is not None and intent.price is not None and exec_result.price:
            try:
                slip = str(abs(exec_result.price - intent.price))
            except Exception:
                slip = None
        return self.journal.record(
            user_id=user_id,
            request_id=result.request_id,
            latency_ms=result.latency_ms,
            gateway=self.gateway_name,
            broker=self.broker_name,
            order_id=(
                str(exec_result.order_ticket)
                if exec_result and exec_result.order_ticket
                else None
            ),
            ticket=exec_result.order_ticket if exec_result else None,
            volume=str(intent.volume.value),
            price=str(exec_result.price) if exec_result else "0",
            slippage=slip,
            commission=None,
            swap=None,
            reason=result.message,
            execution_result=result.outcome,
            symbol=intent.symbol,
            side=intent.side.value,
            order_type=intent.order_type.value,
            action=result.action,
            stages=[s.to_dict() for s in result.stages],
            meta={
                "decision": result.decision,
                "oms_kind": intent.oms_kind,
                "position": intent.position,
                "retcode": exec_result.retcode if exec_result else None,
                "deal_ticket": exec_result.deal_ticket if exec_result else None,
                "request_payload": intent.to_dict(),
                "response_payload": exec_result.to_dict() if exec_result else None,
                "rejection_reasons": list(result.rejection_reasons),
            },
        )
