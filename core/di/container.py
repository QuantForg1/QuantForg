"""Application-scoped dependency injection container.

The container is constructed once during FastAPI lifespan startup and
torn down on shutdown. Presentation-layer dependency providers resolve
services from this container rather than constructing them inline.
"""

from __future__ import annotations

import contextlib
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from core.config.settings import Settings
from core.database.session import DatabaseManager
from core.logging import get_logger

if TYPE_CHECKING:
    from app.infrastructure.cache.redis_client import RedisClient
    from app.infrastructure.supabase.client import SupabaseClient

logger = get_logger(__name__)


@dataclass
class Container:
    """Holds shared application dependencies for the process lifetime.

    Attributes
    ----------
    settings:
        Validated application configuration.
    database:
        Async database manager (engine + session factory).
    redis:
        Redis client wrapper, initialised during ``startup``.
    supabase:
        Supabase client wrapper, initialised during ``startup`` when configured.
    uow_factory:
        Unit of Work factory for identity profile persistence.
    """

    settings: Settings
    database: DatabaseManager
    redis: RedisClient | None = field(default=None, init=False)
    supabase: SupabaseClient | None = field(default=None, init=False)
    uow_factory: Any = field(default=None, init=False)
    platform_uow_factory: Any = field(default=None, init=False)
    broker_uow_factory: Any = field(default=None, init=False)
    broker_registry: Any = field(default=None, init=False)
    broker_health_monitor: Any = field(default=None, init=False)
    broker_reconnect_manager: Any = field(default=None, init=False)
    mt5_adapter: Any = field(default=None, init=False)
    mt5_uow_factory: Any = field(default=None, init=False)
    mt5_market_data: Any = field(default=None, init=False)
    mt5_order_validation: Any = field(default=None, init=False)
    execution_uow_factory: Any = field(default=None, init=False)
    execution_audit_uow_factory: Any = field(default=None, init=False)
    execution_safety: Any = field(default=None, init=False)
    execution_gateway: Any = field(default=None, init=False)
    portfolio_uow_factory: Any = field(default=None, init=False)
    portfolio_sync: Any = field(default=None, init=False)
    risk_uow_factory: Any = field(default=None, init=False)
    risk_engine: Any = field(default=None, init=False)
    strategy_uow_factory: Any = field(default=None, init=False)
    strategy_runtime: Any = field(default=None, init=False)
    backtest_uow_factory: Any = field(default=None, init=False)
    backtest_engine: Any = field(default=None, init=False)
    paper_uow_factory: Any = field(default=None, init=False)
    paper_trading_engine: Any = field(default=None, init=False)
    walkforward_uow_factory: Any = field(default=None, init=False)
    walkforward_engine: Any = field(default=None, init=False)
    ops_uow_factory: Any = field(default=None, init=False)
    metrics_collector: Any = field(default=None, init=False)
    alerting_service: Any = field(default=None, init=False)
    ite_runtime: Any = field(default=None, init=False)

    async def startup(self) -> None:
        """Start managed infrastructure; optional deps fail soft with warnings."""
        try:
            await self.database.start()
        except Exception as exc:
            logger.warning("database_startup_failed", error=str(exc))

        from app.application.services.broker_health import (
            AutomaticReconnectManager,
            ConnectionHealthMonitor,
        )
        from app.infrastructure.brokers.placeholders import (
            register_placeholder_adapters,
        )
        from app.infrastructure.brokers.registry import BrokerRegistry
        from app.infrastructure.cache.redis_client import RedisClient
        from app.infrastructure.persistence.factory import build_persistence_factories

        if self.settings.redis_configured:
            self.redis = RedisClient(self.settings)
            try:
                await self.redis.connect()
            except Exception as exc:
                logger.warning("redis_startup_failed", error=str(exc))
                self.redis = None
        else:
            self.redis = None
            logger.info("redis_disabled", reason="REDIS_URL not configured")

        if self.settings.supabase_configured and self.supabase is None:
            try:
                from app.infrastructure.supabase.client import SupabaseClient

                self.supabase = SupabaseClient(self.settings)
                self.supabase.connect()
            except Exception as exc:
                logger.warning("supabase_startup_failed", error=str(exc))
                self.supabase = None

        try:
            persistence = build_persistence_factories(
                self.settings, self.database, supabase=self.supabase
            )
        except Exception as exc:
            logger.warning("persistence_factory_failed", error=str(exc))
            from app.infrastructure.persistence.memory_ops import (
                MemoryOpsUnitOfWorkFactory,
            )

            persistence = {"ops_uow_factory": MemoryOpsUnitOfWorkFactory()}

        self.platform_uow_factory = persistence.get("platform_uow_factory")
        self.broker_uow_factory = persistence.get("broker_uow_factory")
        self.mt5_uow_factory = persistence.get("mt5_uow_factory")
        self.execution_uow_factory = persistence.get("execution_uow_factory")
        self.execution_audit_uow_factory = persistence.get(
            "execution_audit_uow_factory"
        )
        self.portfolio_uow_factory = persistence.get("portfolio_uow_factory")
        self.risk_uow_factory = persistence.get("risk_uow_factory")
        self.strategy_uow_factory = persistence.get("strategy_uow_factory")
        self.backtest_uow_factory = persistence.get("backtest_uow_factory")
        self.paper_uow_factory = persistence.get("paper_uow_factory")
        self.walkforward_uow_factory = persistence.get("walkforward_uow_factory")
        self.ops_uow_factory = persistence.get("ops_uow_factory")
        if self.ops_uow_factory is None:
            from app.infrastructure.persistence.memory_ops import (
                MemoryOpsUnitOfWorkFactory,
            )

            self.ops_uow_factory = MemoryOpsUnitOfWorkFactory()
        if persistence.get("uow_factory") is not None:
            self.uow_factory = persistence["uow_factory"]

        self.broker_registry = BrokerRegistry()
        register_placeholder_adapters(self.broker_registry)
        self.broker_health_monitor = ConnectionHealthMonitor()
        self.broker_reconnect_manager = AutomaticReconnectManager()

        from app.infrastructure.brokers.mt5 import (
            GatewayMT5Client,
            MockMT5Client,
            MT5Adapter,
        )

        execution_enabled = bool(self.settings.execution_enabled)
        try:
            if self.settings.mt5_enabled:
                gateway_url = (self.settings.mt5_gateway_base_url or "").strip()
                gateway_token = (self.settings.mt5_gateway_caller_token or "").strip()
                using_gateway = False
                if gateway_url and gateway_token:
                    try:
                        client: Any = GatewayMT5Client(
                            base_url=gateway_url,
                            token=gateway_token,
                            timeout_seconds=float(
                                self.settings.mt5_connect_timeout_seconds
                            ),
                        )
                        using_gateway = True
                        logger.info(
                            "mt5_gateway_client_configured",
                            base_url=client.base_url,
                            token_configured=True,
                            token_len=len(gateway_token),
                            timeout_seconds=float(
                                self.settings.mt5_connect_timeout_seconds
                            ),
                        )
                    except ValueError as exc:
                        logger.warning(
                            "mt5_gateway_base_url_invalid",
                            raw=gateway_url,
                            error=str(exc),
                        )
                        client = MockMT5Client()
                else:
                    client = MockMT5Client()
                    # Empty caller token is the root cause of
                    # gateway_auth_rejected received=<empty> when something
                    # still reaches the Windows host without Authorization.
                    if gateway_url and not gateway_token:
                        logger.error(
                            "mt5_gateway_caller_token_missing",
                            base_url_set=True,
                            token_set=False,
                            using="MockMT5Client",
                            hint=(
                                "Set Railway MT5_GATEWAY_CALLER_TOKEN (or "
                                "MT5_GATEWAY_TOKEN) to the same value as Windows "
                                "MT5_GATEWAY_TOKEN so GatewayMT5Client sends "
                                "Authorization + X-Gateway-Token"
                            ),
                        )
                    else:
                        logger.info(
                            "mt5_gateway_client_not_configured",
                            base_url_set=bool(gateway_url),
                            token_set=bool(gateway_token),
                            using="MockMT5Client",
                        )
                # Never enable live send on MockMT5Client — that invents tickets.
                live_enabled = execution_enabled and using_gateway
                if execution_enabled and not using_gateway:
                    logger.warning(
                        "execution_enabled_ignored_without_gateway",
                        reason="MockMT5Client cannot place real MT5 orders",
                    )
                self.mt5_adapter = MT5Adapter(
                    client=client, execution_enabled=live_enabled
                )
                self.broker_registry.register(self.mt5_adapter)
            else:
                self.mt5_adapter = MT5Adapter(
                    client=MockMT5Client(), execution_enabled=False
                )
        except Exception as exc:
            logger.warning("mt5_startup_failed", error=str(exc))
            self.mt5_adapter = MT5Adapter(
                client=MockMT5Client(), execution_enabled=False
            )

        from app.application.services.execution_gateway import ExecutionGateway
        from app.application.services.execution_safety import ExecutionSafetyService
        from app.application.services.institutional_decision_pipeline import (
            oms_risk_config_from_ite,
        )
        from app.application.services.mt5_market_data import MT5MarketDataService
        from app.application.services.mt5_order_validation import (
            MT5OrderValidationService,
        )
        from app.application.services.portfolio_sync import PortfolioSyncService
        from app.application.services.risk_engine import RiskEngine
        from app.application.services.strategy_runtime import StrategyRuntimeService
        from app.domain.entities.execution_safety import ExecutionPolicy
        from app.domain.entities.strategy_runtime import StrategyRuntimeConfig

        self.mt5_market_data = MT5MarketDataService(adapter=self.mt5_adapter)
        self.mt5_order_validation = MT5OrderValidationService(adapter=self.mt5_adapter)
        self.execution_safety = ExecutionSafetyService(
            adapter=self.mt5_adapter,
            order_validation=self.mt5_order_validation,
            policy=ExecutionPolicy(),
        )
        self.execution_gateway = ExecutionGateway(
            adapter=self.mt5_adapter,
            order_validation=self.mt5_order_validation,
        )
        self.portfolio_sync = PortfolioSyncService(adapter=self.mt5_adapter)
        self.risk_engine = RiskEngine(config=oms_risk_config_from_ite())
        self.strategy_runtime = StrategyRuntimeService(
            market_data=self.mt5_market_data,
            portfolio_sync=self.portfolio_sync,
            risk_engine=self.risk_engine,
            config=StrategyRuntimeConfig(),
        )
        from app.application.services.backtest_engine import BacktestEngine
        from app.application.services.backtest_metrics import MetricsEngine

        self.backtest_engine = BacktestEngine(
            strategy_runtime=self.strategy_runtime,
            risk_engine=self.risk_engine,
            execution_safety=self.execution_safety,
            metrics_engine=MetricsEngine(),
        )
        from app.application.services.paper_market_listener import PaperMarketListener
        from app.application.services.paper_trading import PaperTradingEngine
        from app.application.services.virtual_broker import VirtualBroker
        from app.domain.entities.paper import PaperBrokerAssumptions

        self.paper_trading_engine = PaperTradingEngine(
            market_listener=PaperMarketListener(market_data=self.mt5_market_data),
            broker=VirtualBroker(assumptions=PaperBrokerAssumptions()),
        )
        from app.application.services.rolling_windows import RollingWindowScheduler
        from app.application.services.walkforward_engine import WalkForwardEngine
        from app.application.services.walkforward_robustness import RobustnessEngine

        self.walkforward_engine = WalkForwardEngine(
            backtest_engine=self.backtest_engine,
            window_scheduler=RollingWindowScheduler(),
            robustness_engine=RobustnessEngine(),
        )
        from app.application.services.alerting_service import AlertingService
        from app.application.services.metrics_collector import MetricsCollector

        self.metrics_collector = MetricsCollector()
        self.alerting_service = AlertingService(
            uow_factory=self.ops_uow_factory,
            metrics=self.metrics_collector,
        )

        # ITE Shadow Production wiring — Guarded OMS + shared kill + orchestrator
        self.ite_runtime = None
        try:
            from app.application.services.institutional_ite_runtime import (
                build_ite_runtime,
                set_ite_runtime,
            )

            interval = float(
                getattr(self.settings, "shadow_orchestrator_interval_seconds", 0) or 0
            )
            if interval <= 0:
                import os

                try:
                    interval = float(
                        os.environ.get("ITE_CYCLE_INTERVAL_SECONDS") or "5"
                    )
                except Exception:
                    interval = 5.0
            interval = max(1.0, min(interval, 60.0))
            self.ite_runtime = build_ite_runtime(
                settings=self.settings,
                mt5_adapter=self.mt5_adapter,
                execution_gateway=self.execution_gateway,
                execution_safety=self.execution_safety,
                mt5_order_validation=self.mt5_order_validation,
                supabase=self.supabase,
                interval_seconds=interval,
            )
            set_ite_runtime(self.ite_runtime)
            # Restore swing/scalping/alpha knobs after restart (ops state hydrate).
            try:
                from app.application.services.ai_scalping_mode import (
                    apply_trading_mode_to_runtime,
                )

                plane = self.ite_runtime.plane
                mode = str(getattr(plane, "trading_mode", "scalping") or "scalping")
                if (
                    bool(getattr(plane, "alpha_engine_enabled", False))
                    and mode == "swing"
                ):
                    mode = "alpha"
                applied = apply_trading_mode_to_runtime(self.ite_runtime, mode=mode)
                logger.info(
                    "trading_mode_restored_on_startup",
                    mode=applied.get("trading_mode"),
                    max_open=getattr(plane, "max_open_trades", None),
                )
            except Exception as mode_exc:
                logger.exception(
                    "trading_mode_restore_on_startup_failed",
                    error=str(mode_exc),
                )
            logger.info(
                "ite_runtime_wired",
                mode=self.ite_runtime.plane.mode.value,
                kill_switch=self.ite_runtime.plane.kill_switch_armed,
                execution_enabled=bool(self.settings.execution_enabled),
                oms_orders_allowed=self.ite_runtime.plane.oms_orders_allowed(),
                trading_mode=getattr(
                    self.ite_runtime.plane, "trading_mode", "scalping"
                ),
            )
            # Production hardening v6 — restore open MT5 positions AFTER listen.
            # Never block web startup / Railway healthchecks on gateway I/O.
            try:
                import asyncio
                import os

                from app.domain.institutional_trading.production_hardening import (
                    DEFAULT_HARDENING_CONFIG,
                    recover_positions_from_mt5,
                )

                recovery_enabled = (
                    DEFAULT_HARDENING_CONFIG.recovery_on_startup
                    and self.mt5_adapter is not None
                    and os.environ.get("QF_RECOVERY_ON_STARTUP", "true").lower()
                    not in {"0", "false", "no", "off"}
                )
                if recovery_enabled:
                    adapter = self.mt5_adapter
                    engine = self.ite_runtime.position_management.engine

                    async def _recover_bg() -> None:
                        last_err: str | None = None
                        for attempt in range(1, 6):
                            try:
                                from functools import partial
                                from importlib import import_module

                                qf_cap = import_module(
                                    "app.domain.institutional_trading"
                                    ".operations.quantforg_position_cap"
                                )
                                from app.domain.trading.gold_only import GOLD_SYMBOL

                                # Multi-symbol cold start: restore every QuantForg
                                # magic desk present on the broker book (not gold-only).
                                live_rows: list[Any] = []
                                try:
                                    # Off the event loop: a hung gateway
                                    # /positions froze the API for 92 s (17 Nov).
                                    live_rows = list(
                                        await asyncio.to_thread(adapter.list_positions)
                                        or []
                                    )
                                except Exception:
                                    live_rows = []
                                recover_syms: list[str] = []
                                seen: set[str] = set()
                                for row in live_rows:
                                    if not qf_cap.belongs_to_quantforg(row):
                                        continue
                                    key = qf_cap.position_symbol(row).strip().upper()
                                    if not key or key in seen:
                                        continue
                                    seen.add(key)
                                    recover_syms.append(
                                        qf_cap.position_symbol(row).strip()
                                    )
                                if not recover_syms:
                                    recover_syms = [GOLD_SYMBOL]

                                recovery: dict[str, Any] = {
                                    "ok": True,
                                    "symbols": recover_syms,
                                    "registered": 0,
                                    "restored": 0,
                                }
                                for sym in recover_syms:
                                    part = await asyncio.to_thread(
                                        partial(
                                            recover_positions_from_mt5,
                                            mt5_adapter=adapter,
                                            engine=engine,
                                            symbol=sym,
                                        )
                                    )
                                    if not part.get("ok"):
                                        recovery["ok"] = False
                                        last_err = str(part.get("error") or "not_ok")
                                    recovery["registered"] = int(
                                        recovery.get("registered") or 0
                                    ) + int(part.get("registered") or 0)
                                    recovery["restored"] = int(
                                        recovery.get("restored") or 0
                                    ) + int(part.get("restored") or 0)
                                if recovery.get("ok"):
                                    logger.info(
                                        "position_recovery_on_startup",
                                        attempt=attempt,
                                        **{
                                            k: v
                                            for k, v in recovery.items()
                                            if k != "ok"
                                        },
                                        ok=True,
                                    )
                                    return
                                last_err = last_err or "not_ok"
                            except Exception as rec_exc:
                                last_err = str(rec_exc)
                                logger.warning(
                                    "position_recovery_on_startup_retry",
                                    attempt=attempt,
                                    error=last_err,
                                )
                            await asyncio.sleep(min(2.0 * attempt, 10.0))
                        logger.warning(
                            "position_recovery_on_startup_failed",
                            error=last_err or "exhausted_retries",
                        )

                    asyncio.create_task(  # noqa: RUF006
                        _recover_bg(), name="mt5-position-recovery"
                    )
                    logger.info("position_recovery_scheduled_background")
            except Exception as rec_exc:
                logger.warning("position_recovery_schedule_failed", error=str(rec_exc))
        except Exception as exc:
            logger.warning("ite_runtime_wire_failed", error=str(exc))

        # Backend-owned broker auto-restore (encrypted profile → gateway).
        # Independent of ITE wiring; browser not required; no second Gateway.
        try:
            import asyncio
            import os

            restore_enabled = self.mt5_adapter is not None and os.environ.get(
                "QF_BROKER_AUTO_RESTORE", "true"
            ).lower() not in {"0", "false", "no", "off"}
            if restore_enabled:
                from app.application.services.weltrade_integration import (
                    WeltradeIntegrationService,
                )

                adapter = self.mt5_adapter
                uow = self.mt5_uow_factory
                restore_event = getattr(self, "broker_restore_finished", None)
                if restore_event is None:
                    restore_event = asyncio.Event()
                    self.broker_restore_finished = restore_event

                async def _broker_restore_bg() -> None:
                    await asyncio.sleep(1.5)
                    try:
                        existing = getattr(self, "weltrade_integration", None)
                        if existing is None:
                            existing = WeltradeIntegrationService(
                                adapter=adapter,
                                uow_factory=uow,
                            )
                            self.weltrade_integration = existing
                        try:
                            from app.application.services.runtime_policy_store import (
                                bootstrap_owner_control_plane,
                            )

                            await asyncio.to_thread(bootstrap_owner_control_plane)
                        except Exception as schema_exc:
                            logger.warning(
                                "owner_control_bootstrap_failed",
                                error_type=type(schema_exc).__name__,
                            )
                        result = await existing.auto_restore_on_startup()
                        logger.info(
                            "broker_startup_restore_finished",
                            ok=bool(result and result.get("ok")),
                            state=(result or {}).get("state"),
                        )
                    except Exception as restore_exc:
                        logger.warning(
                            "broker_startup_restore_failed",
                            error=str(restore_exc),
                        )
                    finally:
                        restore_event.set()

                asyncio.create_task(  # noqa: RUF006
                    _broker_restore_bg(), name="broker-auto-restore"
                )
                logger.info("broker_auto_restore_scheduled_background")
            else:
                ev = getattr(self, "broker_restore_finished", None)
                if ev is None:
                    self.broker_restore_finished = asyncio.Event()
                    ev = self.broker_restore_finished
                ev.set()
        except Exception as restore_sched_exc:
            logger.warning(
                "broker_auto_restore_schedule_failed",
                error=str(restore_sched_exc),
            )
            with contextlib.suppress(Exception):
                import asyncio

                ev = getattr(self, "broker_restore_finished", None)
                if ev is None:
                    self.broker_restore_finished = asyncio.Event()
                    ev = self.broker_restore_finished
                ev.set()

        logger.info(
            "container_startup_complete",
            env=self.settings.app_env.value,
            redis=self.redis is not None,
            supabase=self.supabase is not None,
            execution_enabled=bool(self.settings.execution_enabled),
        )

    async def shutdown(self) -> None:
        """Gracefully close all managed infrastructure connections."""
        self.uow_factory = None
        self.platform_uow_factory = None
        self.broker_uow_factory = None
        self.broker_registry = None
        self.broker_health_monitor = None
        self.broker_reconnect_manager = None
        self.mt5_adapter = None
        self.mt5_uow_factory = None
        self.mt5_market_data = None
        self.mt5_order_validation = None
        self.execution_uow_factory = None
        self.execution_audit_uow_factory = None
        self.execution_safety = None
        self.execution_gateway = None
        self.portfolio_uow_factory = None
        self.portfolio_sync = None
        self.risk_uow_factory = None
        self.risk_engine = None
        self.strategy_uow_factory = None
        self.strategy_runtime = None
        self.backtest_uow_factory = None
        self.backtest_engine = None
        self.paper_uow_factory = None
        self.paper_trading_engine = None
        self.walkforward_uow_factory = None
        self.walkforward_engine = None
        self.ops_uow_factory = None
        self.metrics_collector = None
        self.alerting_service = None
        if self.ite_runtime is not None:
            try:
                self.ite_runtime.stop()
            except Exception as exc:
                logger.warning("ite_runtime_stop_failed", error=str(exc))
            self.ite_runtime = None
            try:
                from app.application.services.institutional_ite_runtime import (
                    set_ite_runtime,
                )

                set_ite_runtime(None)
            except Exception as exc:
                logger.warning("ite_runtime_clear_failed", error=str(exc))
        if self.supabase is not None:
            self.supabase.disconnect()
            self.supabase = None
        if self.redis is not None:
            await self.redis.disconnect()
            self.redis = None
        await self.database.stop()
        logger.info("container_shutdown_complete")

    def require_redis(self) -> RedisClient:
        """Return the Redis client or raise if not connected."""
        if self.redis is None:
            msg = "Redis client is not available"
            raise RuntimeError(msg)
        return self.redis

    def require_supabase(self) -> SupabaseClient:
        """Return the Supabase client or raise if not connected."""
        if self.supabase is None:
            msg = "Supabase client is not available"
            raise RuntimeError(msg)
        return self.supabase


_container: Container | None = None


def get_container() -> Container:
    """Return the process-wide DI container.

    Raises
    ------
    RuntimeError
        If the container has not been initialised.
    """
    if _container is None:
        msg = "DI container has not been initialised"
        raise RuntimeError(msg)
    return _container


def set_container(container: Container) -> None:
    """Register the process-wide DI container (called during lifespan)."""
    global _container
    _container = container
