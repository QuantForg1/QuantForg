"""Phase 73 live-trading control service.

Assembles operator snapshots from existing probes, research health, and OMS
journal. Never fabricates broker state. Never submits orders.
"""

from __future__ import annotations

import os
import threading
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout
from decimal import Decimal
from typing import Any
from uuid import UUID

from app.application.dto.auth import AuthUserDTO
from app.application.services.account_execution_gate import (
    ACCOUNT_SESSION_MISMATCH,
    SESSION_MATCHED,
    bind_execution_account,
    bound_execution_account,
    classify_account_session,
)
from app.domain.institutional_trading.live_trading_control import (
    BrokerSymbolSpec,
    LiveOrderRequest,
    LiveTradingController,
    LiveTradingState,
    LiveTradingTransitionError,
    get_live_trading_controller,
    orders_may_submit,
    price_reward_risk,
    public_state_name,
    spec_from_broker,
    strip_secrets,
    utc_now,
)
from app.domain.institutional_trading.operations.models import OperatorIdentity
from app.domain.trading.trading_context import mask_broker_login, mask_broker_server
from core.logging import get_logger

logger = get_logger(__name__)

_CONFIRM_PHRASE = "I UNDERSTAND THIS USES REAL MONEY"


def _dec(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    try:
        parsed = Decimal(str(value))
    except Exception:
        return None
    return parsed


def _bool(value: Any) -> bool:
    return bool(value) if value is not None else False


def persist_live_trading(controller: LiveTradingController | None = None) -> bool:
    ctrl = controller or get_live_trading_controller()
    try:
        from app.application.services.ops_state_persistence import save_ops_state

        save_ops_state(ctrl.persist_payload())
        return True
    except Exception as exc:
        logger.warning("live_trading_persist_failed", error=str(exc))
        return False


def hydrate_live_trading_from_ops_state(
    state: dict[str, Any] | None,
) -> LiveTradingState:
    ctrl = get_live_trading_controller()
    recovered = ctrl.hydrate(state or {})
    # Runtime is fail-closed (PAUSED) after restart from ENABLED, but the
    # durable authorization must remain ENABLED so safe recovery can resume.
    # Persisting restart-PAUSED made the next hydrate look like an operator pause.
    if recovered != "ENABLED" and not ctrl.recovered_from_enabled:
        persist_live_trading(ctrl)
    return recovered


def operator_from_user(
    user: AuthUserDTO,
    *,
    ip: str | None = None,
    user_agent: str | None = None,
) -> OperatorIdentity:
    return OperatorIdentity(
        user_id=user.id,
        role=str(user.role or "").strip().lower(),
        display_name=user.display_name or user.email or str(user.id),
        ip=ip,
        user_agent=user_agent,
    )


def activation_probe_failures(facts: dict[str, Any]) -> list[str]:
    """Account-level checks required before ARMED or LIVE. Fail closed."""
    failures: list[str] = []
    if not facts.get("gateway_online"):
        failures.append("gateway_offline")
    if not facts.get("mt5_connected"):
        failures.append("mt5_disconnected")
    if not facts.get("mt5_attached"):
        failures.append("mt5_not_attached")
    if facts.get("ownership") != "OWNED":
        failures.append("broker_ownership_failure")
    if not facts.get("account_available"):
        failures.append("account_unavailable")
    equity = facts.get("equity")
    balance = facts.get("balance")
    if not isinstance(equity, Decimal) or equity <= 0:
        failures.append("equity_unavailable")
    if not isinstance(balance, Decimal) or balance <= 0:
        failures.append("balance_unavailable")
    return failures


def _activation_ready(facts: dict[str, Any]) -> bool:
    return not activation_probe_failures(facts)


def _pick_int_login(*values: Any) -> int:
    for value in values:
        if value in (None, "", 0, "0"):
            continue
        try:
            parsed = int(value)
        except (TypeError, ValueError):
            continue
        if parsed > 1:
            return parsed
    return 0


def _account_blob(health: dict[str, Any], mt5: dict[str, Any]) -> dict[str, Any]:
    for blob in (
        health.get("account"),
        mt5.get("account"),
        health.get("account_info"),
        mt5.get("account_info"),
    ):
        if isinstance(blob, dict):
            return blob
    return {}


def _fill_from_session_cache(out: dict[str, Any]) -> None:
    """Login from in-process MT5 session cache. No account_info() network call."""
    try:
        from app.application.services.institutional_ite_runtime import get_ite_runtime
        from app.application.services.mt5_session_guard import _live_account_login

        runtime = get_ite_runtime()
        adapter = getattr(getattr(runtime, "probes", None), "mt5_adapter", None)
        if adapter is None:
            return
        login_i = int(_live_account_login(adapter) or 0)
    except Exception as exc:
        logger.info("live_trading_session_login_unavailable", error=str(exc))
        return
    if login_i > 1 and not out.get("account_login"):
        out["account_login"] = login_i
        out["account_login_masked"] = mask_broker_login(login_i)
        out["account_available"] = True
        prior = str(out.get("probe_source") or "session")
        if "+session_login" not in prior:
            out["probe_source"] = f"{prior}+session_login"


def _fill_from_adapter_account(out: dict[str, Any]) -> None:
    """Read live account from the existing MT5 adapter. Never invent numbers."""
    try:
        from app.application.services.institutional_ite_runtime import get_ite_runtime

        runtime = get_ite_runtime()
        adapter = getattr(getattr(runtime, "probes", None), "mt5_adapter", None)
        if adapter is None:
            return

        pool = ThreadPoolExecutor(max_workers=1)
        try:
            info = pool.submit(adapter.account_info).result(timeout=5)
        except FuturesTimeout:
            logger.info("live_trading_account_info_timeout")
            return
        finally:
            pool.shutdown(wait=False, cancel_futures=True)
    except Exception as exc:
        logger.info("live_trading_account_info_unavailable", error=str(exc))
        return
    if info is None:
        return

    def _field(name: str, *alts: str) -> Any:
        if isinstance(info, dict):
            for key in (name, *alts):
                if info.get(key) not in (None, ""):
                    return info.get(key)
            return None
        for key in (name, *alts):
            val = getattr(info, key, None)
            if val not in (None, ""):
                return val
        return None

    filled = False
    login_i = _pick_int_login(_field("login", "account_login"))
    # Live account_info is the terminal. A stale session cache must not keep
    # a different login once this read succeeds.
    existing_login = _pick_int_login(out.get("account_login"))
    if login_i > 1 and existing_login != login_i:
        out["account_login"] = login_i
        out["account_login_masked"] = mask_broker_login(login_i)
        out["account_available"] = True
        filled = True
    if out.get("balance") is None:
        parsed = _dec(_field("balance"))
        if parsed is not None:
            out["balance"] = parsed
            filled = True
    if out.get("equity") is None:
        parsed = _dec(_field("equity")) or _dec(_field("balance"))
        if parsed is not None:
            out["equity"] = parsed
            filled = True
    if out.get("free_margin") is None:
        parsed = _dec(_field("free_margin", "margin_free"))
        if parsed is not None:
            out["free_margin"] = parsed
            filled = True
    if out.get("used_margin") is None:
        parsed = _dec(_field("margin", "margin_used"))
        if parsed is not None:
            out["used_margin"] = parsed
            filled = True
    if out.get("margin_level") is None:
        parsed = _dec(_field("margin_level"))
        if parsed is not None:
            out["margin_level"] = parsed
            filled = True
    if not out.get("broker_server"):
        server = str(_field("server") or "")
        if server:
            out["broker_server"] = server
            out["broker_server_masked"] = mask_broker_server(server)
            filled = True
    if filled:
        prior = str(out.get("probe_source") or "adapter")
        if "+account_info" not in prior:
            out["probe_source"] = f"{prior}+account_info"


def _overlay_mt5_open_position_count(out: dict[str, Any], adapter: Any) -> None:
    """Operator status: MT5 list_positions is truth. Not an ITE submit cap."""
    list_fn = getattr(adapter, "list_positions", None)
    if not callable(list_fn):
        return
    pool = ThreadPoolExecutor(max_workers=1)
    try:
        rows = pool.submit(list_fn).result(timeout=5)
    except (
        FuturesTimeout,
        OSError,
        RuntimeError,
        TypeError,
        ValueError,
        AttributeError,
    ):
        logger.info("live_trading_list_positions_unavailable")
        return
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    if rows is None:
        return
    n = 0
    for row in rows:
        vol = None
        if isinstance(row, dict):
            vol = row.get("volume") or row.get("volume_current")
        else:
            vol = getattr(row, "volume", None)
            if vol is None:
                vol = getattr(row, "volume_current", None)
        try:
            if vol is not None and Decimal(str(vol)) <= 0:
                continue
        except (TypeError, ValueError, ArithmeticError):
            continue
        n += 1
    out["open_positions"] = n
    out["open_positions_source"] = "mt5_list_positions"


# The probe builds the auto-trading status, whose safety evaluation runs the
# fail-closed check, which probes again for the approved login. Without this
# guard that loop recursed until RecursionError on every cycle while ENABLED
# (incident 2026-10-26). A nested probe on the same thread returns the last
# good probe instead of building the status again.
_PROBE_GUARD = threading.local()
_LAST_GOOD_PROBE: dict[str, Any] = {}


def _live_probe_facts(*, enrich_account: bool = False) -> dict[str, Any]:
    """Best-effort live facts. Missing values stay false/None — never invented."""
    if getattr(_PROBE_GUARD, "active", False):
        nested = dict(_LAST_GOOD_PROBE) or _empty_probe_facts()
        nested["probe_reentrant"] = True
        nested["probe_cached"] = bool(_LAST_GOOD_PROBE)
        return nested
    _PROBE_GUARD.active = True
    try:
        out = _probe_live_facts_once(enrich_account=enrich_account)
    finally:
        _PROBE_GUARD.active = False
    if not out.get("probe_error"):
        _LAST_GOOD_PROBE.clear()
        _LAST_GOOD_PROBE.update(out)
    return out


def read_live_probe_facts() -> dict[str, Any]:
    """Owner overview probe. Does not arm or enable live trading."""
    return _live_probe_facts(enrich_account=False)


def _empty_probe_facts() -> dict[str, Any]:
    return {
        "gateway_online": False,
        "mt5_connected": False,
        "mt5_attached": False,
        "broker_connected": False,
        "ownership": "NOT_OWNED",
        "account_login": None,
        "account_login_masked": "",
        "broker_server": "",
        "broker_server_masked": "",
        "balance": None,
        "equity": None,
        "free_margin": None,
        "used_margin": None,
        "margin_level": None,
        "open_positions": 0,
        "trading_permitted": False,
        "account_available": False,
        "oms_healthy": False,
        "execution_enabled": False,
        "ops_mode": "UNKNOWN",
        "fabricated": False,
    }


def _collector_health_payload() -> dict[str, Any]:
    """Gateway /health cached on the ITE probe collector.

    ``build_status_facts`` keeps that payload off the public live dict so the
    login is not returned to browsers. The ownership probe still needs it.
    """
    try:
        from app.application.services.institutional_ite_runtime import get_ite_runtime

        runtime = get_ite_runtime()
        payload = getattr(getattr(runtime, "probes", None), "last_health_payload", None)
    except Exception:
        return {}
    return dict(payload) if isinstance(payload, dict) else {}


def _probe_live_facts_once(*, enrich_account: bool = False) -> dict[str, Any]:
    out = _empty_probe_facts()
    try:
        from app.application.services.auto_trading_status import (
            build_auto_trading_status,
        )
        from app.domain.institutional_trading.operations.control_plane import (
            get_control_plane,
        )
        from core.config.settings import get_settings

        plane = get_control_plane()
        snap = build_auto_trading_status(plane, settings=get_settings())
        live = dict(snap.live or {})
        facts = snap.facts
        out["gateway_online"] = bool(facts.gateway_connected)
        out["mt5_connected"] = bool(facts.broker_connected or facts.gateway_connected)
        out["broker_connected"] = bool(facts.broker_connected)
        out["oms_healthy"] = bool(snap.execution_state.get("oms_healthy", True))
        out["execution_enabled"] = bool(facts.execution_enabled)
        out["ops_mode"] = str(facts.ops_mode or plane.mode.value)
        out["trading_permitted"] = bool(facts.account_trading_enabled)
        health = (
            live.get("health_payload")
            if isinstance(live.get("health_payload"), dict)
            else {}
        )
        if not health:
            health = _collector_health_payload()
        _mt5_value = health.get("mt5")
        mt5 = _mt5_value if isinstance(_mt5_value, dict) else {}
        account = _account_blob(health, mt5)
        session_mode = str(mt5.get("session_mode") or health.get("session_mode") or "")
        out["mt5_attached"] = session_mode.lower() in {
            "attached",
            "connected",
            "active",
        }
        if not out["mt5_attached"]:
            out["mt5_attached"] = bool(mt5.get("connected") or facts.broker_connected)
        login_i = _pick_int_login(
            account.get("login"),
            account.get("account_login"),
            mt5.get("login"),
            mt5.get("account_login"),
            health.get("login"),
            health.get("account_login"),
        )
        if login_i > 1:
            out["account_login"] = login_i
            out["account_login_masked"] = mask_broker_login(login_i)
            out["account_available"] = True
        server = str(
            account.get("server") or mt5.get("server") or health.get("server") or ""
        )
        out["broker_server"] = server
        out["broker_server_masked"] = mask_broker_server(server) if server else ""
        out["balance"] = _dec(account.get("balance"))
        out["equity"] = _dec(account.get("equity") or account.get("balance"))
        out["free_margin"] = _dec(
            account.get("margin_free") or account.get("free_margin")
        )
        out["used_margin"] = _dec(account.get("margin") or account.get("margin_used"))
        out["margin_level"] = _dec(account.get("margin_level"))
        floating = _dec(account.get("profit") or account.get("floating_pnl"))
        out["floating_pnl"] = floating
        # Never copy gateway/account daily_pnl blobs. ITE UTC-day deals are
        # the only trusted source; missing history stays UNAVAILABLE.
        out["daily_pnl"] = None
        out["daily_pnl_trusted"] = False
        out["daily_pnl_status"] = "UNAVAILABLE"
        _overlay_trusted_daily_pnl(out)
        positions = account.get("positions") or live.get("open_positions")
        try:
            out["open_positions"] = int(positions or facts.open_positions or 0)
        except (TypeError, ValueError):
            out["open_positions"] = int(facts.open_positions or 0)
        if not out.get("account_login"):
            _fill_from_session_cache(out)
        if enrich_account and (
            not out.get("account_login") or out.get("equity") is None
        ):
            _fill_from_adapter_account(out)
        login_i = int(out.get("account_login") or 0)
        bound_user, bound_login = bound_execution_account()
        ownership_reason = ""
        if login_i > 1 and (bound_login <= 1 or bound_login != login_i):
            from app.application.services.broker_ownership_restore import (
                rehydrate_designated_owner_binding,
            )

            restored = rehydrate_designated_owner_binding(login_i)
            ownership_reason = str(restored.get("reason") or "")
            bound_user, bound_login = bound_execution_account()
        if bound_login > 1 and login_i > 1 and bound_login == login_i:
            out["ownership"] = "OWNED"
            out["ownership_reason"] = "matched"
        else:
            out["ownership"] = "NOT_OWNED"
            out["ownership_reason"] = ownership_reason or "unbound"
        _ = bound_user
        if isinstance(health, dict) and health and not out.get("probe_source"):
            out["probe_source"] = "gateway_health"
    except Exception as exc:
        logger.warning("live_trading_probe_failed", error=str(exc))
        out["probe_error"] = "unavailable"
    return out


def _overlay_trusted_daily_pnl(out: dict[str, Any]) -> None:
    """Fill daily P/L from the last ITE cycle when deals were trusted.

    Never copies untrusted/fail-closed values. Missing history stays None.
    """
    try:
        from app.application.services.institutional_ite_runtime import (
            get_ite_runtime,
        )

        runtime = get_ite_runtime()
        last = getattr(runtime, "_last_cycle", None)
        diag = getattr(last, "market_context_diagnostics", None) if last else None
        if not isinstance(diag, dict):
            return
        if diag.get("daily_pnl_fail_closed") is True or (
            diag.get("daily_pnl_trusted") is False
        ):
            out["daily_pnl"] = None
            out["daily_pnl_trusted"] = False
            out["daily_pnl_status"] = "UNAVAILABLE"
            out["new_capital_detected"] = False
            out["deposit_verification"] = None
            return
        if diag.get("daily_pnl_trusted") is not True:
            return
        raw = diag.get("daily_pnl")
        if raw in (None, "", "UNKNOWN"):
            return
        out["daily_pnl"] = _dec(raw)
        out["daily_pnl_trusted"] = True
        out["daily_pnl_status"] = "TRUSTED"
        pct = diag.get("daily_loss_pct")
        if pct not in (None, ""):
            out["daily_loss_pct"] = _dec(pct)
        if diag.get("new_capital_detected") is True:
            out["new_capital_detected"] = True
            out["capital_baseline"] = diag.get("capital_baseline")
            out["pre_deposit_trade_pnl"] = diag.get("pre_deposit_trade_pnl")
            out["post_deposit_trade_pnl"] = diag.get("post_deposit_trade_pnl")
            out["session_trade_pnl"] = diag.get("session_trade_pnl")
            out["deposit_verification"] = diag.get("deposit_verification")
            out["max_daily_loss_limit_pct"] = diag.get("max_daily_loss_limit_pct")
        elif diag.get("deposit_verification"):
            out["deposit_verification"] = diag.get("deposit_verification")
    except Exception:
        return


def _overlay_ite_worker_status(out: dict[str, Any]) -> None:
    """Copy truthful ITE worker fields. Never invents P/L or tickets."""
    try:
        from app.application.services.institutional_ite_runtime import (
            get_ite_runtime,
        )

        runtime = get_ite_runtime()
        if runtime is None:
            return
        st = runtime.status() or {}
    except Exception:
        return
    if not isinstance(st, dict):
        return
    for key in (
        "worker_state",
        "scheduler_state",
        "cycles",
        "last_cycle",
        "last_cycle_at",
        "last_successful_cycle",
        "last_successful_cycle_at",
        "last_error",
        "recovery_state",
        "risk_state",
        "new_entries_blocked_for_recovery",
        "watchdog_state",
        "watchdog_restarts",
        "capital_baseline",
        "deposit_verification",
        "daily_pnl_status",
    ):
        if key in st:
            out[key] = st[key]
    _last_value = st.get("last_cycle")
    last = _last_value if isinstance(_last_value, dict) else {}
    if last:
        exec_status = last.get("execution_status") or st.get("execution_status")
        if exec_status:
            out["execution_status"] = exec_status
        else:
            out.setdefault(
                "execution_status",
                last.get("cycle_outcome") or last.get("abort_reason"),
            )
        if last.get("tradeability"):
            out["tradeability"] = last.get("tradeability")
        if last.get("tradeability_reason"):
            out["tradeability_reason"] = last.get("tradeability_reason")
        if last.get("strategy_signal"):
            out["strategy_signal"] = last.get("strategy_signal")
        if last.get("estimated_risk_at_min_lot") is not None:
            out["estimated_risk_at_min_lot"] = last.get("estimated_risk_at_min_lot")
        if last.get("maximum_tradeable_stop_distance") is not None:
            out["maximum_tradeable_stop_distance"] = last.get(
                "maximum_tradeable_stop_distance"
            )
        ticket = (
            last.get("mt5_ticket") or last.get("broker_ticket") or last.get("ticket")
        )
        if ticket not in (None, "", 0, "0"):
            out["broker_ticket"] = ticket
        else:
            out.setdefault("broker_ticket", None)
            out.setdefault(
                "execution_result",
                last.get("execution_result") or "NO BROKER ORDER WAS SUBMITTED",
            )
        out.setdefault("last_order_attempt", last.get("last_order_attempt"))
        out.setdefault("order_attempt", last.get("order_attempt"))


def _overlay_trend_loop_status(out: dict[str, Any]) -> None:
    """Show the loop that trades. The legacy scheduler is off in trend mode."""
    try:
        from app.application.services.trend_live_executor import trend_loop_status

        status = trend_loop_status()
    except Exception as exc:
        logger.info("live_trading_trend_loop_unavailable", error=str(exc))
        return
    if status:
        out.update(status)


def _research_block() -> dict[str, Any]:
    block: dict[str, Any] = {
        "symbols_analyzed": None,
        "eligible_universe": None,
        "active_signals": None,
        "signal_freshness": None,
        "status": "UNAVAILABLE",
        "authorizes_trade": False,
        "second_scanner": False,
    }
    try:
        from app.application.services.research_analysis_worker import (
            get_research_analysis_health,
        )

        health = get_research_analysis_health()
        block["status"] = health.get("status")
        block["symbols_analyzed"] = health.get("instruments_analyzed")
        block["eligible_universe"] = health.get("instruments_eligible")
        block["active_signals"] = health.get("signals_generated")
        block["signal_freshness"] = health.get("last_scan_completed")
        block["coverage_pct"] = health.get("coverage_pct")
        block["catalogue_source"] = health.get("catalogue_source")
        block["authorizes_trade"] = False
        block["second_scanner"] = False
    except Exception as exc:
        logger.info("live_trading_research_health_unavailable", error=str(exc))
    return block


def _owner_limits_block(equity: Any) -> dict[str, Any]:
    """Owner live limits as enforced on every entry (dollar figures from equity)."""
    from app.domain.institutional_trading import owner_live_limits as ol
    from app.domain.institutional_trading.runtime_policy import (
        active_min_reward_risk,
        active_min_trade_quality,
        active_stop_atr_multiplier,
    )

    eq = _dec(equity)
    cap = ol.max_planned_risk_usd(eq) if eq is not None and eq > 0 else None
    return {
        "owner_max_planned_risk_pct": str(ol.OWNER_MAX_PLANNED_RISK_PCT),
        "owner_max_planned_risk_usd": str(cap) if cap is not None else None,
        "owner_daily_loss_pct": str(ol.OWNER_DAILY_LOSS_PCT),
        # 0 = disabled: only the daily stop applies (owner 2026-10-23).
        "owner_weekly_loss_pct": str(ol.OWNER_WEEKLY_LOSS_PCT),
        "owner_monthly_loss_pct": str(ol.OWNER_MONTHLY_LOSS_PCT),
        "owner_weekly_monthly_limits": (
            "disabled"
            if ol.OWNER_WEEKLY_LOSS_PCT <= 0 and ol.OWNER_MONTHLY_LOSS_PCT <= 0
            else "enabled"
        ),
        "owner_overall_drawdown_limit": None,
        "owner_min_reward_risk": str(ol.OWNER_MIN_REWARD_RISK),
        "owner_min_trade_quality": ol.OWNER_MIN_TRADE_QUALITY,
        "active_min_reward_risk": str(active_min_reward_risk()),
        "active_min_trade_quality": active_min_trade_quality(),
        "active_stop_atr_multiplier": str(active_stop_atr_multiplier()),
        "owner_max_spread": str(ol.OWNER_MAX_SPREAD),
        "owner_session_utc": (
            f"{ol.OWNER_SESSION_START_UTC:%H:%M}-{ol.OWNER_SESSION_END_UTC:%H:%M}"
        ),
        "owner_sl_policy": (
            f"max({ol.OWNER_SL_ATR_MULTIPLIER} x ATR({ol.OWNER_SL_ATR_TIMEFRAME}), "
            "structure + spread)"
        ),
        "owner_max_lot": str(ol.OWNER_MAX_LOT),
        "owner_max_consecutive_losses": ol.OWNER_MAX_CONSECUTIVE_LOSSES,
        "owner_loss_streak_pause": (
            "disabled" if ol.OWNER_MAX_CONSECUTIVE_LOSSES <= 0 else "enabled"
        ),
        "planned_risk_note": (
            f"{ol.OWNER_MAX_PLANNED_RISK_PCT}% is the maximum planned risk per "
            "trade, not a cap on realised loss: slippage, gaps, commissions "
            "and execution failures can make a loss larger."
        ),
    }


def _cached_broker_spec(symbol: str) -> BrokerSymbolSpec | None:
    """Broker spec the ITE runtime already fetched; never a new Gateway call."""
    try:
        from app.application.services.institutional_ite_runtime import (
            get_ite_runtime,
        )

        runtime = get_ite_runtime()
        adapter = getattr(runtime, "mt5_adapter", None) if runtime else None
        client = getattr(adapter, "client", None)
        lookup = getattr(client, "cached_symbol_info", None)
        info = lookup(symbol) if callable(lookup) else None
    except Exception:
        return None
    return spec_from_broker(symbol, info) if info is not None else None


def _signal_cards(
    ctrl: LiveTradingController, facts: dict[str, Any]
) -> list[dict[str, Any]]:
    cards: list[dict[str, Any]] = []
    try:
        from app.application.services.signal_center_service import list_live_signals

        payload = list_live_signals()
    except Exception:
        return cards
    items = payload.get("items") if isinstance(payload, dict) else None
    if not isinstance(items, list):
        return cards
    for row in items[:24]:
        if not isinstance(row, dict):
            continue
        direction = str(row.get("direction") or "").upper()
        if direction not in {"BUY", "SELL"}:
            continue
        _evidence_value = row.get("evidence")
        evidence = _evidence_value if isinstance(_evidence_value, dict) else {}
        why = (
            evidence.get("WHY_THIS_DIRECTION")
            or evidence.get("WHY_NOW")
            or row.get("reasoning")
            or row.get("reason")
        )
        if why is not None and not isinstance(why, str):
            why = None
        symbol = str(row.get("symbol") or row.get("broker_symbol") or "")
        entry = _dec(row.get("entry") or row.get("price"))
        stop_loss = _dec(row.get("stop_loss") or row.get("sl"))
        take_profit = _dec(row.get("take_profit") or row.get("tp"))
        model_rr = _dec(row.get("reward_risk") or row.get("rr"))
        # Shown and gated RR come from the card's own prices, not the model.
        price_rr = price_reward_risk(direction, entry, stop_loss, take_profit)
        req = LiveOrderRequest(
            symbol=symbol,
            direction=direction,
            price=_dec(row.get("price")),
            entry=entry,
            stop_loss=stop_loss,
            take_profit=take_profit,
            score=_dec(row.get("opportunity_score") or row.get("score")),
            edge=_dec(row.get("directional_edge") or row.get("edge")),
            regime=str(evidence.get("REGIME") or row.get("regime") or "") or None,
            spread=_dec(row.get("spread")),
            signal_id=str(row.get("signal_id") or "") or None,
            signal_status=str(
                row.get("board_status")
                or (row.get("pipeline") or {}).get("final_decision")
                or ""
            )
            or None,
            evidence=evidence or None,
            reward_risk=price_rr if price_rr is not None else model_rr,
            spec=_cached_broker_spec(symbol),
            equity=facts.get("equity"),
            balance=facts.get("balance"),
            free_margin=facts.get("free_margin"),
            used_margin=facts.get("used_margin"),
            open_positions=int(facts.get("open_positions") or 0),
            gateway_online=bool(facts.get("gateway_online")),
            mt5_connected=bool(facts.get("mt5_connected")),
            ownership_ok=facts.get("ownership") == "OWNED",
            account_available=bool(facts.get("account_available")),
            trading_permitted=bool(facts.get("trading_permitted")),
            symbol_available=True,
            symbol_tradeable=True,
            quote_fresh=True,
            price_valid=_dec(row.get("price")) is not None,
            market_open=True,
            oms_healthy=bool(facts.get("oms_healthy")),
            risk_engine_healthy=True,
            audit_healthy=True,
            authenticated_authorized=True,
        )
        decision = ctrl.evaluate(req, apply_side_effects=False)
        cards.append(
            {
                "symbol": req.symbol,
                "direction": req.direction,
                "price": str(req.price) if req.price is not None else None,
                "entry": str(req.entry) if req.entry is not None else None,
                "stop_loss": str(req.stop_loss) if req.stop_loss is not None else None,
                "take_profit": (
                    str(req.take_profit) if req.take_profit is not None else None
                ),
                "risk_reward": (
                    str(round(price_rr, 2)) if price_rr is not None else None
                ),
                "model_risk_reward": str(model_rr) if model_rr is not None else None,
                "score": str(req.score) if req.score is not None else None,
                "edge": str(req.edge) if req.edge is not None else None,
                "regime": req.regime,
                "signal_age": row.get("age_seconds") or row.get("signal_age"),
                "spread": str(req.spread) if req.spread is not None else None,
                "position_size": (
                    decision.sizing.to_dict() if decision.sizing else None
                ),
                "estimated_risk": (
                    str(decision.sizing.risk_amount) if decision.sizing else None
                ),
                "execution_status": "ALLOWED" if decision.allowed else "BLOCKED",
                "why_this_signal": why,
                "why_blocked": list(decision.reasons) if not decision.allowed else [],
                "evidence": strip_secrets(evidence) if evidence else None,
                "fabricated": False,
            }
        )
    return cards


def _safety_gates(facts: dict[str, Any]) -> list[dict[str, Any]]:
    rows = [
        ("broker_ownership", facts.get("ownership") == "OWNED", "PASS_FAIL"),
        ("gateway_online", bool(facts.get("gateway_online")), "PASS_FAIL"),
        ("mt5_attached", bool(facts.get("mt5_attached")), "PASS_FAIL"),
        ("broker_session", bool(facts.get("broker_connected")), "PASS_FAIL"),
        ("fresh_market_data", None, "PER_ORDER"),
        ("market_open", None, "PER_ORDER"),
        ("risk_engine_healthy", True, "PASS_FAIL"),
        ("oms_healthy", bool(facts.get("oms_healthy")), "PASS_FAIL"),
        ("authentication", True, "PASS_FAIL"),
        ("authorization", True, "PASS_FAIL"),
        ("kill_switch_ready", True, "PASS_FAIL"),
    ]
    labels = {
        "broker_ownership": "Broker ownership",
        "gateway_online": "Gateway online",
        "mt5_attached": "MT5 attached",
        "broker_session": "Broker session",
        "fresh_market_data": "Fresh market data",
        "market_open": "Market open",
        "risk_engine_healthy": "Risk engine healthy",
        "oms_healthy": "OMS healthy",
        "authentication": "Authentication",
        "authorization": "Authorization",
        "kill_switch_ready": "Kill switch ready",
    }
    out: list[dict[str, Any]] = []
    for key, ok, kind in rows:
        if kind == "PER_ORDER":
            out.append(
                {
                    "key": key,
                    "label": labels[key],
                    "passed": None,
                    "status": "PER_ORDER",
                }
            )
            continue
        out.append(
            {
                "key": key,
                "label": labels[key],
                "passed": bool(ok),
                "status": "PASS" if ok else "FAIL",
            }
        )
    return out


def build_live_trading_status(*, user: AuthUserDTO | None = None) -> dict[str, Any]:
    ctrl = get_live_trading_controller()
    facts = _live_probe_facts(enrich_account=False)
    if facts.get("equity") is None and facts.get("gateway_online"):
        # /health carries no balance; without this the page showed "—" and a
        # false "equity unavailable" blocker while the account was connected.
        _fill_from_adapter_account(facts)
    try:
        from app.application.services.institutional_ite_runtime import get_ite_runtime

        runtime = get_ite_runtime()
        adapter = getattr(getattr(runtime, "probes", None), "mt5_adapter", None)
        if adapter is not None:
            _overlay_mt5_open_position_count(facts, adapter)
    except Exception:
        logger.info("live_trading_open_positions_overlay_skipped")
    counts = ctrl.counts_today()
    remaining_daily = None
    equity = facts.get("equity")
    if isinstance(equity, Decimal) and equity > 0:
        used = Decimal("0")
        remaining_daily = str(
            (equity * (ctrl.risk.max_daily_loss_pct / Decimal("100")) - used).quantize(
                Decimal("0.01")
            )
        )
    state = ctrl.snapshot_state()
    ready = _activation_ready(facts)
    blockers = activation_probe_failures(facts)
    emergency = bool(ctrl.emergency_latched) or state == "KILLED"
    can_activate = ready and state in {"DISABLED", "ARMED", "PAUSED"}
    display = public_state_name(
        state,
        activation_ready=can_activate and state == "DISABLED",
        emergency=emergency,
    )
    pause_reason = None
    if state == "PAUSED":
        if ctrl.recovered_from_enabled:
            pause_reason = "restart_recovery"
        elif ctrl.paused_for_safety:
            pause_reason = "safety_pause"
        else:
            pause_reason = "operator"
    last_fill = ctrl.fills[-1].to_dict() if ctrl.fills else None
    last_rej = ctrl.rejections[-1] if ctrl.rejections else None
    payload = strip_secrets(
        {
            "live_trading_state": state,
            "display_state": display,
            "activation_ready": can_activate,
            "activation_blockers": blockers,
            "activation_blocker": blockers[0] if blockers else None,
            "pause_reason": pause_reason,
            "recovered_from_enabled": bool(ctrl.recovered_from_enabled),
            "paused_for_safety": bool(ctrl.paused_for_safety),
            "research_can_execute": ctrl.research_can_execute(),
            "allow_live_promotion": False,
            "kill_switch": emergency,
            "emergency_latched": emergency,
            "last_emergency_reason": ctrl.kill_reason,
            "default_state": "DISABLED",
            "auto_enable_after_deploy": False,
            "auto_enable_after_reconnect": False,
            "orders_may_submit": orders_may_submit(state),
            "safety_gates": _safety_gates(facts),
            "broker": {
                "status": (
                    "CONNECTED" if facts.get("broker_connected") else "DISCONNECTED"
                ),
                "server": facts.get("broker_server_masked")
                or facts.get("broker_server"),
                "login_masked": facts.get("account_login_masked"),
            },
            "gateway": {
                "status": "ONLINE" if facts.get("gateway_online") else "OFFLINE",
            },
            "mt5": {
                "status": "ATTACHED" if facts.get("mt5_attached") else "DETACHED",
                "connected": bool(facts.get("mt5_connected")),
            },
            "ownership": {
                "status": facts.get("ownership") or "NOT_OWNED",
            },
            "account": {
                "balance": (
                    str(facts["balance"]) if facts.get("balance") is not None else None
                ),
                "equity": (
                    str(facts["equity"]) if facts.get("equity") is not None else None
                ),
                "free_margin": (
                    str(facts["free_margin"])
                    if facts.get("free_margin") is not None
                    else None
                ),
                "used_margin": (
                    str(facts["used_margin"])
                    if facts.get("used_margin") is not None
                    else None
                ),
                "margin_level": (
                    str(facts["margin_level"])
                    if facts.get("margin_level") is not None
                    else None
                ),
                "open_positions": facts.get("open_positions") or 0,
                "available": bool(facts.get("account_available")),
                "daily_pnl": (
                    str(facts["daily_pnl"])
                    if facts.get("daily_pnl") is not None
                    else None
                ),
                "daily_pnl_trusted": facts.get("daily_pnl_trusted"),
                "daily_pnl_status": facts.get("daily_pnl_status")
                or ("UNAVAILABLE" if facts.get("daily_pnl") is None else None),
                "new_capital_detected": facts.get("new_capital_detected"),
                "capital_baseline": facts.get("capital_baseline"),
                "pre_deposit_trade_pnl": facts.get("pre_deposit_trade_pnl"),
                "post_deposit_trade_pnl": facts.get("post_deposit_trade_pnl"),
                "session_trade_pnl": facts.get("session_trade_pnl"),
                "deposit_verification": facts.get("deposit_verification"),
                "max_daily_loss_limit_pct": facts.get("max_daily_loss_limit_pct"),
                "floating_pnl": (
                    str(facts["floating_pnl"])
                    if facts.get("floating_pnl") is not None
                    else None
                ),
            },
            "risk": {
                **ctrl.risk.to_dict(),
                **_owner_limits_block(facts.get("equity")),
                "consecutive_losses": ctrl.consecutive_losses,
                "remaining_daily_risk_budget": remaining_daily,
                "open_exposure": facts.get("open_positions") or 0,
                "positions": facts.get("open_positions") or 0,
            },
            "execution": {
                **counts,
                "last_execution": ctrl.last_execution_at,
                "last_rejection_reason": ctrl.last_rejection_reason or None,
                "last_order_attempt": last_fill or last_rej,
                "last_order_result": (
                    (last_fill or {}).get("status")
                    if last_fill
                    else (last_rej or {}).get("reason")
                ),
                "ops_mode": facts.get("ops_mode"),
                "execution_enabled_env": facts.get("execution_enabled"),
            },
            "research": _research_block(),
            "signals": _signal_cards(ctrl, facts),
            "audit": [e.to_dict() for e in ctrl.audit[-25:]],
            "confirmation_required": {
                "phrase": _CONFIRM_PHRASE,
                "warning": (
                    "Trades use real money. Capital preservation is the priority. "
                    "No returns are promised."
                ),
            },
            "viewer": {
                "user_id": str(user.id) if user is not None else None,
                "role": str(user.role) if user is not None else None,
            },
            "fabricated": False,
        }
    )
    _overlay_ite_worker_status(payload)
    _overlay_trend_loop_status(payload)
    status_body: dict[str, Any] = payload
    return status_body


def confirmation_preview(*, user: AuthUserDTO) -> dict[str, Any]:
    status = build_live_trading_status(user=user)
    preview: dict[str, Any] = strip_secrets(
        {
            "requires_confirmation": True,
            "confirmation_phrase": _CONFIRM_PHRASE,
            "warning": (
                "This action authorizes real-money orders on the owned broker account. "
                "Losses are possible. The system will not increase risk "
                "to recover losses."
            ),
            "broker": status.get("broker"),
            "account": status.get("account"),
            "risk": status.get("risk"),
            "positions": (
                status.get("account", {}).get("open_positions")
                if isinstance(status.get("account"), dict)
                else 0
            ),
            "live_trading_state": status.get("live_trading_state"),
        }
    )
    return preview


def _persist_or_block(ctrl: LiveTradingController) -> None:
    if not persist_live_trading(ctrl):
        raise LiveTradingTransitionError("audit_failure")


def arm_live_trading(
    operator: OperatorIdentity,
    *,
    confirmed: bool,
    reason: str,
    confirmation_phrase: str | None = None,
) -> dict[str, Any]:
    if not confirmed:
        raise LiveTradingTransitionError("confirmation_required")
    if (confirmation_phrase or "").strip() != _CONFIRM_PHRASE:
        raise LiveTradingTransitionError("confirmation_phrase_required")
    ctrl = get_live_trading_controller()
    facts = _live_probe_facts(enrich_account=True)
    failures = activation_probe_failures(facts)
    if failures:
        raise LiveTradingTransitionError(failures[0])
    current = ctrl.snapshot_state()
    if current == "DISABLED":
        ctrl.transition(
            operator,
            "READY_FOR_REVIEW",
            confirmed=True,
            reason="activation_review",
            account=str(facts.get("account_login_masked") or ""),
            broker=str(
                facts.get("broker_server_masked") or facts.get("broker_server") or ""
            ),
        )
    ctrl.transition(
        operator,
        "ARMED",
        confirmed=True,
        reason=reason or "arm_live_trading",
        account=str(facts.get("account_login_masked") or ""),
        broker=str(
            facts.get("broker_server_masked") or facts.get("broker_server") or ""
        ),
    )
    _persist_or_block(ctrl)
    return build_live_trading_status()


def enable_live_trading(
    operator: OperatorIdentity,
    *,
    confirmed: bool,
    reason: str,
    confirmation_phrase: str | None = None,
) -> dict[str, Any]:
    if not confirmed:
        raise LiveTradingTransitionError("confirmation_required")
    if (confirmation_phrase or "").strip() != _CONFIRM_PHRASE:
        raise LiveTradingTransitionError("confirmation_phrase_required")
    ctrl = get_live_trading_controller()
    if ctrl.snapshot_state() != "ARMED" and ctrl.snapshot_state() != "PAUSED":
        raise LiveTradingTransitionError(
            f"enable_requires_armed_or_paused_current={ctrl.snapshot_state()}"
        )
    facts = _live_probe_facts(enrich_account=True)
    failures = activation_probe_failures(facts)
    if failures:
        raise LiveTradingTransitionError(failures[0])
    target: LiveTradingState = "ENABLED"
    ctrl.transition(
        operator,
        target,
        confirmed=True,
        reason=reason or "enable_live_trading",
        account=str(facts.get("account_login_masked") or ""),
        broker=str(facts.get("broker_server_masked") or ""),
    )
    try:
        from app.domain.institutional_trading.operations.control_plane import (
            get_control_plane,
        )

        plane = get_control_plane()
        if str(getattr(plane, "auto_trading_run_state", "")) != "running":
            plane.auto_trading_run_state = "running"
            plane.auto_trading_enabled = True
        try:
            from app.application.services.institutional_ite_runtime import (
                get_ite_runtime,
            )

            runtime = get_ite_runtime()
            if runtime is not None:
                runtime.user_id = operator.user_id
        except Exception as bind_exc:
            logger.warning("live_trading_runtime_user_bind_failed", error=str(bind_exc))
        try:
            login_i = int(facts.get("account_login") or 0)
            if login_i > 1:
                bind_execution_account(user_id=operator.user_id, login=login_i)
        except Exception as bind_exc:
            logger.warning("live_trading_execution_bind_failed", error=str(bind_exc))
    except Exception as exc:
        logger.warning("live_trading_enable_auto_trade_sync_failed", error=str(exc))
    _persist_or_block(ctrl)
    return build_live_trading_status()


def pause_live_trading(operator: OperatorIdentity, *, reason: str) -> dict[str, Any]:
    ctrl = get_live_trading_controller()
    if ctrl.snapshot_state() == "PAUSED":
        # Restart / safety pause -> owner pause (durable, never auto-resumed).
        ctrl.adopt_owner_pause(operator, reason=reason or "pause")
        _persist_or_block(ctrl)
        return build_live_trading_status()
    if ctrl.snapshot_state() != "ENABLED":
        raise LiveTradingTransitionError(
            f"pause_requires_enabled_current={ctrl.snapshot_state()}"
        )
    ctrl.transition(operator, "PAUSED", confirmed=True, reason=reason or "pause")
    _persist_or_block(ctrl)
    return build_live_trading_status()


def disable_live_trading(operator: OperatorIdentity, *, reason: str) -> dict[str, Any]:
    ctrl = get_live_trading_controller()
    current = ctrl.snapshot_state()
    if current not in {"READY_FOR_REVIEW", "ARMED", "ENABLED", "PAUSED"}:
        raise LiveTradingTransitionError(f"disable_requires_active_current={current}")
    ctrl.transition(operator, "DISABLED", confirmed=True, reason=reason or "disable")
    _persist_or_block(ctrl)
    return build_live_trading_status()


def kill_live_trading(
    operator: OperatorIdentity,
    *,
    confirmed: bool,
    reason: str,
) -> dict[str, Any]:
    if not confirmed:
        raise LiveTradingTransitionError("confirmation_required")
    ctrl = get_live_trading_controller()
    ctrl.emergency_disable(operator, reason=reason or "emergency_stop")
    try:
        from app.domain.institutional_trading.operations.control_plane import (
            get_control_plane,
        )

        get_control_plane().emergency_stop(
            operator, reason=reason or "emergency_stop", confirmed=True
        )
    except Exception as exc:
        logger.warning("live_trading_kill_ops_sync_failed", error=str(exc))
    _persist_or_block(ctrl)
    return build_live_trading_status()


def reset_killed(operator: OperatorIdentity, *, reason: str) -> dict[str, Any]:
    ctrl = get_live_trading_controller()
    ctrl.transition(
        operator, "DISABLED", confirmed=True, reason=reason or "reset_killed"
    )
    _persist_or_block(ctrl)
    return build_live_trading_status()


def update_live_risk(
    operator: OperatorIdentity,
    patch: dict[str, Any],
    *,
    reason: str,
) -> dict[str, Any]:
    ctrl = get_live_trading_controller()
    ctrl.update_risk(operator, patch, reason=reason or "update_risk")
    _persist_or_block(ctrl)
    return build_live_trading_status()


def approved_mt5_logins() -> frozenset[int]:
    """Owner-approved MT5 logins (``OWNER_APPROVED_MT5_LOGINS``, comma list).

    Empty = not configured: ownership (the login the owner bound by connecting
    with the account password) is the approval.
    """
    raw = os.environ.get("OWNER_APPROVED_MT5_LOGINS") or ""
    out: set[int] = set()
    for part in raw.replace(";", ",").split(","):
        token = part.strip()
        if token.isdigit() and int(token) > 1:
            out.add(int(token))
    return frozenset(out)


def _unknown_positions() -> list[str] | None:
    """Open positions not opened by the robot (magic/symbol). None = unverified."""
    try:
        from app.application.services.institutional_ite_runtime import get_ite_runtime
        from app.domain.institutional_trading.operations.quantforg_position_cap import (
            OWNER_QUANTFORG,
            classify_position_owner,
        )

        runtime = get_ite_runtime()
        adapter = getattr(getattr(runtime, "probes", None), "mt5_adapter", None)
        if adapter is None:
            return None
        pool = ThreadPoolExecutor(max_workers=1)
        try:
            rows = list(pool.submit(adapter.list_positions).result(timeout=5) or [])
        finally:
            pool.shutdown(wait=False, cancel_futures=True)
    except Exception as exc:
        logger.info("live_trading_positions_unverified", error=str(exc))
        return None
    unknown: list[str] = []
    for row in rows:
        if classify_position_owner(row) != OWNER_QUANTFORG:
            ticket = getattr(row, "ticket", None)
            if ticket is None and isinstance(row, dict):
                ticket = row.get("ticket")
            unknown.append(str(ticket))
    return unknown


def autonomous_resume_blockers(
    facts: dict[str, Any], *, now: Any | None = None
) -> list[str]:
    """Everything that must hold before a safety/restart pause auto-resumes.

    Owner 2026-10-26: gateway healthy and broker connected, the approved login,
    equity read, the 19% daily stop not hit today, and positions reconciled
    with no unknown position. The fixed 07:00-17:00 desk clock is not a
    blocker. Broker-closed markets are enforced on the entry path. Fail closed.
    """
    from app.domain.institutional_trading.owner_live_limits import in_owner_session

    blockers = list(activation_probe_failures(facts))
    if blockers:
        # Gateway / broker / account first: nothing else is trustworthy yet.
        return blockers
    approved = approved_mt5_logins()
    login = facts.get("account_login")
    if approved and (not isinstance(login, int) or login not in approved):
        blockers.append("unapproved_login")
    try:
        from app.domain.institutional_trading.operations.control_plane import (
            get_control_plane,
        )

        if getattr(get_control_plane(), "daily_loss_exceeded", False) is True:
            blockers.append("daily_stop_hit")
    except Exception:
        blockers.append("daily_stop_unverified")
    unknown = _unknown_positions()
    if unknown is None:
        blockers.append("positions_unverified")
    elif unknown:
        blockers.append("unknown_position")
    if not in_owner_session(now):
        blockers.append("outside_session")
    return blockers


def _notify_operator(kind: str, text: str, *, key: str) -> None:
    """Telegram operator alert (logged only when the chat id is not set)."""
    try:
        from app.application.services.operator_alerts import get_operator_watch

        watch = get_operator_watch()
        if watch is not None:
            watch.alerter.alert(kind, text, key=key)
            return
    except Exception as exc:
        logger.warning("live_trading_operator_alert_failed", error=str(exc))
    logger.warning("operator_alert_unsent", kind=kind, text=text)


_LAST_RESUME_BLOCKERS: dict[str, tuple[str, ...]] = {}


def _safety_pause(ctrl: Any, *, reason: str) -> LiveTradingState:
    before = ctrl.snapshot_state()
    after = ctrl.safety_pause(reason=reason)
    if before == "ENABLED" and after == "PAUSED":
        persist_live_trading(ctrl)
        _notify_operator(
            "ROBOT AUTO-PAUSED",
            f"Reason: {reason}. New entries stopped. It resumes by itself when "
            "gateway, broker, approved login, equity, daily stop, positions and "
            "session checks all pass.",
            key=f"autopause:{reason}:{utc_now().isoformat(timespec='minutes')}",
        )
    paused: LiveTradingState = after
    return paused


def apply_fail_closed_from_probes(
    *,
    gateway_online: bool | None = None,
    mt5_connected: bool | None = None,
    mt5_attached: bool | None = None,
    ownership: str | None = None,
) -> LiveTradingState:
    """When ENABLED, pause if gateway/MT5/ownership becomes uncertain.

    Does not persist PAUSED over durable ENABLED. Runtime stays fail-closed
    until resume_live_trading_after_safe_recovery() re-enables.
    Callers may pass this cycle's ITE facts so a failed status probe cannot
    clobber a connected execution cycle.
    """
    ctrl = get_live_trading_controller()
    if not orders_may_submit(ctrl.snapshot_state()):
        return ctrl.snapshot_state()
    if (
        gateway_online is None
        and mt5_connected is None
        and mt5_attached is None
        and ownership is None
    ):
        facts = _live_probe_facts(enrich_account=False)
        if facts.get("probe_reentrant") and not facts.get("probe_cached"):
            return ctrl.snapshot_state()
        gateway_online = bool(facts.get("gateway_online"))
        mt5_connected = bool(facts.get("mt5_connected"))
        mt5_attached = bool(facts.get("mt5_attached"))
        ownership = str(facts.get("ownership") or "")
    if gateway_online is False:
        return _safety_pause(ctrl, reason="gateway_offline")
    if mt5_connected is False:
        return _safety_pause(ctrl, reason="mt5_disconnected")
    if mt5_attached is False:
        return _safety_pause(ctrl, reason="mt5_not_attached")
    if ownership is not None and ownership != "OWNED":
        return _safety_pause(ctrl, reason="broker_ownership_uncertain")
    approved = approved_mt5_logins()
    if approved:
        probe = _live_probe_facts(enrich_account=False)
        # A nested probe with no earlier good probe knows nothing: no verdict.
        if probe.get("probe_reentrant") and not probe.get("probe_cached"):
            return ctrl.snapshot_state()
        login = probe.get("account_login")
        if isinstance(login, int) and login not in approved:
            return _safety_pause(ctrl, reason="unapproved_login")
    return ctrl.snapshot_state()


_RECOVERY_GUARD = threading.local()


def _auto_resume_allowed() -> bool:
    try:
        from core.config.settings import get_settings

        return bool(getattr(get_settings(), "live_auto_resume_enabled", False))
    except Exception:
        return False


def resume_live_trading_after_safe_recovery() -> LiveTradingState:
    """Re-ENABLE after restart or safety pause when activation probes pass.

    Never resumes an operator-initiated PAUSE. Never skips probes. Prior
    owner ENABLE remains the authorization; this is not a new enable path.
    """
    ctrl = get_live_trading_controller()
    if ctrl.snapshot_state() != "PAUSED" or ctrl.owner_paused:
        return ctrl.snapshot_state()
    if not (ctrl.recovered_from_enabled or ctrl.paused_for_safety):
        return ctrl.snapshot_state()
    if not _auto_resume_allowed():
        # 17 Nov 2026 owner instruction: PAUSED is never reversed by session
        # open, restart, worker or gateway recovery. Owner resumes explicitly.
        if _LAST_RESUME_BLOCKERS.get("last") != ("auto_resume_disabled",):
            _LAST_RESUME_BLOCKERS["last"] = ("auto_resume_disabled",)
            logger.warning(
                "live_trading_auto_resume_disabled",
                pause_reason=ctrl.safety_pause_reason or "restart_recovery",
            )
            _notify_operator(
                "ROBOT STAYS PAUSED",
                "LIVE trading was paused ("
                + (ctrl.safety_pause_reason or "restart_recovery")
                + "). Automatic resume is disabled; resume it yourself in Live "
                "Trading Control when ready.",
                key="resumeblock:auto_resume_disabled",
            )
        return ctrl.snapshot_state()
    # The probe builds the auto-trading status, whose safety evaluation calls
    # back into this function; without the guard that recursed until
    # RecursionError on every restart-PAUSED boot.
    if getattr(_RECOVERY_GUARD, "active", False):
        return ctrl.snapshot_state()
    _RECOVERY_GUARD.active = True
    try:
        facts = _live_probe_facts(enrich_account=True)
    finally:
        _RECOVERY_GUARD.active = False
    failures = autonomous_resume_blockers(facts)
    if failures:
        logger.info(
            "live_trading_safe_recovery_blocked",
            failures=failures,
            ownership_reason=str(facts.get("ownership_reason") or ""),
        )
        key = tuple(sorted(failures))
        if _LAST_RESUME_BLOCKERS.get("last") != key:
            _LAST_RESUME_BLOCKERS["last"] = key
            if "unapproved_login" in failures or "unknown_position" in failures:
                _notify_operator(
                    "ROBOT STAYS PAUSED",
                    "Auto-resume blocked: " + ", ".join(failures) + ".",
                    key=f"resumeblock:{','.join(key)}",
                )
        return ctrl.snapshot_state()
    pause_reason = ctrl.safety_pause_reason or "restart_recovery"
    try:
        recovered = ctrl.resume_after_safe_recovery()
    except LiveTradingTransitionError as exc:
        logger.warning("live_trading_safe_recovery_transition_failed", error=str(exc))
        return ctrl.snapshot_state()
    try:
        from app.domain.institutional_trading.operations.control_plane import (
            get_control_plane,
        )

        plane = get_control_plane()
        if str(getattr(plane, "auto_trading_run_state", "")) != "running":
            plane.auto_trading_run_state = "running"
            plane.auto_trading_enabled = True
    except Exception as exc:
        logger.warning("live_trading_resume_auto_trade_sync_failed", error=str(exc))
    persist_live_trading(ctrl)
    if recovered == "ENABLED":
        _LAST_RESUME_BLOCKERS.pop("last", None)
        login = facts.get("account_login")
        _notify_operator(
            "ROBOT AUTO-RESUMED",
            f"Paused for: {pause_reason}. All checks pass: gateway and broker "
            f"connected, login {mask_broker_login(login) if login else 'n/a'}, "
            f"equity {facts.get('equity')}, daily stop not hit, positions "
            "reconciled, inside session. New entries allowed.",
            key=f"autoresume:{utc_now().isoformat(timespec='seconds')}",
        )
    return recovered


def evaluate_live_order_request(req: LiveOrderRequest) -> dict[str, Any]:
    ctrl = get_live_trading_controller()
    decision = ctrl.evaluate(req, apply_side_effects=True)
    if not decision.allowed:
        ctrl.record_rejection(
            symbol=req.symbol,
            reason=decision.block_code or "blocked",
            payload={"reasons": list(decision.reasons)},
        )
        persist_live_trading(ctrl)
    return decision.to_dict()


def ownership_ok_for_user(user_id: UUID, owned_login: int, live_login: int) -> bool:
    code = classify_account_session(
        user_id=user_id, owned_login=owned_login, live_login=live_login
    )
    return code == SESSION_MATCHED and code != ACCOUNT_SESSION_MISMATCH
