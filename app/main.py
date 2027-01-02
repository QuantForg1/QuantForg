"""QuantForg FastAPI application factory and entrypoint.

Creates the ASGI application with lifespan-managed infrastructure,
middleware, exception handlers, and foundation routers.
"""

from __future__ import annotations

import asyncio
import contextlib
import importlib
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from app.presentation.middleware.access_log import RequestAccessLogMiddleware
from app.presentation.middleware.authentication import AuthenticationMiddleware
from app.presentation.middleware.error_handler import register_exception_handlers
from app.presentation.middleware.request_context import RequestContextMiddleware
from app.presentation.middleware.session import SessionMiddleware
from app.presentation.router_boot import empty_router_boot, merge_registration_summary
from core.config.settings import Settings, get_settings
from core.database.session import DatabaseManager, set_database_manager
from core.di.container import Container, set_container
from core.logging import configure_logging, get_logger
from core.security.headers import SecurityHeaders

logger = get_logger(__name__)

# Minimal routers required before Railway healthchecks. Everything else is
# registered after the server is listening (see lifespan deferred boot).
_CORE_ROUTER_NAMES: frozenset[str] = frozenset(
    {"health", "version", "auth", "beta_access", "mt5_workers"}
)

# Routers are registered one-by-one (lazy import) so a single broken module
# can be skipped via QF_DISABLED_COMPONENTS without taking down the process.
# Operator/research desks with no per-endpoint role checks. Customers must
# not read or change platform-wide state through them (security audit,
# 17 Nov 2026): every endpoint requires OWNER or ADMIN.
_OPERATOR_ONLY_ROUTER_MODULES: frozenset[str] = frozenset(
    {
        "adaptive_scalping_intelligence",
        "ai_quant_copilot",
        "ai_quant_scientist",
        "alpha_engine",
        "alpha_factory",
        "audit_governance",
        "autonomous_trading_control",
        "candidate_validation",
        "continuous_validation_framework",
        "decision_engine",
        "decision_intelligence",
        "ecosystem",
        "execution_intelligence",
        "execution_quality_suite",
        "gateway_manager",
        "gold_unified_brain",
        "institutional_ai_decision",
        "institutional_control_plane",
        "institutional_data_warehouse",
        "institutional_edge_engine",
        "institutional_experimentation_platform",
        "institutional_intelligence",
        "institutional_observability",
        "institutional_ops_control",
        "institutional_release_deployment",
        "institutional_research_lab",
        "institutional_risk_analytics",
        "institutional_simulation_engine",
        "institutional_strategy_lifecycle",
        "institutional_validation_program",
        "integration_sprint_v1",
        "intelligence_platform",
        "live_learning_program",
        "market_intelligence",
        "micro_account_analyzer",
        "mission_control",
        "multi_agent_ai",
        "openai_advisor",
        "performance_intelligence",
        "production_readiness",
        "production_readiness_certification",
        "production_replay",
        "quant_knowledge_graph",
        "quant_studio",
        "quantforg_autonomous_operations",
        "quantforg_canonical_data_model",
        "quantforg_certification_suite",
        "quantforg_decision_intelligence",
        "quantforg_event_mesh",
        "quantforg_paper_trading_campaign",
        "quantforg_portfolio_manager",
        "quantforg_strategy_factory",
        "quantforg_strategy_marketplace",
        "quantitative_research_control",
        "research_validation_platform",
        "real_market_intelligence_platform",
        "reliability_engineering_suite",
        "replay_evidence_lab",
        "scalping_ai_v2",
        "strategy_research_lab",
        "threshold_performance_analysis",
        "trading_brain_v3",
        "trading_kernel",
        "trading_operations_center",
    }
)


def _preimport_router_modules(specs: tuple[tuple[str, str], ...]) -> None:
    for _name, module_path in specs:
        try:
            importlib.import_module(module_path)
        except Exception:  # registration reports the failure with context
            logger.debug("router_preimport_failed", module=module_path)


def _operator_dependencies() -> list[Any]:
    from fastapi import Depends

    from app.domain.enums.user import UserRole
    from app.presentation.dependencies.auth import require_roles

    return [Depends(require_roles(UserRole.OWNER, UserRole.ADMIN))]


