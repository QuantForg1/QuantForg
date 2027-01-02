"""Outbound HTTPS client from local Windows agent → Railway control plane.

No inbound public ports. Credentials/passwords are never sent in heartbeat
payloads. Service identity uses WORKER_SERVICE_TOKEN bearer auth.
"""

from __future__ import annotations

import contextlib
import json
import logging
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

logger = logging.getLogger("quantforg.mt5_worker_agent.railway")


@dataclass(frozen=True, slots=True)
class RailwayClientConfig:
    api_base_url: str
    service_token: str
    timeout_seconds: float = 15.0

    @classmethod
    def from_env(cls) -> RailwayClientConfig:
        api = (os.environ.get("QUANTFORG_API_BASE_URL") or "").strip().rstrip("/")
        token = (os.environ.get("WORKER_SERVICE_TOKEN") or "").strip()
        if not api:
            raise ValueError("QUANTFORG_API_BASE_URL is required")
        if len(token) < 16:
            raise ValueError("WORKER_SERVICE_TOKEN missing or too short")
        api_l = api.lower()
        # Allow http://127.0.0.1 for local API dry-runs only.
        if (
            not api_l.startswith("https://")
            and not api_l.startswith("http://127.0.0.1")
            and not api_l.startswith("http://localhost")
        ):
            raise ValueError("QUANTFORG_API_BASE_URL must use https://")
        return cls(api_base_url=api, service_token=token)


