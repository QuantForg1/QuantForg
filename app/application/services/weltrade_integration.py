"""Weltrade production orchestration — Railway API → Windows MT5 Gateway.

Does not change Strategy / Portfolio / Execution Intelligence.
Broker passwords are forwarded to the gateway for login; optional AES-encrypted
restore profile may be persisted locally (never plain text).
"""

from __future__ import annotations

import asyncio
import contextlib
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, cast
from uuid import UUID

from app.application.services.blocking_io_offload import run_broker_read
from app.domain.entities.mt5 import MT5Connection
from app.domain.interfaces.mt5_client import MT5LoginRequest
from app.infrastructure.brokers.mt5.adapter import MT5Adapter
from app.infrastructure.brokers.mt5.gateway_client import GatewayMT5Client
from core.logging import get_logger

logger = get_logger(__name__)

WELTRADE_BROKER = "weltrade"
WELTRADE_SERVERS = {
    "demo": ("Weltrade-Demo", "Weltrade-MT5"),
    "live": ("Weltrade-Real", "Weltrade-MT5"),
}


def _gateway_mt5_already_connected(health: dict[str, Any]) -> bool:
    """True when gateway /health shows an active MT5 session.

    Supports both nested ``mt5.connected`` (current gateway) and flattened
    top-level ``connected`` / ``session_mode`` (public health probes).
    """
    if bool(health.get("connected")):
        return True
    nested = health.get("mt5")
    if isinstance(nested, dict) and bool(nested.get("connected")):
        return True
    mode = str(health.get("session_mode") or "").strip().lower()
    if mode in {"attached", "connected"}:
        return True
    if isinstance(nested, dict):
        nested_mode = str(nested.get("session_mode") or "").strip().lower()
        if nested_mode in {"attached", "connected"}:
            return True
    return False