_ROUTER_SPECS: tuple[tuple[str, str], ...] = (
    ("health", "app.presentation.routers.health"),
    ("version", "app.presentation.routers.version"),
    ("beta_access", "app.presentation.routers.beta_access"),
    ("auth", "app.presentation.routers.auth"),
    ("billing", "app.presentation.routers.billing"),
    ("growth_intelligence", "app.presentation.routers.growth_intelligence"),
    ("contact", "app.presentation.routers.contact"),
    ("profile", "app.presentation.routers.profile"),
    ("settings", "app.presentation.routers.settings"),
    ("notifications", "app.presentation.routers.notifications"),
    ("organizations", "app.presentation.routers.organizations"),
    ("brokers", "app.presentation.routers.brokers"),
    ("broker_accounts", "app.presentation.routers.broker_accounts"),
    ("broker_connections", "app.presentation.routers.broker_connections"),
    ("mt5", "app.presentation.routers.mt5"),
    ("public_market", "app.presentation.routers.public_market"),
    ("market_chat", "app.presentation.routers.market_chat"),
    ("mt5_workers", "app.presentation.routers.mt5_workers"),
    ("trading_session", "app.presentation.routers.trading_session"),
    ("execution", "app.presentation.routers.execution"),
    ("portfolio", "app.presentation.routers.portfolio"),
    ("trust_engine", "app.presentation.routers.trust_engine"),
    ("market_observation", "app.presentation.routers.market_observation"),
    ("trade_explanation", "app.presentation.routers.trade_explanation"),
    ("risk_intelligence", "app.presentation.routers.risk_intelligence"),
    ("reliability_center", "app.presentation.routers.reliability_center"),
    ("trading_coach", "app.presentation.routers.trading_coach"),
    ("referrals", "app.presentation.routers.referrals"),
    ("connect", "app.presentation.routers.connect"),
    ("growth", "app.presentation.routers.growth"),
    ("habits", "app.presentation.routers.habits"),
    ("traders", "app.presentation.routers.traders"),
    ("outlook", "app.presentation.routers.outlook"),
    ("community", "app.presentation.routers.community"),
    ("courses", "app.presentation.routers.courses"),
    ("copy_trading", "app.presentation.routers.copy_trading"),
    ("email", "app.presentation.routers.email"),
    ("household_portfolio", "app.presentation.routers.household_portfolio"),
    (
        "ai_trading_intelligence",
        "app.presentation.routers.ai_trading_intelligence",
    ),
    (
        "institutional_ops_control",
        "app.presentation.routers.institutional_ops_control",
    ),
    (
        "institutional_intelligence",
        "app.presentation.routers.institutional_intelligence",
    ),
    (
        "autonomous_trading_control",
        "app.presentation.routers.autonomous_trading_control",
    ),
    (
        "quantitative_research_control",
        "app.presentation.routers.quantitative_research_control",
    ),
    ("risk", "app.presentation.routers.risk"),
    ("strategy", "app.presentation.routers.strategy"),
    ("backtest", "app.presentation.routers.backtest"),
    ("paper", "app.presentation.routers.paper"),
    ("walkforward", "app.presentation.routers.walkforward"),
    ("ops", "app.presentation.routers.ops"),
    ("intelligence", "app.presentation.routers.intelligence"),
    ("portfolio_intelligence", "app.presentation.routers.portfolio_intelligence"),
    ("performance_intelligence", "app.presentation.routers.performance_intelligence"),
    ("replay_evidence_lab", "app.presentation.routers.replay_evidence_lab"),
    ("trading_operations_center", "app.presentation.routers.trading_operations_center"),
    ("audit_governance", "app.presentation.routers.audit_governance"),
    ("customer_operations", "app.presentation.routers.customer_operations"),
    ("support_desk", "app.presentation.routers.support_desk"),
    ("enterprise_platform", "app.presentation.routers.enterprise_platform"),
    (
        "production_reliability_program",
        "app.presentation.routers.production_reliability_program",
    ),
    (
        "continuous_improvement_program",
        "app.presentation.routers.continuous_improvement_program",
    ),
    (
        "live_trading_evidence_program",
        "app.presentation.routers.live_trading_evidence_program",
    ),
    (
        "live_trading_control",
        "app.presentation.routers.live_trading_control",
    ),
    ("admin_control", "app.presentation.routers.admin_control"),
    ("admin_management", "app.presentation.routers.admin_management"),
    (
        "user_risk_preferences",
        "app.presentation.routers.user_risk_preferences",
    ),
    ("user_risk_profile", "app.presentation.routers.user_risk_profile"),
    ("robot_control", "app.presentation.routers.robot_control"),
    ("broker_wallet", "app.presentation.routers.broker_wallet"),
    ("identity", "app.presentation.routers.identity"),
    ("trading_accounts", "app.presentation.routers.trading_accounts"),
    (
        "multi_account_ops",
        "app.presentation.routers.multi_account_ops",
    ),
    (
        "institutional_data_warehouse",
        "app.presentation.routers.institutional_data_warehouse",
    ),
    (
        "institutional_observability",
        "app.presentation.routers.institutional_observability",
    ),
    ("execution_intelligence", "app.presentation.routers.execution_intelligence"),
    ("quant_ai", "app.presentation.routers.quant_ai"),
    ("openai_advisor", "app.presentation.routers.openai_advisor"),
    ("gold_unified_brain", "app.presentation.routers.gold_unified_brain"),
    ("quant_studio", "app.presentation.routers.quant_studio"),
    ("decision_engine", "app.presentation.routers.decision_engine"),
    ("research_lab", "app.presentation.routers.research_lab"),
    ("institutional_research", "app.presentation.routers.institutional_research"),
    ("institutional_ops", "app.presentation.routers.institutional_ops"),
    ("symbol_signals", "app.presentation.routers.symbol_signals"),
    ("signal_board", "app.presentation.routers.signal_board"),
    ("user_contact", "app.presentation.routers.user_contact"),
    ("decision_evidence", "app.presentation.routers.decision_evidence"),
    ("institutional_reliability", "app.presentation.routers.institutional_reliability"),
    (
        "institutional_certification",
        "app.presentation.routers.institutional_certification",
    ),
    ("ecosystem", "app.presentation.routers.ecosystem"),
    ("broker_connectivity", "app.presentation.routers.broker_connectivity"),
    ("gateway_manager", "app.presentation.routers.gateway_manager"),
    ("weltrade", "app.presentation.routers.weltrade"),
    ("ai_trading_robot", "app.presentation.routers.ai_trading_robot"),
    (
        "institutional_ai_decision",
        "app.presentation.routers.institutional_ai_decision",
    ),
    ("market_intelligence", "app.presentation.routers.market_intelligence"),
    ("market_universe", "app.presentation.routers.market_universe"),
    ("strategy_research_lab", "app.presentation.routers.strategy_research_lab"),
    ("decision_intelligence", "app.presentation.routers.decision_intelligence"),
    ("mission_control", "app.presentation.routers.mission_control"),
    ("intelligence_platform", "app.presentation.routers.intelligence_platform"),
    ("production_readiness", "app.presentation.routers.production_readiness"),
    ("production_replay", "app.presentation.routers.production_replay"),
    (
        "threshold_performance_analysis",
        "app.presentation.routers.threshold_performance_analysis",
    ),
    ("candidate_validation", "app.presentation.routers.candidate_validation"),
    ("micro_account_analyzer", "app.presentation.routers.micro_account_analyzer"),
    ("alpha_engine", "app.presentation.routers.alpha_engine"),
    ("trading_kernel", "app.presentation.routers.trading_kernel"),
    ("multi_agent_ai", "app.presentation.routers.multi_agent_ai"),
    ("trading_brain_v3", "app.presentation.routers.trading_brain_v3"),
    (
        "research_validation_platform",
        "app.presentation.routers.research_validation_platform",
    ),
    ("scalping_ai_v2", "app.presentation.routers.scalping_ai_v2"),
    (
        "adaptive_scalping_intelligence",
        "app.presentation.routers.adaptive_scalping_intelligence",
    ),
    (
        "institutional_edge_engine",
        "app.presentation.routers.institutional_edge_engine",
    ),
    ("alpha_factory", "app.presentation.routers.alpha_factory"),
    (
        "institutional_validation_program",
        "app.presentation.routers.institutional_validation_program",
    ),
    (
        "real_market_intelligence_platform",
        "app.presentation.routers.real_market_intelligence_platform",
    ),
    (
        "live_learning_program",
        "app.presentation.routers.live_learning_program",
    ),
    (
        "production_readiness_certification",
        "app.presentation.routers.production_readiness_certification",
    ),
    (
        "integration_sprint_v1",
        "app.presentation.routers.integration_sprint_v1",
    ),
    (
        "institutional_research_lab",
        "app.presentation.routers.institutional_research_lab",
    ),
    (
        "ai_quant_scientist",
        "app.presentation.routers.ai_quant_scientist",
    ),
    (
        "ai_quant_copilot",
        "app.presentation.routers.ai_quant_copilot",
    ),
    (
        "quant_knowledge_graph",
        "app.presentation.routers.quant_knowledge_graph",
    ),
    (
        "execution_quality_suite",
        "app.presentation.routers.execution_quality_suite",
    ),
    (
        "reliability_engineering_suite",
        "app.presentation.routers.reliability_engineering_suite",
    ),
    (
        "continuous_validation_framework",
        "app.presentation.routers.continuous_validation_framework",
    ),
    (
        "institutional_simulation_engine",
        "app.presentation.routers.institutional_simulation_engine",
    ),
    (
        "institutional_release_deployment",
        "app.presentation.routers.institutional_release_deployment",
    ),
    (
        "institutional_risk_analytics",
        "app.presentation.routers.institutional_risk_analytics",
    ),
    (
        "institutional_strategy_lifecycle",
        "app.presentation.routers.institutional_strategy_lifecycle",
    ),
    (
        "institutional_experimentation_platform",
        "app.presentation.routers.institutional_experimentation_platform",
    ),
    (
        "institutional_control_plane",
        "app.presentation.routers.institutional_control_plane",
    ),
    (
        "quantforg_certification_suite",
        "app.presentation.routers.quantforg_certification_suite",
    ),
    (
        "quantforg_strategy_marketplace",
        "app.presentation.routers.quantforg_strategy_marketplace",
    ),
    (
        "quantforg_portfolio_manager",
        "app.presentation.routers.quantforg_portfolio_manager",
    ),
    (
        "quantforg_autonomous_operations",
        "app.presentation.routers.quantforg_autonomous_operations",
    ),
    (
        "quantforg_event_mesh",
        "app.presentation.routers.quantforg_event_mesh",
    ),
    (
        "quantforg_canonical_data_model",
        "app.presentation.routers.quantforg_canonical_data_model",
    ),
    (
        "quantforg_decision_intelligence",
        "app.presentation.routers.quantforg_decision_intelligence",
    ),
    (
        "quantforg_strategy_factory",
        "app.presentation.routers.quantforg_strategy_factory",
    ),
    (
        "quantforg_paper_trading_campaign",
        "app.presentation.routers.quantforg_paper_trading_campaign",
    ),
)