class RailwayWorkerClient:
    """Minimal authenticated outbound client (stdlib only)."""

    def __init__(self, config: RailwayClientConfig) -> None:
        self._config = config

    def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        *,
        extra_timeout: float = 0.0,
    ) -> dict[str, Any]:
        url = f"{self._config.api_base_url}{path}"
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(  # noqa: S310
            url,
            data=body,
            method=method.upper(),
            headers={
                "Authorization": f"Bearer {self._config.service_token}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "quantforg-mt5-worker-agent/1c",
            },
        )
        try:
            with urllib.request.urlopen(  # noqa: S310
                req, timeout=self._config.timeout_seconds + extra_timeout
            ) as resp:
                raw = resp.read().decode("utf-8") if resp is not None else ""
                if not raw:
                    return {"ok": True, "status": getattr(resp, "status", 0)}
                data = json.loads(raw)
                return data if isinstance(data, dict) else {"ok": True, "data": data}
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            detail = raw[:300]
            logger.warning(
                "railway_http_error method=%s path=%s status=%s detail=%s",
                method,
                path,
                exc.code,
                detail,
            )
            parsed: dict[str, Any] = {}
            with contextlib.suppress(Exception):
                loaded = json.loads(raw)
                if isinstance(loaded, dict):
                    parsed = loaded
            if parsed.get("error"):
                return {
                    "ok": False,
                    "status": exc.code,
                    "error": str(parsed.get("error")),
                    "live_submit_allowed": bool(
                        parsed.get("live_submit_allowed", False)
                    ),
                    "detail": detail,
                }
            return {
                "ok": False,
                "status": exc.code,
                "error": "http_error",
                "detail": detail,
            }
        except urllib.error.URLError as exc:
            logger.warning(
                "railway_url_error method=%s path=%s reason=%s",
                method,
                path,
                type(exc.reason).__name__,
            )
            return {"ok": False, "error": "url_error"}

    def health_ping(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/health/live")

    def register_host(
        self, *, host_code: str, max_terminals: int = 4, region: str = ""
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/mt5-workers/hosts/register",
            {
                "host_code": host_code,
                "max_terminals": max_terminals,
                "region": region,
            },
        )

    def register_worker(self, *, host_code: str, slot_id: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/mt5-workers/register",
            {
                "host_code": host_code,
                "slot_id": slot_id,
                "platform": "windows-local",
            },
        )

    def slot_map(
        self, *, host_code: str, wait: float = 0.0, seen: str = ""
    ) -> dict[str, Any]:
        """Which worker each slot has now, and whether a customer is waiting.

        With ``wait`` the server answers when something changed after ``seen``.
        """
        path = f"/api/v1/mt5-workers/slots/{quote(host_code)}"
        if wait > 0 and seen:
            path += f"?wait={wait:.0f}&seen={quote(seen)}"
        return self._request("GET", path, extra_timeout=wait)

    def get_assignment(self, *, worker_id: str) -> dict[str, Any]:
        return self._request("GET", f"/api/v1/mt5-workers/assignments/{worker_id}")

    def heartbeat(
        self,
        *,
        worker_id: str,
        slot_id: str,
        lifecycle: str,
        ready: bool,
        account: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "worker_id": worker_id,
            "slot_id": slot_id,
            "lifecycle": lifecycle,
            "ready": ready,
        }
        if account:
            payload["account"] = account
        return self._request("POST", "/api/v1/mt5-workers/heartbeat", payload)

    def send_journal(self, *, worker_id: str, report: dict[str, Any]) -> dict[str, Any]:
        """The owner's own trades of the account logged in on this slot."""
        return self._request(
            "POST",
            "/api/v1/mt5-workers/journal",
            {"worker_id": worker_id, "report": report},
            extra_timeout=45.0,
        )

    def report_health(
        self,
        *,
        worker_id: str,
        cpu_percent: float = 0.0,
        ram_percent: float = 0.0,
        disk_percent: float = 0.0,
        healthy: bool = True,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/mt5-workers/health",
            {
                "worker_id": worker_id,
                "cpu_percent": cpu_percent,
                "ram_percent": ram_percent,
                "disk_percent": disk_percent,
                "healthy": healthy,
            },
        )

    def authorize_credentials(self, *, worker_id: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/mt5-workers/credentials/authorize",
            {"worker_id": worker_id},
        )

    def claim_sealed_credentials(self, *, worker_id: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/mt5-workers/credentials/claim",
            {"worker_id": worker_id},
        )

    def release(self, *, worker_id: str) -> dict[str, Any]:
        return self._request(
            "POST", "/api/v1/mt5-workers/release", {"worker_id": worker_id}
        )

    def revoke(self, *, worker_id: str) -> dict[str, Any]:
        return self._request(
            "POST", "/api/v1/mt5-workers/revoke", {"worker_id": worker_id}
        )

    def reconnect(self, *, worker_id: str) -> dict[str, Any]:
        return self._request(
            "POST", "/api/v1/mt5-workers/reconnect", {"worker_id": worker_id}
        )

    def scan_stale(self) -> dict[str, Any]:
        return self._request("POST", "/api/v1/mt5-workers/stale/scan", {})

    def report_verification(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Report redacted demo/live verification evidence. Never send passwords."""
        safe = {
            k: v
            for k, v in dict(payload or {}).items()
            if "password" not in str(k).lower()
            and "secret" not in str(k).lower()
            and "token" not in str(k).lower()
        }
        return self._request(
            "POST",
            "/api/v1/mt5-workers/verification/report",
            safe,
        )

    def ops_summary(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/mt5-workers/ops/summary")

    def lab_attest_assignment(self, *, worker_id: str) -> dict[str, Any]:
        """Staging-only: attest lab assignment after heartbeat (no secrets)."""
        return self._request(
            "POST",
            "/api/v1/mt5-workers/lab/attest-assignment",
            {"worker_id": worker_id},
        )

    def dispatch_lab_enqueue(
        self,
        *,
        worker_id: str,
        symbol: str = "XAUUSD",
        side: str = "BUY",
        quality: int = 80,
        idempotency_key: str = "",
    ) -> dict[str, Any]:
        """Staging-only lab enqueue (delivery suppressed / LIVE submit off)."""
        payload: dict[str, Any] = {
            "worker_id": worker_id,
            "symbol": symbol,
            "side": side,
            "quality": quality,
        }
        if idempotency_key:
            payload["idempotency_key"] = idempotency_key
        return self._request(
            "POST", "/api/v1/mt5-workers/dispatch/lab-enqueue", payload
        )

    def dispatch_demo_enqueue(
        self,
        *,
        worker_id: str,
        symbol: str = "XAUUSD",
        side: str = "BUY",
        volume: str = "0.01",
        idempotency_key: str = "",
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "worker_id": worker_id,
            "symbol": symbol,
            "side": side,
            "volume": volume,
        }
        if idempotency_key:
            payload["idempotency_key"] = idempotency_key
        return self._request(
            "POST", "/api/v1/mt5-workers/dispatch/demo-enqueue", payload
        )

    def dispatch_claim(
        self,
        *,
        worker_id: str,
        user_id: str,
        broker_account_id: str,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/mt5-workers/dispatch/claim",
            {
                "worker_id": worker_id,
                "user_id": user_id,
                "broker_account_id": broker_account_id,
            },
        )

    def dispatch_ack(
        self, *, worker_id: str, intent_id: str, detail: str = ""
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/mt5-workers/dispatch/ack",
            {
                "worker_id": worker_id,
                "intent_id": intent_id,
                "detail": detail,
            },
        )

    def dispatch_execute_authorize(
        self,
        *,
        worker_id: str,
        intent_id: str,
        account_environment: str | None = None,
        account_snapshot: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/mt5-workers/dispatch/execute-authorize",
            {
                "worker_id": worker_id,
                "intent_id": intent_id,
                "account_environment": account_environment,
                "account_snapshot": account_snapshot,
            },
        )

    def dispatch_execution_result(
        self, *, worker_id: str, intent_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        body = {"worker_id": worker_id, "intent_id": intent_id, **payload}
        return self._request(
            "POST",
            "/api/v1/mt5-workers/dispatch/execution-result",
            body,
        )

    def dispatch_fail(
        self, *, worker_id: str, intent_id: str, reason: str = "failed"
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v1/mt5-workers/dispatch/fail",
            {
                "worker_id": worker_id,
                "intent_id": intent_id,
                "reason": reason,
            },
        )

    def dispatch_recover(self) -> dict[str, Any]:
        return self._request("POST", "/api/v1/mt5-workers/dispatch/recover", {})