@dataclass
class WeltradeIntegrationService:
    """Thin orchestration for the Weltrade-only production connection UX.

    After connect/attach, persists ``MT5Connection`` so Dashboard / Portfolio /
    Execution / Ops share the same live session as ``/broker``.
    """

    adapter: MT5Adapter
    uow_factory: Any = None
    broker_uow_factory: Any = None
    _last_sync_at: str | None = field(default=None, init=False)
    _connect_gate: asyncio.Lock | None = field(default=None, init=False)
    _account_lock: asyncio.Lock | None = field(default=None, init=False)
    _connect_inflight: asyncio.Task[Any] | None = field(default=None, init=False)
    _connect_inflight_key: str | None = field(default=None, init=False)
    _auth_failed: bool = field(default=False, init=False)
    _reconnect_task: asyncio.Task[Any] | None = field(default=None, init=False)

    def _gate(self) -> asyncio.Lock:
        if self._connect_gate is None:
            self._connect_gate = asyncio.Lock()
        return self._connect_gate

    def _operation_lock(self) -> asyncio.Lock:
        """Serialise connect, claim, and account switch. Separate from task dedupe."""
        if self._account_lock is None:
            self._account_lock = asyncio.Lock()
        return self._account_lock

    def profile(self) -> dict[str, Any]:
        return {
            "broker": WELTRADE_BROKER,
            "name": "Weltrade",
            "platform": "MT5",
            "website": "https://www.weltrade.com",
            "servers": {
                "demo": list(WELTRADE_SERVERS["demo"]),
                "live": list(WELTRADE_SERVERS["live"]),
            },
            "gateway_backed": isinstance(self.adapter.client, GatewayMT5Client),
            "execution_enabled": self.adapter.execution_enabled,
            "note": (
                "Browser talks only to Railway. Railway talks to the Windows "
                "MT5 Gateway. Broker passwords stay in gateway memory."
            ),
        }

    def _gateway(self) -> GatewayMT5Client | None:
        client = self.adapter.client
        return client if isinstance(client, GatewayMT5Client) else None

    def _configuration(self) -> dict[str, Any]:
        gw = self._gateway()
        base_url = ""
        token_configured = False
        timeout_seconds: float | None = None
        last_upstream: dict[str, Any] = {}
        if gw is not None:
            base_url = gw.base_url
            token_configured = bool(gw.token)
            timeout_seconds = float(gw.timeout_seconds)
            last_upstream = gw.last_upstream()
        return {
            "gateway_backed": gw is not None,
            "mt5_gateway_base_url": base_url or None,
            "mt5_gateway_base_url_configured": bool(base_url),
            "mt5_gateway_caller_token_configured": token_configured,
            "timeout_seconds": timeout_seconds,
            "last_upstream": last_upstream,
            "execution_enabled": self.adapter.execution_enabled,
        }

    async def health(self, *, user_id: UUID, role: str | None = None) -> dict[str, Any]:
        """Production health probe for tunnel + gateway + MT5 session."""
        cfg = self._configuration()
        gw = self._gateway()
        latency_ms: float | None = None
        tunnel_reachable = False
        gateway_reachable = False
        mt5_attached = False
        version = ""
        server: str | None = None
        account: dict[str, Any] | None = None
        session_mode = "none"
        login_status = "logged_out"
        detail = "ok"
        diagnostic = "ok"
        gateway_payload: dict[str, Any] = {}
        upstream_error: str | None = None

        if gw is None:
            detail = (
                "Railway is not using GatewayMT5Client. "
                "Confirm MT5_GATEWAY_BASE_URL and MT5_GATEWAY_CALLER_TOKEN are set "
                "on the Railway service (absolute HTTPS URL, e.g. "
                "https://xxxx.trycloudflare.com) and redeploy."
            )
            diagnostic = "Gateway not configured"
            return {
                "ok": False,
                "healthy": False,
                "broker": WELTRADE_BROKER,
                "configuration": cfg,
                "gateway_reachable": False,
                "tunnel_reachable": False,
                "mt5_attached": False,
                "latency_ms": None,
                "latency": None,
                "version": None,
                "server": None,
                "account": None,
                "session": {"mode": "none"},
                "detail": detail,
                "upstream_error": detail,
                "last_upstream_error": detail,
                "last_http_status": None,
                "last_body_preview": None,
                "redirects_followed": None,
                "gateway_url": None,
                "cloudflare": {"detected": False, "ray": None, "cache": None},
                "diagnostic": diagnostic,
                "login_status": login_status,
                "gateway_online": False,
                "mt5_connected": False,
                "weltrade_connected": False,
                "execution_enabled": self.adapter.execution_enabled,
                "status": "offline",
                "transport": {},
            }

        try:
            gateway_payload = await run_broker_read(gw.gateway_health)
            tunnel_reachable = True
            gateway_reachable = gateway_payload.get("status") == "ok"
            if not gateway_reachable:
                detail = (
                    f"Gateway /health returned unexpected payload: {gateway_payload}"
                )
                upstream_error = detail
                diagnostic = "Gateway unhealthy"
        except Exception as exc:
            detail = str(exc)
            upstream_error = detail
            diagnostic = str(
                gw.last_upstream().get("diagnostic") or "Gateway unreachable"
            )
            logger.warning(
                "weltrade_gateway_health_failed",
                error=str(exc),
                base_url=gw.base_url,
                last_upstream=gw.last_upstream(),
            )

        if gateway_reachable:
            try:
                snap = await run_broker_read(self.adapter.health)
                latency_ms = snap.latency_ms
                version = snap.version or ""
                server = snap.server or None
                mt5_attached = bool(snap.connected)
                login_status = snap.login_status or (
                    "connected" if mt5_attached else "logged_out"
                )
                session_mode = str(
                    getattr(self.adapter.client, "session_mode", "none") or "none"
                )
                if mt5_attached:
                    info = await run_broker_read(self.adapter.account_info)
                    account = {
                        "login": info.login,
                        "name": info.name,
                        "balance": str(info.balance),
                        "equity": str(info.equity),
                        "margin": str(info.margin),
                        "free_margin": str(info.free_margin),
                        "leverage": info.leverage,
                        "currency": info.currency,
                        "server": info.server,
                    }
                    server = info.server or server
            except Exception as exc:
                detail = f"MT5 session probe failed: {exc}"
                upstream_error = detail
                diagnostic = "MT5 session probe failed"
                logger.warning("weltrade_mt5_probe_failed", error=str(exc))

        if gateway_reachable and mt5_attached:
            ownership_heal = await self.ensure_user_session_bound(
                user_id=user_id, role=role
            )
        else:
            ownership_heal = {
                "attempted": False,
                "adopted": False,
                "reason": "gateway_or_mt5_unavailable",
            }

        cfg = self._configuration()
        transport = gw.diagnostics_probe()
        upstream = gw.last_upstream()
        transport_latency = upstream.get("latency_ms")
        if latency_ms is None and transport_latency is not None:
            latency_ms = float(transport_latency)

        if gateway_reachable and mt5_attached:
            detail = "ok"
            diagnostic = "ok"
            upstream_error = None
        elif gateway_reachable and diagnostic == "ok":
            diagnostic = "Gateway Online"

        gateway_mt5 = gateway_payload.get("mt5")
        mt5_block: dict[str, Any] = gateway_mt5 if isinstance(gateway_mt5, dict) else {}
        # Prefer nested mt5 capabilities; fall back to top-level if present.
        auto_raw = mt5_block.get("mt5_autotrading_enabled")
        if auto_raw is None:
            auto_raw = mt5_block.get("terminal_trade_allowed")
        if auto_raw is None:
            auto_raw = gateway_payload.get("mt5_autotrading_enabled")
        dll_raw = mt5_block.get("dlls_allowed")
        if dll_raw is None:
            dll_raw = mt5_block.get("dll_allowed")
        if dll_raw is None:
            dll_raw = gateway_payload.get("dlls_allowed")
        nested_support = mt5_block.get("capability_support")
        support = (
            nested_support
            if isinstance(nested_support, dict)
            else gateway_payload.get("capability_support")
        )
        if not isinstance(support, dict):
            support = {}

        return {
            "ok": tunnel_reachable,
            "healthy": bool(gateway_reachable),
            "broker": WELTRADE_BROKER,
            "configuration": cfg,
            "gateway_reachable": gateway_reachable,
            "tunnel_reachable": tunnel_reachable,
            "mt5_attached": mt5_attached,
            "latency_ms": latency_ms,
            "latency": latency_ms,
            "version": version or None,
            "server": server,
            "account": account,
            "session": {
                "mode": session_mode,
                "login_status": login_status,
                "server": server,
            },
            "gateway": {
                "status": gateway_payload.get("status"),
                "service": gateway_payload.get("service"),
                "bridge_available": gateway_payload.get("bridge_available"),
                "token_configured": gateway_payload.get("token_configured"),
            },
            # Terminal capability flags — never invented; null when unknown.
            "mt5_autotrading_enabled": (
                bool(auto_raw) if auto_raw is not None else None
            ),
            "dll_allowed": bool(dll_raw) if dll_raw is not None else None,
            "dll_enabled": bool(dll_raw) if dll_raw is not None else None,
            "dlls_allowed": bool(dll_raw) if dll_raw is not None else None,
            "autotrading_support": str(
                support.get("autotrading")
                or ("SUPPORTED" if auto_raw is not None else "NOT_SUPPORTED")
            ),
            "dll_support": str(
                support.get("dll")
                or ("SUPPORTED" if dll_raw is not None else "NOT_SUPPORTED")
            ),
            "capability_note": mt5_block.get("capability_note")
            or gateway_payload.get("capability_note"),
            "transport": transport,
            "detail": detail,
            "upstream_error": upstream_error,
            "last_upstream_error": upstream_error or upstream.get("error"),
            "last_http_status": upstream.get("status_code"),
            "last_body_preview": upstream.get("body_preview"),
            "redirects_followed": upstream.get("redirects_followed"),
            "gateway_url": gw.base_url,
            "cloudflare": {
                "detected": bool(
                    transport.get("cloudflare") or upstream.get("cloudflare")
                ),
                "ray": upstream.get("cloudflare_ray"),
                "cache": upstream.get("cloudflare_cache"),
                "http_version": upstream.get("http_version"),
            },
            "diagnostic": diagnostic,
            "login_status": login_status,
            "gateway_online": gateway_reachable,
            "mt5_connected": mt5_attached,
            "weltrade_connected": bool(gateway_reachable and mt5_attached),
            "execution_enabled": self.adapter.execution_enabled,
            "ownership_heal": ownership_heal,
            "status": (
                "healthy"
                if gateway_reachable and mt5_attached
                else "degraded" if gateway_reachable else "offline"
            ),
        }

    async def dashboard(
        self, *, user_id: UUID, role: str | None = None
    ) -> dict[str, Any]:
        gw = self._gateway()
        if gw is not None:
            await self.ensure_user_session_bound(user_id=user_id, role=role)
        gateway_online = False
        gateway_payload: dict[str, Any] = {}
        if gw is not None:
            try:
                gateway_payload = await run_broker_read(gw.gateway_health)
                gateway_online = gateway_payload.get("status") == "ok"
            except Exception as exc:
                gateway_payload = {"status": "error", "detail": str(exc)}
                logger.warning("weltrade_dashboard_gateway_error", error=str(exc))

        health = await run_broker_read(self.adapter.health)
        mt5_connected = bool(health.connected)
        account: dict[str, Any] | None = None
        positions: list[dict[str, Any]] = []
        orders: list[dict[str, Any]] = []
        history: list[dict[str, Any]] = []
        if mt5_connected:
            try:
                # Broker reads run off the event loop: a hung gateway endpoint
                # must never stall every other API request.
                def _read_book() -> tuple[Any, list[Any], list[Any], list[Any]]:
                    return (
                        self.adapter.account_info(),
                        self.adapter.list_positions(),
                        self.adapter.list_orders(),
                        self.adapter.history_deals(),
                    )

                snap, raw_pos, raw_ord, raw_hist = await run_broker_read(_read_book)
                account = {
                    "login": snap.login,
                    "balance": str(snap.balance),
                    "equity": str(snap.equity),
                    "margin": str(snap.margin),
                    "free_margin": str(snap.free_margin),
                    "margin_level": str(snap.margin_level),
                    "profit": str(snap.profit),
                    "leverage": snap.leverage,
                    "currency": snap.currency,
                    "server": snap.server,
                    "name": snap.name,
                }
                positions = [p.to_dict() for p in raw_pos]
                orders = [o.to_dict() for o in raw_ord]
                history = [d.to_dict() for d in raw_hist]
                self._last_sync_at = datetime.now(UTC).isoformat()
            except Exception as exc:
                account = {"error": str(exc)}
                logger.warning("weltrade_dashboard_sync_error", error=str(exc))

        session_mode = getattr(self.adapter.client, "session_mode", "none")
        diagnostics: dict[str, Any] = {}
        if gw is not None and mt5_connected:
            try:
                diagnostics = gw.diagnostics()
            except Exception as exc:
                diagnostics = {"error": str(exc)}

        upstream = gw.last_upstream() if gw is not None else {}
        transport = gw.diagnostics_probe() if gw is not None else {}
        upstream_error: str | None = None
        diagnostic = "ok"
        if not gateway_online:
            if gw is None:
                upstream_error = (
                    "Railway is not using GatewayMT5Client. "
                    "Confirm MT5_GATEWAY_BASE_URL and MT5_GATEWAY_CALLER_TOKEN."
                )
                diagnostic = "Gateway not configured"
            else:
                upstream_error = str(
                    gateway_payload.get("detail")
                    or upstream.get("error")
                    or "Gateway /health failed"
                )
                diagnostic = str(upstream.get("diagnostic") or "Gateway Offline")
        elif not mt5_connected:
            diagnostic = "Gateway Online"

        return {
            "broker": WELTRADE_BROKER,
            "profile": self.profile(),
            "configuration": self._configuration(),
            "connection": {
                "gateway_online": gateway_online,
                "mt5_connected": mt5_connected,
                "weltrade_connected": mt5_connected and gateway_online,
                "session_mode": session_mode,
                "latency_ms": health.latency_ms,
                "heartbeat_at": health.last_heartbeat_at,
                "login_status": health.login_status,
                "server": health.server or None,
                "broker_version": health.version or None,
                "terminal_build": health.terminal_build,
                "last_sync_at": self._last_sync_at,
            },
            "gateway": gateway_payload,
            "transport": transport,
            "detail": upstream_error or "ok",
            "upstream_error": upstream_error,
            "last_upstream_error": upstream_error or upstream.get("error"),
            "last_http_status": upstream.get("status_code"),
            "last_body_preview": upstream.get("body_preview"),
            "redirects_followed": upstream.get("redirects_followed"),
            "gateway_url": gw.base_url if gw is not None else None,
            "latency": health.latency_ms or upstream.get("latency_ms"),
            "cloudflare": {
                "detected": bool(transport.get("cloudflare")),
                "ray": upstream.get("cloudflare_ray"),
                "cache": upstream.get("cloudflare_cache"),
                "http_version": upstream.get("http_version"),
            },
            "diagnostic": diagnostic,
            "login_status": health.login_status,
            "session": {
                "mode": session_mode,
                "login_status": health.login_status,
                "server": health.server or None,
            },
            "gateway_online": gateway_online,
            "gateway_reachable": gateway_online,
            "mt5_connected": mt5_connected,
            "account": account,
            "positions": {"items": positions, "count": len(positions)},
            "orders": {"items": orders, "count": len(orders)},
            "history": {"items": history, "count": len(history)},
            "diagnostics": diagnostics,
            "execution_enabled": self.adapter.execution_enabled,
            "status": (
                "healthy"
                if gateway_online and mt5_connected
                else "degraded" if gateway_online else "offline"
            ),
        }

    async def bind_user_session(
        self,
        *,
        user_id: UUID,
        login: int | None = None,
        server: str | None = None,
        path: str = "",
        session_ref: str | None = None,
        transfer_authorized: bool = False,
    ) -> str | None:
        """Persist the live adapter session for this user (single source of truth)."""
        if self.uow_factory is None:
            logger.warning("weltrade_bind_skipped", reason="uow_factory_missing")
            return None
        live_ref = (
            (session_ref or "").strip()
            or (getattr(self.adapter, "_live_session_ref", None) or "")
            or (getattr(self.adapter.client, "session_token", "") or "")
        )
        live_ref = live_ref.strip()
        if not live_ref or not getattr(self.adapter.client, "is_connected", False):
            return None

        claimed_login = int(login or 0)
        claimed_server = (server or "").strip()
        live_login = 0
        live_server = ""
        try:
            info = await run_broker_read(self.adapter.account_info)
            live_login = int(getattr(info, "login", 0) or 0)
            live_server = str(getattr(info, "server", "") or "").strip()
        except Exception:
            if live_ref in getattr(self.adapter, "_sessions", {}):
                stored = self.adapter._sessions.get(live_ref)
                if stored is not None:
                    live_login = int(getattr(stored, "login", 0) or 0)
                    live_server = str(getattr(stored, "server", "") or "").strip()
            if live_login <= 1:
                client = self.adapter.client
                live_login = int(getattr(client, "_login", 0) or 0)

        # Live terminal identity is authoritative when known.
        if live_login > 1 and claimed_login > 1 and live_login != claimed_login:
            logger.warning(
                "weltrade_bind_skipped",
                reason="login_mismatch",
                user_id=str(user_id),
                claimed_login=claimed_login,
                live_login=live_login,
            )
            return None

        # Never persist a login the terminal did not report.
        if live_login <= 1 or not (live_server or claimed_server):
            logger.warning(
                "weltrade_bind_skipped",
                reason="unresolved_account_identity",
                user_id=str(user_id),
            )
            return None
        resolved_login = live_login
        resolved_server = live_server or claimed_server

        build: int | None = None
        version = ""
        latency: float | None = None
        with contextlib.suppress(Exception):
            snap = await run_broker_read(self.adapter.health)
            build = snap.terminal_build
            version = snap.version or ""
            latency = snap.latency_ms
        with contextlib.suppress(Exception):
            terminal = await run_broker_read(self.adapter.terminal_info)
            build = build or terminal.build

        connection = MT5Connection.create(
            user_id=user_id,
            login=resolved_login,
            server=resolved_server,
            terminal_path=path,
        )
        connection.mark_connected(
            session_ref=live_ref,
            terminal_build=build,
            terminal_version=version,
            latency_ms=latency,
        )
        async with self.uow_factory() as uow:
            if transfer_authorized:
                finder = getattr(uow.connections, "get_connected_by_login", None)
                foreign = await finder(resolved_login) if callable(finder) else None
                if (
                    foreign is not None
                    and foreign.user_id != user_id
                    and bool(foreign.connected)
                ):
                    foreign.mark_disconnected(error="ownership_transferred")
                    await uow.connections.update(foreign)
            elif await self._foreign_blocks_bind(
                uow, login=resolved_login, user_id=user_id
            ):
                logger.info(
                    "weltrade_bind_skipped",
                    reason="login_owned_by_other_user",
                    user_id=str(user_id),
                )
                return None
            for other in await uow.connections.list_for_user(user_id):
                if (
                    bool(other.connected)
                    and int(other.login or 0) > 1
                    and int(other.login or 0) != resolved_login
                ):
                    other.mark_disconnected(error="superseded_by_verified_account")
                    await uow.connections.update(other)
            await uow.connections.upsert_for_user(connection)
            await uow.commit()
        self._remember_verified_login(resolved_login, resolved_server, live_ref)
        with contextlib.suppress(Exception):
            from app.application.services.institutional_ite_runtime import (
                get_ite_runtime,
            )

            runtime = get_ite_runtime()
            from app.application.services.account_execution_gate import (
                bind_execution_account,
                bound_execution_account,
            )

            _prev_user, prev_login = bound_execution_account()
            if runtime is not None and prev_login > 1 and prev_login != resolved_login:
                runtime._last_cycle = None
            if runtime is not None:
                runtime.user_id = user_id
            bind_execution_account(user_id=user_id, login=resolved_login)
        logger.info(
            "weltrade_session_bound",
            user_id=str(user_id),
            login=resolved_login,
            server=resolved_server,
            session_ref=live_ref[:24],
        )
        return live_ref

    async def unbind_user_session(self, *, user_id: UUID) -> None:
        """Mark the user's DB connection disconnected (does not stop other tenants)."""
        from app.application.services.account_execution_gate import (
            unbind_execution_account,
        )

        if self.uow_factory is None:
            unbind_execution_account(user_id=user_id)
            return
        async with self.uow_factory() as uow:
            connection = await uow.connections.get_active_for_user(user_id)
            if connection is None:
                unbind_execution_account(user_id=user_id)
                return
            session_ref = (connection.session_ref or "").strip()
            live = getattr(self.adapter, "_live_session_ref", None)
            if session_ref and live and session_ref == live:
                self.adapter.shutdown()
            connection.mark_disconnected()
            await uow.connections.update(connection)
            await uow.commit()
        unbind_execution_account(user_id=user_id)

    @staticmethod
    def _role_may_adopt_unbound_gateway(role: str | None) -> bool:
        """Owner/admin may re-claim a live gateway after ephemeral profile loss."""
        return str(role or "").strip().lower() in {"owner", "admin"}

    async def _active_foreign_owner_of_login(
        self, *, login: int, user_id: UUID
    ) -> UUID | None:
        """Return another user_id that currently owns ``login`` live, if any."""
        if self.uow_factory is None or login <= 1:
            return None
        async with self.uow_factory() as uow:
            finder = getattr(uow.connections, "get_connected_by_login", None)
            if callable(finder):
                row = await finder(login)
                if row is not None and row.user_id != user_id and row.connected:
                    owner_id: UUID | None = row.user_id
                    return owner_id
                return None
            # Memory / minimal repos: scan list_for_user is insufficient — walk items.
            items = getattr(uow.connections, "items", None)
            if isinstance(items, dict):
                for conn in items.values():
                    if (
                        int(getattr(conn, "login", 0) or 0) == login
                        and bool(getattr(conn, "connected", False))
                        and getattr(conn, "user_id", None) != user_id
                    ):
                        owner_id = conn.user_id
                        return owner_id
        return None

    def _sync_adapter_live_handle(self, live_ref: str) -> None:
        """Keep adapter session cache aligned with gateway client after adopt."""
        ref = (live_ref or "").strip()
        if not ref:
            return
        self.adapter._live_session_ref = ref
        client = self.adapter.client
        login = int(getattr(client, "_login", 0) or 0)
        server = str(getattr(client, "_server", "") or "")
        sessions = getattr(self.adapter, "_sessions", None)
        if not isinstance(sessions, dict):
            return
        stored = sessions.get(ref)
        stored_login = 0
        if stored is not None:
            stored_login = int(getattr(stored, "login", 0) or 0)
        if stored is not None and stored_login > 1:
            return
        resolved = login if login > 1 else stored_login
        sessions[ref] = MT5LoginRequest(
            login=resolved if resolved > 1 else 0,
            password="",
            server=server or str(getattr(stored, "server", "") or "") or "attached",
            path="",
        )

    def _remember_verified_login(self, login: int, server: str, live_ref: str) -> None:
        """Publish the verified terminal login into the process session cache."""
        client = cast("Any", self.adapter.client)
        if login > 1:
            with contextlib.suppress(Exception):
                client._login = int(login)
        if server:
            with contextlib.suppress(Exception):
                client._server = str(server)
        self._sync_adapter_live_handle(live_ref)

    async def _foreign_blocks_bind(
        self, uow: Any, *, login: int, user_id: UUID
    ) -> bool:
        finder = getattr(uow.connections, "get_connected_by_login", None)
        if not callable(finder):
            return False
        row = await finder(int(login))
        return bool(
            row is not None
            and row.user_id != user_id
            and bool(getattr(row, "connected", False))
        )

    def _read_exposure(self) -> dict[str, Any]:
        """Open positions and pending orders on the terminal. Fail closed."""
        try:
            positions = list(self.adapter.list_positions())
            orders = list(self.adapter.list_orders())
        except Exception as exc:
            raise RuntimeError(
                "EXPOSURE_UNVERIFIED: Open positions could not be read. "
                "The account was not switched."
            ) from exc
        symbols: list[str] = []
        for item in [*positions, *orders]:
            symbol = str(getattr(item, "symbol", "") or "")
            if symbol and symbol not in symbols:
                symbols.append(symbol)
        return {
            "open_positions": len(positions),
            "pending_orders": len(orders),
            "symbols": symbols,
            "requires_confirmation": bool(positions or orders),
        }

    def _secret_store(self) -> Any:
        if self.broker_uow_factory is None:
            return None
        key = str(getattr(self, "_broker_secret_key_override", "") or "")
        if not key:
            with contextlib.suppress(Exception):
                from core.config.settings import get_settings

                key = get_settings().secret_key.get_secret_value()
        if len(key) < 32:
            return None
        from app.application.services.broker_secret_store import BrokerSecretStore

        return BrokerSecretStore(self.broker_uow_factory, secret_key=key)

    def _ensure_process_gateway_handle(self) -> str:
        """Adopt the live Windows session into this Railway worker process.

        Research catalogue uses ``adopt_existing_session``; ownership heal must
        use the same path. ``health()`` can set ``is_connected`` without minting
        a process ``session_token`` — without this, owner adopt never binds.
        """
        client = self.adapter.client
        with contextlib.suppress(Exception):
            self.adapter.health()

        live_ref = (getattr(self.adapter, "_live_session_ref", None) or "").strip()
        if not live_ref:
            live_ref = (getattr(client, "session_token", "") or "").strip()
        if live_ref and getattr(client, "is_connected", False):
            self._sync_adapter_live_handle(live_ref)
            return live_ref

        adopt = getattr(client, "adopt_existing_session", None)
        if callable(adopt):
            try:
                if bool(adopt()):
                    live_ref = (getattr(client, "session_token", "") or "").strip()
                    if live_ref:
                        self._sync_adapter_live_handle(live_ref)
                        return live_ref
            except Exception as exc:
                logger.warning(
                    "weltrade_ensure_adopt_failed",
                    error=str(exc),
                )

        try:
            live_ref = (self.adapter.attach(path="") or "").strip()
        except Exception as exc:
            logger.warning(
                "weltrade_ensure_attach_failed",
                error=str(exc),
            )
            return ""
        if live_ref:
            self._sync_adapter_live_handle(live_ref)
        return live_ref

    async def _adopt_live_gateway_for_privileged_user(
        self, *, user_id: UUID, role: str | None
    ) -> dict[str, Any]:
        """Bind owner/admin to the live gateway when DB ownership was lost.

        Railway ephemeral disks drop ``broker_runtime_profile.json`` on redeploy
        while the Windows MT5 session remains attached. Research/catalogue can
        still see LIVE_BROKER, but /trading/session and /portfolio report
        Disconnected. Privileged adopt restores ownership without a password
        when the gateway already holds the session — never for unbound traders,
        never when another user already owns that login.

        Returns a non-secret diagnostic dict for /weltrade/health.
        """
        diag: dict[str, Any] = {
            "attempted": True,
            "adopted": False,
            "role_allowed": self._role_may_adopt_unbound_gateway(role),
            "reason": None,
            "has_live_ref": False,
            "client_connected": False,
            "live_login_known": False,
        }
        if not diag["role_allowed"]:
            diag["reason"] = "role_not_privileged"
            return diag
        if self.uow_factory is None:
            diag["reason"] = "uow_factory_missing"
            return diag
        live_ref = await run_broker_read(self._ensure_process_gateway_handle)
        client = self.adapter.client
        diag["has_live_ref"] = bool(live_ref)
        diag["client_connected"] = bool(getattr(client, "is_connected", False))
        if not live_ref or not diag["client_connected"]:
            diag["reason"] = "gateway_handle_unavailable"
            return diag
        live_login = 0
        live_server = ""
        info = None
        try:
            info = await run_broker_read(self.adapter.account_info)
            live_login = int(getattr(info, "login", 0) or 0)
            live_server = str(getattr(info, "server", "") or "").strip()
        except Exception:
            live_login = int(getattr(client, "_login", 0) or 0)
            live_server = str(getattr(client, "_server", "") or "").strip()
        diag["live_login_known"] = live_login > 1 and bool(live_server)
        if live_login <= 1 or not live_server:
            diag["reason"] = "unresolved_live_identity"
            return diag
        from app.application.services.broker_ownership_restore import (
            login_registered_to_user,
        )

        if not await asyncio.to_thread(login_registered_to_user, user_id, live_login):
            # Never adopt (or clear another user's claim on) a login that is
            # not one of this operator's own broker accounts (17 Nov incident).
            diag["reason"] = "login_not_registered_to_user"
            logger.warning(
                "weltrade_adopt_refused",
                reason="login_not_registered_to_user",
                user_id=str(user_id),
            )
            return diag
        foreign = await self._active_foreign_owner_of_login(
            login=live_login, user_id=user_id
        )
        if foreign is not None and self._role_may_adopt_unbound_gateway(role):
            # Stale connected row from another identity (common after auth
            # remaps / multi-worker redeploy). Gateway is_live_session() treats
            # ANY non-empty ref as live for remap — compare the process live
            # handle exactly so stale foreign claims can be cleared.
            live_handle = (
                getattr(self.adapter, "_live_session_ref", None) or ""
            ).strip() or (getattr(client, "session_token", "") or "").strip()
            async with self.uow_factory() as uow:
                finder = getattr(uow.connections, "get_connected_by_login", None)
                row = await finder(live_login) if callable(finder) else None
                if row is not None and row.user_id == foreign:
                    ref = (row.session_ref or "").strip()
                    if not ref or ref != live_handle:
                        row.mark_disconnected()
                        await uow.connections.update(row)
                        await uow.commit()
                        logger.info(
                            "weltrade_stale_foreign_claim_cleared",
                            other_user_id=str(foreign),
                            live_login=live_login,
                            by_user_id=str(user_id),
                        )
                        foreign = None
        if foreign is not None:
            diag["reason"] = "login_owned_by_other_user"
            logger.info(
                "weltrade_ensure_skipped",
                reason="login_owned_by_other_user",
                user_id=str(user_id),
                other_user_id=str(foreign),
                live_login=live_login,
            )
            return diag
        # Drop stale connected rows for this user on a different login so
        # get_active_for_user cannot keep returning the mismatched claim.
        async with self.uow_factory() as uow:
            for conn in await uow.connections.list_for_user(user_id):
                if (
                    bool(conn.connected)
                    and int(conn.login or 0) > 1
                    and int(conn.login or 0) != live_login
                ):
                    conn.mark_disconnected()
                    await uow.connections.update(conn)
            await uow.commit()
        bound = await self.bind_user_session(
            user_id=user_id,
            login=live_login,
            server=live_server,
            path="",
            session_ref=live_ref,
        )
        if not bound:
            diag["reason"] = "bind_user_session_failed"
            return diag
        self._persist_broker_runtime_profile(
            login=live_login,
            server=live_server,
            path="",
            password="",
            user_id=user_id,
        )
        mode = str(getattr(info, "trade_mode", "") or "") if info is not None else ""
        allowed = getattr(info, "trade_allowed", None) if info is not None else None
        await self._persist_selected_account(
            user_id=user_id,
            login=live_login,
            server=live_server,
            account_type=self._environment_name(mode, live_server, ""),
            currency=(
                str(getattr(info, "currency", "") or "") if info is not None else ""
            ),
            account_mode=mode,
            trade_allowed=None if allowed is None else bool(allowed),
            password="",
        )
        diag["adopted"] = True
        diag["reason"] = "ok"
        logger.info(
            "weltrade_owner_adopted_live_gateway",
            user_id=str(user_id),
            login=live_login,
            server=live_server,
            role=str(role or ""),
        )
        return diag

    async def ensure_user_session_bound(
        self, *, user_id: UUID, role: str | None = None
    ) -> dict[str, Any]:
        """Heal owned session after redeploy — never steal another user's terminal.

        After a Railway redeploy the Windows terminal can still be logged in while
        this process has no ``_live_session_ref``. Probe/attach first, then re-bind
        ONLY when the calling user already owns the live login.

        Owner/admin may also adopt when DB ownership + ephemeral profile were
        lost but the gateway session is still attached (see
        ``_adopt_live_gateway_for_privileged_user``).

        Returns a non-secret diagnostic dict.
        """
        diag: dict[str, Any] = {
            "attempted": True,
            "adopted": False,
            "reason": None,
            "had_existing": False,
        }
        if self.uow_factory is None:
            diag["reason"] = "uow_factory_missing"
            return diag

        live_ref = await run_broker_read(self._ensure_process_gateway_handle)
        if not live_ref:
            diag["reason"] = "gateway_handle_unavailable"
            return diag
        client = self.adapter.client
        if not getattr(client, "is_connected", False):
            diag["reason"] = "client_not_connected"
            return diag

        async with self.uow_factory() as uow:
            existing = await uow.connections.get_active_for_user(user_id)
        if existing is None:
            adopt_diag = await self._adopt_live_gateway_for_privileged_user(
                user_id=user_id, role=role
            )
            diag.update(adopt_diag)
            if not adopt_diag.get("adopted"):
                # Health/dashboard must not bind unbound traders to the shared terminal.
                logger.info(
                    "weltrade_ensure_skipped",
                    reason=str(adopt_diag.get("reason") or "no_owned_connection"),
                    user_id=str(user_id),
                )
                return diag
            async with self.uow_factory() as uow:
                existing = await uow.connections.get_active_for_user(user_id)
            if existing is None:
                diag["reason"] = "adopt_persisted_but_unreadable"
                diag["adopted"] = False
                return diag
            diag["reason"] = "ok"
            return diag

        diag["had_existing"] = True
        live_login = 0
        live_server = ""
        try:
            info = await run_broker_read(self.adapter.account_info)
            live_login = int(getattr(info, "login", 0) or 0)
            live_server = str(getattr(info, "server", "") or "").strip()
        except Exception:
            live_login = int(getattr(client, "_login", 0) or 0)
        owned_login = int(existing.login or 0)
        if live_login > 1 and owned_login > 1 and live_login != owned_login:
            # Stale ownership row (often still marked connected after redeploy)
            # with a different login must not block owner reclaim of the live
            # attached gateway. Never steals when another user owns live login.
            if self._role_may_adopt_unbound_gateway(role):
                adopt_diag = await self._adopt_live_gateway_for_privileged_user(
                    user_id=user_id, role=role
                )
                diag.update(adopt_diag)
                if adopt_diag.get("adopted"):
                    diag["reason"] = "reclaimed_from_stale_login"
                else:
                    diag["reason"] = str(
                        adopt_diag.get("reason") or "stale_login_reclaim_failed"
                    )
                return diag
            diag["reason"] = "login_mismatch"
            logger.warning(
                "weltrade_ensure_skipped",
                reason="login_mismatch",
                user_id=str(user_id),
                owned_login=owned_login,
                live_login=live_login,
                existing_connected=bool(existing.connected),
            )
            return diag

        if (
            existing.connected
            and (existing.session_ref or "").strip() == live_ref
            and self.adapter.is_live_session(live_ref)
            and (live_login <= 1 or live_login == owned_login)
        ):
            diag["adopted"] = True
            diag["reason"] = "already_bound"
            return diag

        bound = await self.bind_user_session(
            user_id=user_id,
            login=owned_login if owned_login > 1 else None,
            server=live_server or str(existing.server or ""),
            path=str(existing.terminal_path or ""),
            session_ref=live_ref,
        )
        diag["adopted"] = bool(bound)
        diag["reason"] = "ok" if bound else "bind_user_session_failed"
        return diag

    @staticmethod
    def _environment_name(mode: str, server: str, requested: str) -> str:
        """Prefer MT5 account metadata; never invent LIVE from a missing DEMO token."""
        label = str(mode or "").strip().lower()
        if label in {"real", "live"}:
            return "live"
        if label in {"demo", "contest"}:
            return "demo"
        asked = str(requested or "").strip().lower()
        if asked in {"live", "demo"}:
            return asked
        low = str(server or "").lower()
        if any(tok in low for tok in ("demo", "trial")):
            return "demo"
        if any(tok in low for tok in ("real", "live")):
            return "live"
        # Ambiguous server without trade_mode — stay with explicit request only.
        return asked if asked in {"live", "demo"} else "demo"

    @staticmethod
    def _reject_account_mode(mode: str, account_type: str) -> None:
        label = str(mode or "").strip().lower()
        if label in {"real", "live"} and account_type == "demo":
            raise RuntimeError(
                "ACCOUNT_MODE_MISMATCH_LIVE: The terminal account is live. "
                "Choose Live, not Demo."
            )
        # Live chosen but MT5 says demo: no real money at stake, so the
        # MT5-verified environment (demo) is used instead of refusing.

    async def _persist_selected_account(
        self,
        *,
        user_id: UUID,
        login: int,
        server: str,
        account_type: str,
        currency: str,
        account_mode: str,
        trade_allowed: bool | None,
        password: str,
    ) -> None:
        store = self._secret_store()
        if store is None:
            return
        await store.save_selection(
            user_id=user_id,
            login=int(login),
            server=server,
            environment=self._environment_name(account_mode, server, account_type),
            currency=currency,
            account_mode=account_mode,
            trade_allowed=trade_allowed,
            password=password,
        )

    async def claim_live_session(
        self, *, user_id: UUID, role: str | None
    ) -> dict[str, Any]:
        """Bind the signed-in owner to the verified terminal. Not a status paint."""
        async with self._operation_lock():
            diag = await self.ensure_user_session_bound(user_id=user_id, role=role)
        if not diag.get("adopted"):
            reason = str(diag.get("reason") or "claim_failed")
            raise RuntimeError(f"OWNERSHIP_CLAIM_FAILED:{reason}")
        from app.domain.trading.trading_context import (
            mask_broker_login,
            mask_broker_server,
        )

        info = None
        with contextlib.suppress(Exception):
            info = await run_broker_read(self.adapter.account_info)
        mode = str(getattr(info, "trade_mode", "") or "") if info is not None else ""
        server = str(getattr(info, "server", "") or "") if info is not None else ""
        login_value = getattr(info, "login", None) if info is not None else None
        allowed = getattr(info, "trade_allowed", None) if info is not None else None
        return {
            "ok": True,
            "owned": True,
            "ownership": "owned",
            "broker": "Connected",
            "server": mask_broker_server(server),
            "account": mask_broker_login(login_value),
            "currency": str(getattr(info, "currency", "") or "") if info else "",
            "account_mode": mode,
            "equity": str(getattr(info, "equity", "") or "") if info else "",
            "trade_allowed": allowed,
            "ownership_block_reason": None,
        }

    async def exposure_for_user(
        self, *, user_id: UUID, role: str | None
    ) -> dict[str, Any]:
        """Position and pending-order counts before an account switch."""
        from app.application.services.account_execution_gate import (
            bound_execution_account,
        )

        bound_user, _bound_login = bound_execution_account()
        privileged = self._role_may_adopt_unbound_gateway(role)
        if bound_user is not None and bound_user != user_id and not privileged:
            raise RuntimeError("OWNERSHIP_CLAIM_FAILED:login_owned_by_other_user")
        if not getattr(self.adapter.client, "is_connected", False):
            return {
                "open_positions": 0,
                "pending_orders": 0,
                "symbols": [],
                "requires_confirmation": False,
                "readable": True,
            }
        snap = await run_broker_read(self._read_exposure)
        snap["readable"] = True
        return snap

    async def register_customer_account(
        self,
        *,
        user_id: UUID,
        login: int,
        password: str,
        server: str,
        account_type: str,
        broker_slug: str,
        auto_start: bool | None = None,
    ) -> dict[str, Any]:
        """Save a customer's MT5 account for a dedicated worker terminal.

        Never logs the shared platform terminal in or out. The password is
        encrypted at rest (AES-GCM) and only a worker assigned to this exact
        account can unseal it.
        """
        from app.domain.broker_connectivity.mt5_ecosystem import (
            match_broker_for_server,
        )

        env = (account_type or "").strip().lower()
        if env not in {"demo", "live"}:
            raise ValueError("account_type must be demo or live")
        if int(login) <= 1:
            raise ValueError("login must be a positive integer")
        server_name = (server or "").strip()
        if not server_name or server_name.lower() in {"auto", "auto detect"}:
            raise ValueError(
                "Exact MT5 server is required. Copy it from your broker portal."
            )
        if not password:
            raise ValueError("Enter the MT5 master (trading) password.")
        matched = match_broker_for_server(server_name)
        slug = (broker_slug or "").strip().lower().replace("_", "-")
        if matched is None or (slug and matched.slug != slug):
            raise ValueError(
                f"Server '{server_name}' does not belong to the selected broker."
            )
        from app.domain.broker_connectivity.mt5_server_catalogue import (
            canonical_server_name,
        )

        # Same server typed with other case or spaces -> the known spelling.
        server_name = canonical_server_name(matched.slug, server_name)
        from app.application.services.broker_ownership_restore import (
            login_registered_to_another_user,
        )

        if await asyncio.to_thread(
            login_registered_to_another_user, user_id, int(login), server_name
        ):
            raise ValueError(
                "This MT5 account is already registered on QuantForg. "
                "Contact support if it is yours."
            )
        store = self._secret_store()
        if store is None:
            raise RuntimeError("Credential storage is unavailable")
        ok = await store.save_selection(
            user_id=user_id,
            login=int(login),
            server=server_name,
            environment=env,
            password=password,
            broker_slug=matched.slug,
            broker_name=matched.name,
            pending_terminal=True,
            auto_start="" if auto_start is None else env if auto_start else "off",
        )
        if not ok:
            raise RuntimeError("Could not save the broker account")
        logger.info(
            "customer_account_registered",
            user_id=str(user_id),
            broker=matched.slug,
            environment=env,
        )
        return {
            "ok": True,
            "state": "QUEUED_FOR_TERMINAL",
            "broker": matched.slug,
            "environment": env.upper(),
            "verification": "verifying",
            "message": (
                f"Checking your account with {matched.name}. MT5 confirms the "
                "login or rejects it in a moment."
            ),
        }

    async def disconnect_customer_account(self, *, user_id: UUID) -> dict[str, Any]:
        """Revoke the customer's saved broker account. Never touches the gateway."""
        store = self._secret_store()
        if store is None:
            raise RuntimeError("Credential storage is unavailable")
        ok = await store.clear_selection(user_id=user_id)
        if not ok:
            raise RuntimeError("Could not disconnect the broker account")
        logger.info("customer_account_disconnected", user_id=str(user_id))
        return {
            "ok": True,
            "state": "DISCONNECTED",
            "message": "Broker account disconnected from QuantForg.",
        }

    async def reconnect_customer_account(self, *, user_id: UUID) -> dict[str, Any]:
        """Re-queue the customer's saved account for a worker terminal.

        Never logs the shared platform terminal in. If no encrypted password
        remains on file, the client must submit Connect with a password.
        """
        store = self._secret_store()
        if store is None:
            raise RuntimeError("Credential storage is unavailable")
        result = await store.requeue_selection(user_id=user_id)
        if result is None:
            raise ValueError(
                "No broker account is saved. Connect an MT5 account first."
            )
        if result.get("ok") is False:
            raise ValueError(str(result.get("message") or "Reconnect failed"))
        logger.info("customer_account_requeued", user_id=str(user_id))
        return dict(result)

    async def connect(
        self,
        *,
        user_id: UUID,
        login: int,
        password: str,
        server: str,
        account_type: str = "live",
        broker_slug: str = "",
        prefer_attach: bool = True,
        path: str = "",
        confirm_leave_exposure: bool = False,
    ) -> dict[str, Any]:
        account_type = (account_type or "live").strip().lower()
        if account_type not in {"demo", "live"}:
            raise ValueError("account_type must be demo or live")
        if login <= 0:
            raise ValueError("login must be a positive integer")
        requested_broker = (broker_slug or "").strip().lower().replace("_", "-")
        server_name = (server or "").strip()
        if not server_name or server_name.lower() in {"auto", "auto detect"}:
            # Auto server is Weltrade-only legacy behavior — never invent for others.
            if requested_broker and requested_broker != "weltrade":
                raise ValueError(
                    "Exact MT5 server is required for this broker. "
                    "Copy it from your broker portal or terminal — do not guess."
                )
            server_name = WELTRADE_SERVERS[account_type][0]
            requested_broker = requested_broker or "weltrade"

        from app.domain.broker_connectivity.mt5_ecosystem import match_broker_for_server

        matched = match_broker_for_server(server_name)
        if requested_broker:
            if matched is None or matched.slug != requested_broker:
                raise ValueError(
                    f"Server '{server_name}' does not belong to broker "
                    f"'{requested_broker}'. Never borrow another broker's server."
                )
        elif matched is not None:
            requested_broker = matched.slug

        # Idempotent: concurrent Connect clicks share one in-flight attempt.
        key = f"{int(login)}:{server_name}:{account_type}:{requested_broker}"
        task: asyncio.Task[Any]
        async with self._gate():
            if (
                self._connect_inflight is not None
                and not self._connect_inflight.done()
                and self._connect_inflight_key == key
            ):
                logger.info(
                    "broker_connection_deduped",
                    login=login,
                    server=server_name,
                    correlation_id=key,
                )
                task = self._connect_inflight
            else:
                task = asyncio.create_task(
                    self._connect_unlocked(
                        user_id=user_id,
                        login=login,
                        password=password,
                        server_name=server_name,
                        account_type=account_type,
                        broker_slug=requested_broker or "weltrade",
                        prefer_attach=prefer_attach,
                        path=path,
                        correlation_id=key,
                        confirm_leave_exposure=confirm_leave_exposure,
                    ),
                    name=f"mt5-connect-{login}",
                )
                self._connect_inflight = task
                self._connect_inflight_key = key
        try:
            result: dict[str, Any] = await task
            return result
        finally:
            async with self._gate():
                if self._connect_inflight is task and task.done():
                    self._connect_inflight = None
                    self._connect_inflight_key = None

    async def _connect_unlocked(
        self,
        *,
        user_id: UUID,
        login: int,
        password: str,
        server_name: str,
        account_type: str,
        broker_slug: str,
        prefer_attach: bool,
        path: str,
        correlation_id: str,
        confirm_leave_exposure: bool = False,
    ) -> dict[str, Any]:
        async with self._operation_lock():
            return await self._connect_holding_lock(
                user_id=user_id,
                login=login,
                password=password,
                server_name=server_name,
                account_type=account_type,
                broker_slug=broker_slug,
                prefer_attach=prefer_attach,
                path=path,
                correlation_id=correlation_id,
                confirm_leave_exposure=confirm_leave_exposure,
            )

    async def _connect_holding_lock(
        self,
        *,
        user_id: UUID,
        login: int,
        password: str,
        server_name: str,
        account_type: str,
        broker_slug: str = "weltrade",
        prefer_attach: bool,
        path: str,
        correlation_id: str,
        confirm_leave_exposure: bool = False,
    ) -> dict[str, Any]:
        t0 = datetime.now(UTC)
        logger.info(
            "broker_connection_started",
            login=login,
            server=server_name,
            account_type=account_type,
            prefer_attach=prefer_attach,
            password_provided=bool(password),
            gateway_backed=self._gateway() is not None,
            correlation_id=correlation_id,
            state="CONNECTING",
        )

        steps: list[dict[str, Any]] = []
        authenticated_with_password = False
        verified_mode = ""
        verified_currency = ""
        verified_equity = ""
        verified_trade_allowed: bool | None = None
        gw = self._gateway()
        if gw is None:
            logger.warning(
                "gateway_unavailable",
                reason="gateway_not_configured",
                correlation_id=correlation_id,
                state="GATEWAY_UNAVAILABLE",
            )
            raise RuntimeError(
                "Windows MT5 Gateway is not configured on Railway. "
                "Set MT5_GATEWAY_BASE_URL and MT5_GATEWAY_CALLER_TOKEN "
                "(must match Windows MT5_GATEWAY_TOKEN)."
            )

        try:
            health = await run_broker_read(gw.gateway_health)
            ok = health.get("status") == "ok"
            if not ok:
                raise RuntimeError(
                    f"Gateway /health unexpected payload at {gw.base_url}: {health}"
                )
            steps.append(
                {
                    "step": "gateway_check",
                    "ok": True,
                    "detail": f"Gateway reachable ({gw.base_url})",
                }
            )
        except Exception as exc:
            upstream = gw.last_upstream()
            detail = str(exc)
            steps.append(
                {
                    "step": "gateway_check",
                    "ok": False,
                    "detail": detail,
                    "upstream": upstream,
                }
            )
            logger.exception(
                "gateway_unavailable",
                error=detail,
                base_url=gw.base_url,
                last_upstream=upstream,
                correlation_id=correlation_id,
                state="GATEWAY_UNAVAILABLE",
            )
            raise RuntimeError(
                f"MT5 gateway unavailable at {gw.base_url}: {detail}"
            ) from exc

        attached = False
        session_ref = ""
        already_connected = _gateway_mt5_already_connected(health)

        # Gateway already has a live MT5 session: adopt it and never re-login.
        if already_connected:
            try:
                session_ref = await run_broker_read(self.adapter.attach, path=path)
                attached = True
                steps.append(
                    {
                        "step": "reuse_session",
                        "ok": True,
                        "detail": (
                            "Reused attached MT5 gateway session (skipped broker login)"
                        ),
                        "session_ref": session_ref,
                    }
                )
                logger.info(
                    "weltrade_connect_reused_attached_session",
                    login=login,
                    server=server_name,
                    gateway_health_connected=True,
                    correlation_id=correlation_id,
                )
            except Exception as exc:
                steps.append(
                    {
                        "step": "reuse_session",
                        "ok": False,
                        "detail": str(exc),
                    }
                )
                logger.exception(
                    "weltrade_reuse_attached_session_failed",
                    login=login,
                    server=server_name,
                    error=str(exc),
                    correlation_id=correlation_id,
                )
                detail = str(exc)
                if "Invalid Gateway Token" in detail or "HTTP 401" in detail:
                    raise RuntimeError(
                        "Gateway MT5 session is attached, but Railway auth to the "
                        "gateway failed (HTTP 401 Invalid Gateway Token). "
                        "Set MT5_GATEWAY_CALLER_TOKEN on Railway to the same value "
                        "as Windows MT5_GATEWAY_TOKEN, then redeploy. "
                        f"Upstream: {detail}"
                    ) from exc
                raise RuntimeError(
                    "Gateway reports an attached MT5 session, but Railway "
                    f"could not adopt it: {detail}"
                ) from exc

        elif prefer_attach:
            try:
                session_ref = await run_broker_read(self.adapter.attach, path=path)
                attached = True
                steps.append(
                    {
                        "step": "attach",
                        "ok": True,
                        "detail": "Attached to existing MT5 session",
                        "session_ref": session_ref,
                    }
                )
                logger.info(
                    "weltrade_connect_attached",
                    login=login,
                    server=server_name,
                    correlation_id=correlation_id,
                )
            except Exception as exc:
                steps.append({"step": "attach", "ok": False, "detail": str(exc)})
                logger.exception(
                    "weltrade_attach_unavailable",
                    error=str(exc),
                    login=login,
                    server=server_name,
                    correlation_id=correlation_id,
                )

        if attached:
            live_login = 0
            live_server = ""
            info = None
            try:
                info = await run_broker_read(self.adapter.account_info)
                live_login = int(getattr(info, "login", 0) or 0)
                live_server = str(getattr(info, "server", "") or "").strip()
            except Exception:
                live_login = int(getattr(self.adapter.client, "_login", 0) or 0)
            if live_login > 1 and live_login != int(login):
                if password:
                    exposure = await run_broker_read(self._read_exposure)
                    if exposure["requires_confirmation"] and not confirm_leave_exposure:
                        raise RuntimeError(
                            "OPEN_EXPOSURE: This account has "
                            f"{exposure['open_positions']} open position(s) and "
                            f"{exposure['pending_orders']} pending order(s)"
                            + (
                                f" on {', '.join(exposure['symbols'])}"
                                if exposure["symbols"]
                                else ""
                            )
                            + ". They stay at the broker and this terminal will "
                            "not manage them after the switch. Confirm to leave "
                            "them, or stay on this account."
                        )
                    from app.application.services.account_execution_gate import (
                        begin_account_switch,
                    )

                    begin_account_switch()
                    logger.info(
                        "weltrade_attach_login_mismatch_forcing_auth",
                        claimed_login=login,
                        live_login=live_login,
                        correlation_id=correlation_id,
                    )
                    steps.append(
                        {
                            "step": "reuse_session",
                            "ok": False,
                            "detail": (
                                "Attached session belongs to a different account; "
                                "authenticating requested login"
                            ),
                        }
                    )
                    with contextlib.suppress(Exception):
                        self.adapter.shutdown()
                    attached = False
                    session_ref = ""
                else:
                    raise RuntimeError(
                        "ACCOUNT_SESSION_MISMATCH: The gateway MT5 session belongs "
                        "to a different account. Disconnect it first, or provide "
                        "your password to switch to your own login."
                    )
            elif live_login > 1:
                if live_server:
                    server_name = live_server
                if info is not None:
                    verified_mode = str(getattr(info, "trade_mode", "") or "")
                    verified_currency = str(getattr(info, "currency", "") or "")
                    verified_equity = str(getattr(info, "equity", "") or "")
                    allowed = getattr(info, "trade_allowed", None)
                    verified_trade_allowed = None if allowed is None else bool(allowed)
                steps.append(
                    {
                        "step": "verify_live_login",
                        "ok": True,
                        "detail": (
                            f"Live login matches requested account ({live_login})"
                        ),
                    }
                )
            else:
                # Attach succeeded without a terminal login. Do not bind the
                # requested login on that hollow session.
                logger.info(
                    "weltrade_attach_unverified",
                    claimed_login=login,
                    correlation_id=correlation_id,
                )
                steps.append(
                    {
                        "step": "attach",
                        "ok": False,
                        "detail": "Attached session did not report a verified login",
                    }
                )
                with contextlib.suppress(Exception):
                    self.adapter.shutdown()
                attached = False
                session_ref = ""

        if not attached:
            if not password:
                raise RuntimeError(
                    "No active MT5 session to attach and password was empty. "
                    "Log into Weltrade in MetaTrader, or provide password."
                )
            logger.info(
                "broker_connection_validating",
                login=login,
                server=server_name,
                correlation_id=correlation_id,
                state="VALIDATING",
            )
            request = MT5LoginRequest(
                login=login,
                password=password,
                server=server_name,
                path=path,
            )
            if not self.adapter.initialize(path=path):
                raise RuntimeError("Gateway initialize failed")
            try:
                session_ref = self.adapter.login(request)
            except Exception as exc:
                self._auth_failed = True
                logger.exception(
                    "broker_auth_failed",
                    login=login,
                    server=server_name,
                    error=str(exc),
                    last_upstream=(
                        gw.last_upstream() if hasattr(gw, "last_upstream") else None
                    ),
                    correlation_id=correlation_id,
                    state="AUTH_FAILED",
                )
                raise RuntimeError(f"Weltrade authentication failed: {exc}") from exc
            self._auth_failed = False
            authenticated_with_password = True
            with contextlib.suppress(Exception):
                authed = await run_broker_read(self.adapter.account_info)
                verified_mode = str(getattr(authed, "trade_mode", "") or "")
                verified_currency = str(getattr(authed, "currency", "") or "")
                verified_equity = str(getattr(authed, "equity", "") or "")
                allowed = getattr(authed, "trade_allowed", None)
                verified_trade_allowed = None if allowed is None else bool(allowed)
                if getattr(authed, "server", None):
                    server_name = str(authed.server).strip() or server_name
            steps.append(
                {
                    "step": "connect",
                    "ok": True,
                    "detail": "Authenticated via gateway",
                    "session_ref": session_ref,
                }
            )
            # Password falls out of scope — adapter stores redacted copy for GW.
            del request

        self._reject_account_mode(verified_mode, account_type)
        resolved_env = self._environment_name(verified_mode, server_name, account_type)
        from app.domain.broker_connectivity.mt5_ecosystem import match_broker_for_server

        matched_after = match_broker_for_server(server_name)
        if (
            broker_slug
            and matched_after is not None
            and matched_after.slug != broker_slug
        ):
            raise RuntimeError(
                "SERVER_BROKER_MISMATCH: Authenticated server does not belong "
                f"to broker '{broker_slug}'."
            )
        bound = await self.bind_user_session(
            user_id=user_id,
            login=login,
            server=server_name,
            path=path,
            session_ref=session_ref,
            transfer_authorized=authenticated_with_password,
        )
        if not bound:
            raise RuntimeError(
                "ACCOUNT_SESSION_MISMATCH: Could not bind your owned broker session "
                "to the live MT5 terminal. Disconnect and verify with your own login."
            )
        self._persist_broker_runtime_profile(
            login=login,
            server=server_name,
            path=path,
            password=password,
            user_id=user_id,
        )
        await self._persist_selected_account(
            user_id=user_id,
            login=int(login),
            server=server_name,
            account_type=resolved_env,
            currency=verified_currency,
            account_mode=verified_mode,
            trade_allowed=verified_trade_allowed,
            password=password if authenticated_with_password else "",
        )
        # Persist honest catalogue evidence — never fabricates success without auth.
        try:
            from app.domain.broker_connectivity.broker_verification_evidence import (
                record_verification_success,
            )

            balance_f = None
            equity_f = None
            with contextlib.suppress(Exception):
                balance_f = float(verified_equity) if verified_equity else None
                equity_f = balance_f
            record_verification_success(
                broker_slug=broker_slug or "weltrade",
                server=server_name,
                environment=resolved_env,
                login=int(login),
                trade_allowed=(
                    bool(verified_trade_allowed)
                    if verified_trade_allowed is not None
                    else True
                ),
                market_data_ok=True,
                balance=balance_f,
                equity=equity_f,
                currency=verified_currency,
                source="customer_mt5_gateway_connect",
            )
        except Exception as exc:
            logger.info(
                "broker_verification_evidence_skip",
                error_type=type(exc).__name__,
            )
        from app.application.services.account_execution_gate import (
            finish_account_switch,
        )

        finish_account_switch()
        sync = await self.dashboard(user_id=user_id)
        steps.append({"step": "sync", "ok": True, "detail": "Account synchronized"})
        latency_ms = round((datetime.now(UTC) - t0).total_seconds() * 1000.0, 1)
        logger.info(
            "broker_connected",
            login=login,
            server=server_name,
            broker_slug=broker_slug or "weltrade",
            account_environment=resolved_env,
            mt5_connected=sync["connection"]["mt5_connected"],
            correlation_id=correlation_id,
            state="CONNECTED",
            latency_ms=latency_ms,
        )
        return {
            "ok": True,
            "broker": broker_slug or WELTRADE_BROKER,
            "broker_slug": broker_slug or "weltrade",
            "server": server_name,
            "account_type": resolved_env,
            "steps": steps,
            "dashboard": sync,
            "account": sync.get("account"),
            "session": {
                "mode": sync["connection"].get("session_mode"),
                "server": sync["connection"].get("server"),
            },
            "status": sync.get("status"),
            "state": "CONNECTED",
            "trading_eligibility": "unchanged",
            "live_submit_enabled": False,
            "orders_submitted": False,
            "verified": {
                "currency": verified_currency,
                "account_mode": verified_mode,
                "environment": resolved_env,
                "equity": verified_equity,
                "trade_allowed": verified_trade_allowed,
            },
        }

    def _persist_broker_runtime_profile(
        self,
        *,
        login: int,
        server: str,
        path: str = "",
        password: str = "",
        user_id: UUID | None = None,
    ) -> None:
        """Persist broker/server/login/terminal_path; encrypt password if present."""
        try:
            from app.domain.institutional_trading.ai_scalping import (
                broker_profile_store as _bps,
            )
            from core.config.settings import get_settings

            secret: str | None = None
            if password:
                secret = get_settings().secret_key.get_secret_value()
            _bps.get_broker_profile_store().save(
                broker=WELTRADE_BROKER,
                server=server,
                login=int(login),
                terminal_path=path or "",
                password_plaintext=password or None,
                secret_key=secret,
                user_id=str(user_id) if user_id else None,
            )
        except Exception:
            logger.exception("broker_runtime_profile_persist_failed")

    def load_persisted_broker_profile(self) -> dict[str, Any] | None:
        """Public restore payload (no ciphertext)."""
        try:
            from app.domain.institutional_trading.ai_scalping import (
                broker_profile_store as _bps,
            )

            profile = _bps.get_broker_profile_store().load()
            return profile.to_public_dict() if profile else None
        except Exception:
            logger.exception("broker_runtime_profile_public_load_failed")
            return None

    async def restore_from_persisted_profile(
        self, *, user_id: UUID, account_type: str = "demo"
    ) -> dict[str, Any] | None:
        """Auto-restore broker session from encrypted profile after restart."""
        try:
            from app.domain.institutional_trading.ai_scalping import (
                broker_profile_store as _bps,
            )
            from core.config.settings import get_settings

            store = _bps.get_broker_profile_store()
            profile = store.load()
            if profile is None or profile.login <= 0:
                secret_store = self._secret_store()
                if secret_store is None:
                    return None
                loaded = await secret_store.load_password(user_id=user_id)
                if loaded is None:
                    return None
                login_i, server_i, environment, password_i = loaded
                chosen = (
                    environment if environment in {"demo", "live"} else account_type
                )
                return await self.connect(
                    user_id=user_id,
                    login=login_i,
                    password=password_i,
                    server=server_i,
                    account_type=chosen,
                    prefer_attach=True,
                )
            if self._auth_failed:
                logger.warning(
                    "broker_auth_failed",
                    reason="skip_restore_after_auth_failure",
                    login=profile.login,
                    server=profile.server,
                    state="AUTH_FAILED",
                )
                return None
            password = ""
            if profile.password_ciphertext:
                secret = get_settings().secret_key.get_secret_value()
                password = store.decrypt_password(profile, secret_key=secret) or ""
            return await self.connect(
                user_id=user_id,
                login=profile.login,
                password=password,
                server=profile.server,
                account_type=account_type,
                prefer_attach=True,
                path=profile.terminal_path,
            )
        except Exception:
            logger.exception("broker_runtime_profile_restore_failed")
            return None

    async def _rehydrate_owner_claim_from_database(self) -> dict[str, Any]:
        """Bind the designated owner's persisted login when the gateway matches."""
        from app.application.services.broker_ownership_restore import (
            rehydrate_designated_owner_binding,
        )

        live_login = 0
        try:
            await asyncio.to_thread(self._ensure_process_gateway_handle)
            info = await asyncio.to_thread(self.adapter.account_info)
            live_login = int(getattr(info, "login", 0) or 0)
        except Exception:
            live_login = int(getattr(self.adapter.client, "_login", 0) or 0)
        return rehydrate_designated_owner_binding(live_login)

    async def auto_restore_on_startup(self) -> dict[str, Any] | None:
        """Backend-owned reconnect after Railway worker/process restart.

        Does not require a browser. Uses encrypted profile + attach-first.
        """
        try:
            from app.domain.institutional_trading.ai_scalping import (
                broker_profile_store as _bps,
            )

            profile = _bps.get_broker_profile_store().load()
            if profile is None or profile.login <= 0:
                restored = await self._rehydrate_owner_claim_from_database()
                if restored.get("bound"):
                    logger.info(
                        "broker_startup_db_rehydrate",
                        state="CONNECTED",
                        mode="database_claim",
                    )
                    return {
                        "ok": True,
                        "broker": WELTRADE_BROKER,
                        "state": "CONNECTED",
                        "mode": "database_claim",
                    }
                logger.info(
                    "broker_connection_started",
                    reason=str(restored.get("reason") or "no_persisted_profile"),
                    state="NOT_CONFIGURED",
                )
                return None
            if self._auth_failed:
                return None

            user_id: UUID | None = None
            if profile.user_id:
                with contextlib.suppress(Exception):
                    user_id = UUID(str(profile.user_id))

            logger.info(
                "broker_reconnect_started",
                login=profile.login,
                server=profile.server,
                state="RECONNECTING",
                has_user_id=bool(user_id),
            )

            if user_id is not None:
                result = await self.restore_from_persisted_profile(user_id=user_id)
                if result is not None:
                    logger.info(
                        "broker_reconnected",
                        login=profile.login,
                        server=profile.server,
                        state="CONNECTED",
                    )
                    self.schedule_bounded_reconnect_watch()
                return result

            # No stored user — heal gateway session only; bind on next auth hit.
            gw = self._gateway()
            if gw is None:
                logger.warning(
                    "gateway_unavailable",
                    reason="startup_restore_no_gateway",
                    state="GATEWAY_UNAVAILABLE",
                )
                return None
            try:
                health = await asyncio.to_thread(gw.gateway_health)
                if _gateway_mt5_already_connected(health):
                    await asyncio.to_thread(
                        self.adapter.attach, path=profile.terminal_path or ""
                    )
                    logger.info(
                        "broker_reconnected",
                        login=profile.login,
                        server=profile.server,
                        state="CONNECTED",
                        mode="attach_only",
                    )
                    self.schedule_bounded_reconnect_watch()
                    return {
                        "ok": True,
                        "broker": WELTRADE_BROKER,
                        "server": profile.server,
                        "state": "CONNECTED",
                        "mode": "attach_only",
                    }
            except Exception as exc:
                logger.warning(
                    "broker_disconnected",
                    reason=str(exc),
                    state="DISCONNECTED",
                )
            # Prefer encrypted login when gateway has no session yet
            from core.config.settings import get_settings

            store = _bps.get_broker_profile_store()
            password = ""
            if profile.password_ciphertext:
                secret = get_settings().secret_key.get_secret_value()
                password = store.decrypt_password(profile, secret_key=secret) or ""
            if not password:
                return None
            request = MT5LoginRequest(
                login=profile.login,
                password=password,
                server=profile.server,
                path=profile.terminal_path or "",
            )
            if not self.adapter.initialize(path=profile.terminal_path or ""):
                return None
            try:
                self.adapter.login(request)
            except Exception as exc:
                self._auth_failed = True
                logger.exception(
                    "broker_auth_failed",
                    login=profile.login,
                    error=str(exc),
                    state="AUTH_FAILED",
                )
                return None
            finally:
                del request
            logger.info(
                "broker_reconnected",
                login=profile.login,
                server=profile.server,
                state="CONNECTED",
                mode="login_without_user_bind",
            )
            self.schedule_bounded_reconnect_watch()
            return {
                "ok": True,
                "broker": WELTRADE_BROKER,
                "server": profile.server,
                "state": "CONNECTED",
                "mode": "login_without_user_bind",
            }
        except Exception:
            logger.exception(
                "broker_disconnected",
                reason="startup_restore_failed",
                state="DISCONNECTED",
            )
            return None

    def schedule_bounded_reconnect_watch(self) -> None:
        """Bounded exponential backoff if gateway/MT5 drops after restore."""
        import os

        if os.environ.get("QF_BROKER_RECONNECT_WATCH", "true").lower() in {
            "0",
            "false",
            "no",
            "off",
        }:
            return
        if self._reconnect_task is not None and not self._reconnect_task.done():
            return
        if self._auth_failed:
            return

        async def _watch() -> None:
            delays = (2.0, 4.0, 8.0, 16.0, 32.0, 60.0)
            failures = 0
            while failures < len(delays):
                await asyncio.sleep(delays[failures])
                if self._auth_failed:
                    logger.warning(
                        "broker_auth_failed",
                        reason="reconnect_watch_halted",
                        state="AUTH_FAILED",
                    )
                    return
                gw = self._gateway()
                if gw is None:
                    logger.warning(
                        "gateway_unavailable",
                        reason="reconnect_watch",
                        state="GATEWAY_UNAVAILABLE",
                    )
                    failures += 1
                    continue
                try:
                    health = await asyncio.to_thread(gw.gateway_health)
                    if _gateway_mt5_already_connected(health):
                        if failures:
                            logger.info(
                                "gateway_recovered",
                                state="CONNECTED",
                            )
                        failures = 0
                        # Keep watching lightly after recovery
                        await asyncio.sleep(30.0)
                        continue
                except Exception as exc:
                    logger.warning(
                        "gateway_unavailable",
                        error=str(exc),
                        state="GATEWAY_UNAVAILABLE",
                    )
                    failures += 1
                    continue
                # MT5 dropped — attempt restore once per backoff step
                logger.info(
                    "broker_reconnect_started",
                    attempt=failures + 1,
                    state="RECONNECTING",
                )
                restored = await self.auto_restore_on_startup()
                if restored is not None:
                    logger.info("broker_reconnected", state="CONNECTED")
                    failures = 0
                    await asyncio.sleep(30.0)
                else:
                    failures += 1
            logger.warning(
                "broker_disconnected",
                reason="reconnect_backoff_exhausted",
                state="DISCONNECTED",
            )

        self._reconnect_task = asyncio.create_task(
            _watch(), name="weltrade-reconnect-watch"
        )

    async def attach(self, *, user_id: UUID, path: str = "") -> dict[str, Any]:
        session_ref = await run_broker_read(self.adapter.attach, path=path)
        await self.bind_user_session(
            user_id=user_id, path=path, session_ref=session_ref
        )
        dash = await self.dashboard(user_id=user_id)
        return {"ok": True, "broker": WELTRADE_BROKER, "dashboard": dash}

    async def disconnect(self, *, user_id: UUID) -> dict[str, Any]:
        await self.unbind_user_session(user_id=user_id)
        # Explicit desk disconnect always clears the process terminal session.
        if getattr(self.adapter.client, "is_connected", False) or getattr(
            self.adapter, "_live_session_ref", None
        ):
            self.adapter.shutdown()
        logger.info(
            "broker_disconnected",
            state="DISCONNECTED",
            reason="user_disconnect",
        )
        return {
            "ok": True,
            "broker": WELTRADE_BROKER,
            "dashboard": await self.dashboard(user_id=user_id),
        }

    async def reconnect(self, *, user_id: UUID) -> dict[str, Any]:
        # Prefer gateway-side passwordless reconnect / attach from a real session.
        # Never fall through to a synthetic login=1 credential.
        logger.info(
            "broker_reconnect_started",
            user_id=str(user_id),
            state="RECONNECTING",
        )
        live = self.adapter._live_session_ref
        request: MT5LoginRequest | None = None
        if live and live in self.adapter._sessions:
            prior = self.adapter._sessions[live]
            if int(prior.login or 0) > 1:
                request = MT5LoginRequest(
                    login=prior.login,
                    password="",
                    server=prior.server or "Weltrade-MT5",
                    path=prior.path,
                )
        if request is None:
            # No trusted in-process session — encrypted restore only
            restored = await self.restore_from_persisted_profile(user_id=user_id)
            if restored is not None:
                restored["restored_from_profile"] = True
                logger.info("broker_reconnected", state="CONNECTED")
                return restored
            raise RuntimeError(
                "Weltrade reconnect refused: no live session and no persisted "
                "broker profile (refusing login=1 fallback)"
            )
        logger.info("weltrade_reconnect_start", login=request.login)
        try:
            session_ref = self.adapter.reconnect(request)
        except Exception:
            restored = await self.restore_from_persisted_profile(user_id=user_id)
            if restored is not None:
                restored["restored_from_profile"] = True
                logger.info("broker_reconnected", state="CONNECTED")
                return restored
            raise
        await self.bind_user_session(
            user_id=user_id,
            login=request.login,
            server=request.server,
            path=request.path,
            session_ref=session_ref,
        )
        logger.info("broker_reconnected", login=request.login, state="CONNECTED")
        return {
            "ok": True,
            "broker": WELTRADE_BROKER,
            "dashboard": await self.dashboard(user_id=user_id),
        }