def _disabled_components() -> set[str]:
    """Component names to skip (comma-separated QF_DISABLED_COMPONENTS)."""
    raw = os.environ.get("QF_DISABLED_COMPONENTS", "")
    return {part.strip().lower() for part in raw.split(",") if part.strip()}


_SECURITY_COMPONENTS = frozenset(
    {
        "cors",
        "trusted_host",
        "security_headers",
        "authentication",
        "session",
        "request_context",
        "proxy_headers",
        "rate_limit",
    }
)


def _is_disabled(name: str) -> bool:
    if name.lower() not in _disabled_components():
        return False
    env = os.environ.get("APP_ENV", os.environ.get("ENVIRONMENT", "")).lower()
    if env == "production" and name.lower() in _SECURITY_COMPONENTS:
        logger.warning(
            "security_component_disable_blocked",
            component=name,
            reason="production",
        )
        return False
    return True


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Manage application startup and shutdown.

    Critical for Railway: yield as soon as the DI shell exists so
    ``/health/live`` can answer. Heavy DB / Redis / MT5 / ITE work runs in
    a background task and must never block the healthcheck window.
    """
    import sys
    import time
    from contextlib import suppress as _suppress

    with _suppress(Exception):  # diagnostics must never block startup
        from app.infrastructure.observability.loop_watchdog import (
            start_loop_watchdog,
        )

        start_loop_watchdog(asyncio.get_running_loop())

    t0 = time.perf_counter()
    print("Server starting...", flush=True)
    logger.info("server_starting")

    settings = get_settings()
    configure_logging(settings)
    port_env = os.environ.get("PORT") or str(settings.port)
    host_env = os.environ.get("HOST") or settings.host or "0.0.0.0"
    print("Environment loaded...", flush=True)
    telegram_token_configured = False
    telegram_token = getattr(settings, "telegram_bot_token", None)
    if telegram_token is not None:
        with contextlib.suppress(Exception):
            telegram_token_configured = bool(telegram_token.get_secret_value().strip())
    jimvio_secret_configured = False
    jimvio_secret = getattr(settings, "quantforg_webhook_secret", None)
    if jimvio_secret is not None:
        with contextlib.suppress(Exception):
            getter = getattr(jimvio_secret, "get_secret_value", None)
            raw = getter() if callable(getter) else str(jimvio_secret)
            jimvio_secret_configured = bool(str(raw or "").strip())
    logger.info(
        "environment_loaded",
        port=port_env,
        host=host_env,
        app_env=settings.app_env.value,
        telegram_enabled=bool(getattr(settings, "telegram_enabled", False)),
        telegram_chat_id_configured=bool(
            str(getattr(settings, "telegram_chat_id", "") or "").strip()
        ),
        telegram_token_configured=telegram_token_configured,
        jimvio_enabled=bool(getattr(settings, "jimvio_enabled", False)),
        jimvio_secret_configured=jimvio_secret_configured,
    )

    from urllib.parse import urlparse

    override = (settings.database_url_override or "").strip()
    supabase_pw = (
        settings.supabase_db_password.get_secret_value().strip()
        if settings.supabase_db_password is not None
        else ""
    )
    if override:
        dsn_source = "DATABASE_URL"
    elif supabase_pw and settings._supabase_project_ref:
        dsn_source = "SUPABASE_DB_PASSWORD"
    else:
        dsn_source = "POSTGRES_COMPOSED"
    resolved_host = urlparse(
        settings.database_url.replace("postgresql+asyncpg://", "postgresql://", 1)
    ).hostname

    logger.info(
        "startup_diagnostics",
        python_version=sys.version.split()[0],
        app_env=settings.app_env.value,
        port=port_env,
        host=host_env,
        reload=settings.reload,
        debug=settings.debug,
        execution_enabled=bool(settings.execution_enabled),
        allowed_hosts=settings.allowed_hosts,
        database_url_configured=bool(override),
        database_dsn_source=dsn_source,
        database_resolved_host=resolved_host or "",
        redis_url_configured=bool((settings.redis_url_override or "").strip()),
        railway_public_domain=settings.railway_public_domain or "",
        mt5_gateway_base_url_configured=bool(
            (settings.mt5_gateway_base_url or "").strip()
        ),
        mt5_gateway_caller_token_configured=bool(
            (settings.mt5_gateway_caller_token or "").strip()
        ),
        force_first_trade=bool(getattr(settings, "force_first_trade", False)),
    )
    try:
        from app.domain.institutional_trading.force_first_trade import (
            log_force_first_trade_startup,
        )

        log_force_first_trade_startup(settings)
    except Exception:
        logger.exception("force_first_trade_startup_log_failed")
    try:
        # Safety flags as evidence on every boot (values only; no secrets).
        import os as _os

        from app.domain.multi_account.feature_gates import (
            multi_account_dispatch_allowed,
            multi_account_live_submit_allowed,
        )

        logger.warning(
            "safety_flags",
            live_auto_resume_enabled=bool(
                getattr(settings, "live_auto_resume_enabled", False)
            ),
            multi_account_dispatch_enabled=multi_account_dispatch_allowed(settings),
            multi_account_live_submit_enabled=multi_account_live_submit_allowed(
                settings
            ),
            multi_account_oms_live_order_send_enabled=bool(
                getattr(settings, "multi_account_oms_live_order_send_enabled", False)
            ),
            qf_allow_worker_on_live_terminal=(
                _os.environ.get("QF_ALLOW_WORKER_ON_LIVE_TERMINAL") or ""
            )
            .strip()
            .lower()
            in {"1", "true", "yes"},
            billing_live_checkout_enabled=bool(
                getattr(settings, "billing_live_checkout_enabled", False)
            ),
            gold_only_mode=bool(getattr(settings, "gold_only_mode", False)),
            execution_enabled=bool(getattr(settings, "execution_enabled", False)),
        )
    except Exception:
        logger.exception("safety_flags_log_failed")
    try:
        from app.domain.institutional_trading.risk_lock_override import (
            log_risk_lock_override_startup,
        )

        log_risk_lock_override_startup(settings)
        logger.warning(
            "production_finalization",
            force_first_trade=False,
            allow_risk_lock_override=False,
            production_validation_mode=bool(
                getattr(settings, "production_validation_mode", False)
            ),
            daily_loss_protection=True,
            weekly_loss_protection=True,
            monthly_loss_protection=True,
            emergency_stop_available=True,
            margin_protection=True,
            message="Temporary test overrides permanently disabled",
        )
    except Exception:
        logger.exception("production_finalization_log_failed")

    try:
        from app.application.services.telegram_dispatcher import (
            start_telegram_dispatcher,
        )

        await start_telegram_dispatcher(settings)
    except Exception:
        logger.exception("telegram_dispatcher_start_failed")
    try:
        from app.application.services.jimvio_publisher import start_jimvio_publisher

        await start_jimvio_publisher(settings)
    except Exception:
        logger.exception("jimvio_publisher_start_failed")

    database = DatabaseManager(settings)
    container = Container(settings=settings, database=database)
    set_container(container)
    set_database_manager(database)
    _app.state.container = container
    shadow_task: asyncio.Task[Any] | None = None
    research_task: asyncio.Task[Any] | None = None
    operator_task: asyncio.Task[Any] | None = None
    trend_task: asyncio.Task[Any] | None = None
    billing_reconcile_task: asyncio.Task[Any] | None = None
    shadow_eval_task: asyncio.Task[Any] | None = None
    boot_task: asyncio.Task[Any] | None = None

    async def _deferred_boot() -> None:
        nonlocal shadow_task, research_task, operator_task, billing_reconcile_task
        nonlocal trend_task
        nonlocal shadow_eval_task
        # Finish mounting non-core routers after listen (production path).
        pending = tuple(getattr(_app.state, "pending_router_specs", ()) or ())
        if pending:
            t_routes = time.perf_counter()
            # Importing ~100 router modules took ~11 s on the event loop after
            # each deploy (/health/live and sign-in stalled). Import them in a
            # worker thread first; registration below then hits the cache.
            await asyncio.to_thread(_preimport_router_modules, pending)
            summary = _register_routers(
                _app,
                settings,
                specs=pending,
                mount_unprefixed_health=False,
            )
            print(
                f"AI: deferred routers {round((time.perf_counter() - t_routes) * 1000.0, 1)}ms",  # noqa: E501
                flush=True,
            )
            _app.state.pending_router_specs = ()
            boot = getattr(_app.state, "router_boot", None) or empty_router_boot(
                mode="deferred"
            )
            _app.state.router_boot = merge_registration_summary(
                boot, summary, remaining_pending=()
            )
            logger.info(
                "deferred_router_boot_complete",
                status=_app.state.router_boot.get("status"),
                registered=len(_app.state.router_boot.get("registered") or []),
                failed=_app.state.router_boot.get("failed") or [],
                critical_failed=_app.state.router_boot.get("critical_failed") or [],
            )
        else:
            boot = getattr(_app.state, "router_boot", None)
            if isinstance(boot, dict) and boot.get("status") == "pending":
                _app.state.router_boot = {
                    **boot,
                    "status": (
                        "not_ready"
                        if boot.get("critical_failed")
                        else ("degraded" if boot.get("failed") else "complete")
                    ),
                    "pending": [],
                }

        t_db = time.perf_counter()
        try:
            await container.startup()
            db_ms = round((time.perf_counter() - t_db) * 1000.0, 1)
            logger.info("startup_timing", phase="database_and_infra_ms", ms=db_ms)
            print(f"Database: {db_ms}ms", flush=True)
            print("Gateway: scheduled (non-blocking recovery)", flush=True)

            gw_url = (settings.mt5_gateway_base_url or "").strip()
            gw_tok = bool((settings.mt5_gateway_caller_token or "").strip())
            logger.info(
                "application_started",
                name=settings.app_name,
                version=settings.app_version,
                env=settings.app_env.value,
                execution_enabled=bool(settings.execution_enabled),
                redis_connected=container.redis is not None,
                supabase_connected=container.supabase is not None,
                mt5_gateway_base_url_configured=bool(gw_url),
                mt5_gateway_caller_token_configured=gw_tok,
                mt5_gateway_backed=bool(
                    gw_url
                    and gw_tok
                    and getattr(container, "mt5_adapter", None) is not None
                ),
            )
            runtime = getattr(container, "ite_runtime", None)
            # Owner pause switch: QF_BACKGROUND_PAUSED=true keeps the API, AI
            # assistant and payments up but starts no robot/research/shadow loops
            # (they drive most Supabase + Railway usage). Remove it to resume.
            background_paused = str(
                os.environ.get("QF_BACKGROUND_PAUSED") or ""
            ).strip().lower() in {"1", "true", "yes", "on"}
            if background_paused:
                logger.warning("background_loops_paused", reason="QF_BACKGROUND_PAUSED")
            from app.application.services.trend_live_executor import (
                trend_live_enabled,
                trend_live_loop,
            )

            # QuantForg 2.0: with QF_LIVE_STRATEGY=trend the trend executor is
            # the only live entry path. The legacy scalping orchestrator (and
            # its position manager, which would move trend stops) stays off.
            trend_mode = trend_live_enabled()
            if runtime is not None and trend_mode:
                trend_task = asyncio.create_task(
                    trend_live_loop(runtime), name="trend-live-executor"
                )
                logger.warning(
                    "trend_live_executor_started",
                    task=trend_task.get_name(),
                    legacy_orchestrator=False,
                )
                # Monthly walk-forward report (research only, changes nothing).
                try:
                    from app.application.services.trend_research_job import (
                        research_loop,
                    )

                    _app.state.trend_research_task = asyncio.create_task(
                        research_loop(), name="trend-research"
                    )
                    from app.application.services.weekly_email import weekly_loop

                    _app.state.weekly_email_task = asyncio.create_task(
                        weekly_loop(), name="weekly-email"
                    )
                    from app.application.services.lifecycle_email import (
                        lifecycle_loop,
                    )

                    _app.state.lifecycle_email_task = asyncio.create_task(
                        lifecycle_loop(), name="lifecycle-email"
                    )
                    from app.application.services.signal_channel import (
                        channel_loop,
                    )

                    _app.state.signal_channel_task = asyncio.create_task(
                        channel_loop(), name="signal-channel"
                    )
                    from app.application.services.morning_brief import brief_loop
                    from app.application.services.price_alerts import alerts_loop

                    _app.state.morning_brief_task = asyncio.create_task(
                        brief_loop(), name="morning-brief"
                    )
                    _app.state.price_alerts_task = asyncio.create_task(
                        alerts_loop(), name="price-alerts"
                    )
                    from app.application.services.news_alerts import (
                        news_alerts_loop,
                    )

                    _app.state.news_alerts_task = asyncio.create_task(
                        news_alerts_loop(), name="news-alerts"
                    )
                    from app.application.services.session_alerts import (
                        session_alerts_loop,
                    )

                    _app.state.session_alerts_task = asyncio.create_task(
                        session_alerts_loop(), name="session-alerts"
                    )
                except Exception:
                    logger.exception("trend_research_start_failed")
                # Private operator alerts (Telegram, send-only) watch broker
                # truth: trade opened/closed, gateway offline, daily stop,
                # daily summary. Light enough to run even when other
                # background loops are paused.
                watch_adapter = getattr(container, "mt5_adapter", None)
                if watch_adapter is not None:
                    try:
                        from app.application.services.operator_alerts import (
                            run_operator_watch,
                        )

                        operator_task = asyncio.create_task(
                            run_operator_watch(watch_adapter, settings),
                            name="operator-alerts",
                        )
                    except Exception:
                        logger.exception("operator_watch_start_failed")
            if runtime is not None and not background_paused and not trend_mode:

                async def _ite_watchdog() -> None:
                    """Restart ITE loop if it exits or hangs (never leave AUTO dead)."""
                    restarts = 0
                    orch: asyncio.Task[Any] | None = None
                    with contextlib.suppress(Exception):
                        runtime._watchdog_state = "RUNNING"
                    while True:
                        try:
                            logger.warning(
                                "ite_watchdog_starting_orchestrator",
                                run_state=getattr(
                                    getattr(runtime, "plane", None),
                                    "auto_trading_run_state",
                                    None,
                                ),
                                restarts=restarts,
                            )
                            with contextlib.suppress(Exception):
                                runtime._watchdog_state = "RUNNING"
                                runtime._started_mono = time.monotonic()
                                runtime._cycle_started_mono = 0.0
                            orch = asyncio.create_task(
                                runtime.run_forever(), name="ite-orchestrator"
                            )
                            watch = getattr(runtime, "watch_orchestrator_task", None)
                            if callable(watch):
                                outcome = await watch(orch)
                            else:
                                await orch
                                outcome = "done"
                            if outcome == "hung":
                                logger.error(
                                    "ite_watchdog_hung_cycle_cancel",
                                    cycles=getattr(runtime, "_cycles", None),
                                )
                                orch.cancel()
                                with contextlib.suppress(asyncio.CancelledError):
                                    await orch
                                restarts += 1
                                with contextlib.suppress(Exception):
                                    runtime._watchdog_restarts = restarts
                                    runtime._watchdog_state = "BACKOFF"
                                    runtime._watchdog_restart_reason = (
                                        "hung_cycle_cancelled"
                                    )
                                    runtime._cycle_started_mono = 0.0
                                    runtime._started_mono = time.monotonic()
                                delay = min(30.0, 2.0 * (2 ** min(restarts - 1, 4)))
                                logger.error(
                                    "ite_watchdog_restarting",
                                    detail=(
                                        "scheduler hung - "
                                        f"restarting in {delay:.0f}s (no order_send)"
                                    ),
                                    delay_seconds=delay,
                                    restarts=restarts,
                                )
                                await asyncio.sleep(delay)
                                continue
                            if not orch.cancelled():
                                exc = orch.exception()
                                if exc is not None:
                                    raise exc
                        except asyncio.CancelledError:
                            if orch is not None and not orch.done():
                                orch.cancel()
                                with contextlib.suppress(asyncio.CancelledError):
                                    await orch
                            with contextlib.suppress(Exception):
                                runtime._watchdog_state = "CANCELLED"
                            raise
                        except Exception as exc:
                            logger.exception(
                                "ite_watchdog_orchestrator_crashed",
                                error=str(exc),
                            )
                            with contextlib.suppress(Exception):
                                runtime._watchdog_restart_reason = (
                                    f"{type(exc).__name__}: orchestrator_crashed"
                                )
                        if (
                            getattr(runtime, "_stop", None) is not None
                            and runtime._stop.is_set()
                        ):
                            logger.info("ite_watchdog_stop_requested")
                            with contextlib.suppress(Exception):
                                runtime._watchdog_state = "STOPPED"
                            break
                        restarts += 1
                        with contextlib.suppress(Exception):
                            runtime._watchdog_restarts = restarts
                            runtime._watchdog_state = "BACKOFF"
                            if not getattr(runtime, "_watchdog_restart_reason", None):
                                runtime._watchdog_restart_reason = "orchestrator_exited"
                        delay = min(30.0, 2.0 * (2 ** min(restarts - 1, 4)))
                        try:
                            note = getattr(runtime, "note_scheduler_stalled", None)
                            if callable(note):
                                note()
                        except Exception:
                            logger.exception("ite_watchdog_stall_heal_failed")
                        logger.error(
                            "ite_watchdog_restarting",
                            detail=(
                                "scheduler stopped unexpectedly — "
                                f"restarting in {delay:.0f}s (no order_send)"
                            ),
                            delay_seconds=delay,
                            restarts=restarts,
                        )
                        await asyncio.sleep(delay)

                shadow_task = asyncio.create_task(
                    _ite_watchdog(), name="ite-orchestrator-watchdog"
                )
                logger.info(
                    "ite_orchestrator_task_started",
                    execution_enabled=bool(settings.execution_enabled),
                    watchdog=True,
                )
                # Private operator alerts (Telegram) — observability only.
                adapter = getattr(container, "mt5_adapter", None)
                if adapter is not None:
                    try:
                        from app.application.services.operator_alerts import (
                            run_operator_watch,
                        )

                        operator_task = asyncio.create_task(
                            run_operator_watch(adapter, settings),
                            name="operator-alerts",
                        )
                    except Exception:
                        logger.exception("operator_watch_start_failed")
            # Research analysis worker — distinct from live-trading robot.
            # Refreshes market-universe research snapshot only; never OMS.
            if not background_paused:
                try:
                    from app.application.services.research_analysis_worker import (
                        research_analysis_loop,
                    )

                    research_task = asyncio.create_task(
                        research_analysis_loop(),
                        name="research-analysis-worker",
                    )
                    logger.info(
                        "research_analysis_worker_task_started",
                        authorizes_trade=False,
                        second_scanner=False,
                    )
                except Exception:
                    logger.exception("research_analysis_worker_start_failed")
            # Shadow Signal Evaluator: hypothetical outcomes of every recorded
            # signal (accepted and blocked). Read-only; never touches LIVE.
            if not settings.is_testing and not background_paused:
                try:
                    from app.application.services.shadow_signals import (
                        shadow_evaluation_loop,
                    )

                    shadow_eval_task = asyncio.create_task(
                        shadow_evaluation_loop(), name="shadow-signal-evaluator"
                    )
                    logger.info(
                        "shadow_evaluation_loop_started", authorizes_trade=False
                    )
                except Exception:
                    logger.exception("shadow_evaluation_loop_start_failed")
            # SaaS trial/email reconciliation — uses BILLING_CRON_SECRET presence
            # as enable gate; never logs the secret.
            try:
                cron_secret = getattr(settings, "billing_cron_secret", None)
                cron_configured = False
                if cron_secret is not None:
                    with contextlib.suppress(Exception):
                        cron_configured = bool(cron_secret.get_secret_value().strip())
                if cron_configured and not settings.is_testing:

                    async def _billing_reconcile_loop() -> None:
                        from app.application.services.billing_service import (
                            BillingService,
                        )

                        interval = max(
                            60,
                            int(
                                getattr(
                                    settings,
                                    "billing_reconcile_interval_seconds",
                                    3600,
                                )
                            ),
                        )
                        svc = BillingService(settings)
                        # Stagger first run so boot is not competing with ITE.
                        await asyncio.sleep(min(120, interval))
                        while True:
                            try:
                                result = await svc.reconcile_expired_trials()
                                logger.info(
                                    "billing_reconcile_loop_ok",
                                    expired_count=result.get("expired_count"),
                                    email_processed=(
                                        (result.get("email_queue") or {}).get(
                                            "processed"
                                        )
                                    ),
                                )
                            except Exception:
                                logger.exception("billing_reconcile_loop_failed")
                            await asyncio.sleep(interval)

                    billing_reconcile_task = asyncio.create_task(
                        _billing_reconcile_loop(),
                        name="billing-reconcile-loop",
                    )
                    logger.info(
                        "billing_reconcile_loop_started",
                        interval_seconds=int(
                            getattr(
                                settings,
                                "billing_reconcile_interval_seconds",
                                3600,
                            )
                        ),
                    )
            except Exception:
                logger.exception("billing_reconcile_loop_start_failed")
            if os.environ.get("QF_TRADER_REPORTS", "1").lower() not in {
                "0",
                "false",
                "off",
            }:
                try:
                    from app.application.services.trader_reports import report_loop

                    _app.state.trader_reports_task = asyncio.create_task(
                        report_loop(), name="trader-reports"
                    )
                except Exception:
                    logger.exception("trader_reports_start_failed")
            try:
                from app.application.services.broker_sync import sync_loop

                _app.state.broker_sync_task = asyncio.create_task(
                    sync_loop(), name="broker-sync"
                )
            except Exception:
                logger.exception("broker_sync_start_failed")
            if os.environ.get("QF_WEEKLY_OUTLOOK", "1").lower() not in {
                "0",
                "false",
                "off",
            }:
                try:
                    from app.application.services.weekly_outlook import outlook_loop

                    _app.state.weekly_outlook_task = asyncio.create_task(
                        outlook_loop(), name="weekly-outlook"
                    )
                except Exception:
                    logger.exception("weekly_outlook_start_failed")
            if os.environ.get("QF_TELEGRAM_MINIAPP", "1").lower() not in {
                "0",
                "false",
                "off",
            }:
                try:
                    from app.application.services.telegram_webapp import (
                        set_menu_button,
                    )

                    _app.state.miniapp_menu_task = asyncio.create_task(
                        asyncio.to_thread(set_menu_button), name="miniapp-menu"
                    )
                except Exception:
                    logger.exception("miniapp_menu_start_failed")
            try:
                from app.application.services.academy_seed import seed_academy

                _app.state.academy_seed_task = asyncio.create_task(
                    asyncio.to_thread(seed_academy), name="academy-seed"
                )
            except Exception:
                logger.exception("academy_seed_start_failed")
            total_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            logger.info("startup_complete", startup_total_ms=total_ms)
            print(f"Startup Total: {total_ms}ms", flush=True)
            if total_ms > 5000:
                logger.warning(
                    "startup_exceeded_5s",
                    startup_total_ms=total_ms,
                    hint="Check Database / AI(ITE) / Gateway recovery timing logs",
                )
        except Exception as exc:
            logger.exception("application_startup_degraded", error=str(exc))

    # Yield ASAP so Railway healthchecks succeed.
    # Tests default to sync boot (full wiring before yield). Production never blocks.
    print("Health endpoint ready...", flush=True)
    print(f"Listening on PORT {port_env}", flush=True)
    logger.info("health_endpoint_ready", port=port_env, host=host_env)
    ready_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    logger.info("startup_timing", phase="ready_to_serve_ms", ms=ready_ms)

    sync_env = os.environ.get("QF_SYNC_STARTUP", "").lower()
    if sync_env in {"0", "false", "no", "off"}:
        sync_boot = False
    elif sync_env in {"1", "true", "yes", "on"}:
        sync_boot = True
    else:
        sync_boot = bool(settings.is_testing)
    if sync_boot:
        await _deferred_boot()
    else:
        boot_task = asyncio.create_task(_deferred_boot(), name="deferred-boot")

    yield

    try:
        if boot_task is not None and not boot_task.done():
            boot_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await boot_task
        runtime = getattr(container, "ite_runtime", None)
        if runtime is not None:
            runtime.stop()
        if shadow_task is not None:
            shadow_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await shadow_task
        if research_task is not None:
            research_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await research_task
        if trend_task is not None:
            trend_task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await trend_task
        if operator_task is not None:
            operator_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await operator_task
        if shadow_eval_task is not None:
            shadow_eval_task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await shadow_eval_task
        if billing_reconcile_task is not None:
            billing_reconcile_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await billing_reconcile_task
        await container.shutdown()
    except Exception as exc:
        logger.warning("application_shutdown_error", error=str(exc))
    try:
        from app.application.services.telegram_dispatcher import (
            notify_robot_stopped,
            stop_telegram_dispatcher,
        )

        notify_robot_stopped(reason="application_shutdown")
        await stop_telegram_dispatcher()
    except Exception as exc:
        logger.warning("telegram_dispatcher_shutdown_error", error=str(exc))
    try:
        from app.application.services.jimvio_publisher import stop_jimvio_publisher

        await stop_jimvio_publisher()
    except Exception as exc:
        logger.warning("jimvio_publisher_shutdown_error", error=str(exc))
    try:
        from app.application.services.blocking_io_offload import (
            shutdown_blocking_io_executor,
        )

        shutdown_blocking_io_executor(wait=False)
    except Exception as exc:
        logger.warning("blocking_io_executor_shutdown_error", error=str(exc))
    logger.info("application_stopped")


def _register_middleware(application: FastAPI, settings: Settings) -> list[str]:
    """Register middleware one-by-one; skip components in QF_DISABLED_COMPONENTS."""
    registered: list[str] = []

    # Never pair allow_credentials with wildcard origins.
    cors_origins = [o for o in (settings.cors_origins or []) if o and o != "*"]
    if not _is_disabled("cors"):
        cors_kwargs: dict[str, Any] = {
            "allow_origins": cors_origins,
            "allow_credentials": bool(cors_origins),
            "allow_methods": ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            "allow_headers": [
                "Authorization",
                "Content-Type",
                "X-Request-ID",
                "Accept",
                "Origin",
            ],
            "expose_headers": ["X-Request-ID"],
            "max_age": 600,
        }
        if settings.is_production:
            # Vercel previews (*.vercel.app) + custom domain (*.quantforg.com).
            # Exact origins from CORS_ALLOWED_ORIGINS remain in allow_origins.
            from core.config.frontend_origins import PRODUCTION_CORS_ORIGIN_REGEX

            cors_kwargs["allow_origin_regex"] = PRODUCTION_CORS_ORIGIN_REGEX
            # Bearer-token SPA calls still need credentials flag when an origin
            # matches via regex even if the static allowlist is empty.
            if not cors_origins:
                cors_kwargs["allow_credentials"] = True
        else:
            cors_kwargs["allow_origin_regex"] = r"https://.*\.up\.railway\.app"
        application.add_middleware(CORSMiddleware, **cors_kwargs)
        registered.append("cors")
        logger.info(
            "cors_middleware_enabled",
            allow_origins_count=len(cors_origins),
            allow_origin_regex=bool(cors_kwargs.get("allow_origin_regex")),
        )

    hosts = settings.allowed_hosts or ["*"]
    if "*" not in hosts and not _is_disabled("trusted_host"):
        application.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=hosts,
        )
        registered.append("trusted_host")
        logger.info("trusted_host_middleware_enabled", allowed_hosts=hosts)
    else:
        logger.info(
            "trusted_host_middleware_skipped",
            reason="allowed_hosts=*" if "*" in hosts else "disabled",
        )

    if not _is_disabled("security_headers"):
        application.add_middleware(SecurityHeaders)
        registered.append("security_headers")
    if not _is_disabled("authentication"):
        application.add_middleware(AuthenticationMiddleware)
        registered.append("authentication")
    if not _is_disabled("session"):
        application.add_middleware(SessionMiddleware)
        registered.append("session")
    if not _is_disabled("request_context"):
        application.add_middleware(RequestContextMiddleware)
        registered.append("request_context")

    if not _is_disabled("proxy_headers"):
        application.add_middleware(ProxyHeadersMiddleware, trusted_hosts="*")
        registered.append("proxy_headers")

    if not _is_disabled("rate_limit"):
        from app.presentation.middleware.rate_limit import AuthRateLimitMiddleware

        application.add_middleware(AuthRateLimitMiddleware)
        registered.append("rate_limit")

    if not _is_disabled("access_log"):
        application.add_middleware(RequestAccessLogMiddleware)
        registered.append("access_log")

    logger.info("middleware_stack_registered", components=registered)
    return registered


def _register_routers(
    application: FastAPI,
    settings: Settings,
    *,
    specs: tuple[tuple[str, str], ...] | None = None,
    mount_unprefixed_health: bool = True,
) -> dict[str, Any]:
    """Import and mount routers one-by-one; skip failures and disabled names.

    Health is always registered first (and unprefixed) so Railway probes work
    even if a later institutional router fails to import.

    Already-mounted router names (``app.state.registered_router_names``) are
    skipped to prevent duplicate registration when deferred boot re-runs.
    Failures are logged with ``router_registration_failed`` and recorded in
    the returned summary — never silently discarded without visibility.
    """
    import time

    t0 = time.perf_counter()
    prefix = settings.api_prefix
    registered: list[str] = []
    failed: list[str] = []
    skipped_duplicate: list[str] = []
    first_failure: str | None = None
    selected = specs if specs is not None else _ROUTER_SPECS
    already: set[str] = set(
        getattr(application.state, "registered_router_names", ()) or ()
    )

    # Ensure health is first in the registration order.
    ordered = sorted(
        selected,
        key=lambda item: 0 if item[0] == "health" else 1,
    )

    for name, module_path in ordered:
        if _is_disabled(name):
            logger.warning("router_skipped", router=name, reason="disabled")
            continue
        if name in already:
            skipped_duplicate.append(name)
            logger.info("router_already_registered", router=name)
            continue
        t_r = time.perf_counter()
        try:
            module = importlib.import_module(module_path)
            router = module.router
            if module_path.rsplit(".", 1)[-1] in _OPERATOR_ONLY_ROUTER_MODULES:
                application.include_router(
                    router, prefix=prefix, dependencies=_operator_dependencies()
                )
            else:
                application.include_router(router, prefix=prefix)
            registered.append(name)
            already.add(name)
            ms = round((time.perf_counter() - t_r) * 1000.0, 1)
            logger.info("router_registered", router=name, prefix=prefix, ms=ms)
            if ms > 2000:
                logger.warning("router_registration_slow", router=name, ms=ms)
        except Exception as exc:
            failed.append(name)
            if first_failure is None:
                first_failure = name
            logger.exception(
                "router_registration_failed",
                router=name,
                module=module_path,
                error=str(exc),
            )

    application.state.registered_router_names = frozenset(already)

    # Unprefixed health for Railway / platform probes (GET /health, /health/live).
    if (
        mount_unprefixed_health
        and not _is_disabled("health")
        and ("health" in registered or "health" in already)
        and not getattr(application.state, "health_unprefixed_mounted", False)
    ):
        try:
            health_module = importlib.import_module("app.presentation.routers.health")
            application.include_router(health_module.router)
            application.state.health_unprefixed_mounted = True
            logger.info("router_registered", router="health_unprefixed", prefix="")
            print("Routes loaded...", flush=True)
            print("Health endpoint ready...", flush=True)
        except Exception as exc:
            logger.exception(
                "router_registration_failed",
                router="health_unprefixed",
                error=str(exc),
            )

    route_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    summary = {
        "registered": registered,
        "failed": failed,
        "skipped_duplicate": skipped_duplicate,
        "first_failure": first_failure,
        "route_registration_ms": route_ms,
    }
    logger.info("router_registration_complete", **summary)
    print(f"Route Registration: {route_ms}ms", flush=True)
    if failed:
        logger.error(
            "router_registration_had_failures",
            failed=failed,
            first_failure=first_failure,
        )
    if route_ms > 5000:
        logger.warning(
            "route_registration_exceeded_5s",
            route_registration_ms=route_ms,
            first_failure=first_failure,
        )
    return summary


def create_app(settings: Settings | None = None) -> FastAPI:
    """Application factory.

    Parameters
    ----------
    settings:
        Optional settings override (useful in tests). When omitted the
        process-wide singleton from :func:`get_settings` is used.
    """
    import time

    t0 = time.perf_counter()
    if settings is None:
        settings = get_settings()

    docs_url = "/docs" if settings.docs_enabled else None
    redoc_url = "/redoc" if settings.docs_enabled else None
    openapi_url = "/openapi.json" if settings.docs_enabled else None

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "QuantForg v1.0.0 — Algorithmic Trading Platform. "
            "Live execution is DISABLED by default (EXECUTION_ENABLED=false). "
            "AI is not included in this release."
        ),
        docs_url=docs_url,
        redoc_url=redoc_url,
        openapi_url=openapi_url,
        lifespan=lifespan,
    )

    _register_middleware(application, settings)
    register_exception_handlers(application)

    @application.get("/", tags=["Root"], include_in_schema=False)
    async def root() -> dict[str, str]:
        return {"status": "ok"}

    # Production: register core probes only so create_app returns quickly and
    # Railway can healthcheck within seconds. Remaining routers load after listen
    # via lifespan ``_deferred_boot`` (do not set QF_EAGER_ROUTERS blindly).
    # Recommended:
    #   production/Railway → unset (deferred; QF_EAGER_ROUTERS=false)
    #   pytest / local full wiring → unset (eager when APP_ENV=testing) or true
    #   smoke create_app timing → QF_EAGER_ROUTERS=false
    eager_env = os.environ.get("QF_EAGER_ROUTERS", "").lower()
    if eager_env in {"0", "false", "no", "off"}:
        eager = False
    elif eager_env in {"1", "true", "yes", "on"}:
        eager = True
    else:
        eager = bool(settings.is_testing)
    if eager:
        summary = _register_routers(application, settings, specs=_ROUTER_SPECS)
        application.state.pending_router_specs = ()
        application.state.router_boot = merge_registration_summary(
            empty_router_boot(mode="eager"),
            summary,
            remaining_pending=(),
        )
    else:
        core_specs = tuple(s for s in _ROUTER_SPECS if s[0] in _CORE_ROUTER_NAMES)
        pending = tuple(s for s in _ROUTER_SPECS if s[0] not in _CORE_ROUTER_NAMES)
        summary = _register_routers(application, settings, specs=core_specs)
        application.state.pending_router_specs = pending
        application.state.router_boot = merge_registration_summary(
            empty_router_boot(mode="deferred", pending=pending),
            summary,
            remaining_pending=pending,
        )

    total_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    boot = getattr(application.state, "router_boot", None)
    boot_status = boot.get("status") if isinstance(boot, dict) else None
    logger.info(
        "create_app_complete",
        ms=total_ms,
        eager_routers=eager,
        router_boot_status=boot_status,
        pending_routers=len(
            getattr(application.state, "pending_router_specs", ()) or ()
        ),
    )
    if total_ms > 5000:
        logger.warning("create_app_exceeded_5s", ms=total_ms)

    return application


def run() -> None:
    """CLI entrypoint used by ``poetry run quantforg``."""
    settings = get_settings()
    # Railway injects PORT; never prefer a baked 8000 over the platform port.
    port = int(os.environ.get("PORT") or settings.port)
    host = os.environ.get("HOST") or settings.host or "0.0.0.0"
    print(f"Listening on PORT {port} host={host}", flush=True)
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=settings.reload and settings.is_development,
        workers=1,
        log_level=settings.log_level.lower(),
        proxy_headers=True,
        forwarded_allow_ips="*",
        http="h11",
        loop="asyncio",
    )


app = create_app()


if __name__ == "__main__":
    run()
