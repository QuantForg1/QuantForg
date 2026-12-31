"""Non-Weltrade Demo/Live verification matrix — PASS only from a real MT5 login.

Canonical order (excluding Weltrade production singleton):
XM → Exness → HFM → JustMarkets → IC Markets → Pepperstone → FP Markets →
Deriv → Tickmill → Vantage → RoboForex

PASS comes from this process's evidence file, from ``broker_verified_servers``
(customer logins MT5 accepted) or from a recorded Windows login in the
catalogue. The evidence file is empty after every deploy, so on its own it
showed BLOCKED for brokers that were working. WAITING means the broker is open
and nobody has logged into that account type yet; nothing is blocked.
"""

from __future__ import annotations

from typing import Any

from app.domain.broker_connectivity.broker_verification_evidence import (
    evidence_for_broker,
    load_evidence,
)
from app.domain.broker_connectivity.mt5_server_catalogue import (
    broker_registry_rows,
    verified_servers_for_broker,
)

TARGET_BROKERS: tuple[str, ...] = (
    "xm",
    "exness",
    "hfm",
    "justmarkets",
    "ic-markets",
    "pepperstone",
    "fp-markets",
    "deriv",
    "tickmill",
    "vantage",
    "roboforex",
)


# Catalogue rows that record a real login (owner approvals do not count).
_LOGIN_SOURCES = frozenset(
    {"customer_mt5_login", "windows_mt5_live_verify", "windows_mt5_verify"}
)


def _proven(servers: list[dict[str, Any]], environment: str) -> dict[str, Any] | None:
    hits = [
        s
        for s in servers
        if s.get("environment") == environment and s.get("source") in _LOGIN_SOURCES
    ]
    if not hits:
        return None
    latest = max(hits, key=lambda s: str(s.get("verified_at") or ""))
    return {
        "status": "PASS",
        "reason": "",
        "verified_at": latest.get("verified_at"),
        "server": latest.get("name"),
        "market_data": None,
        "account_validation": True,
        "worker_slot": None,
    }


def _env_status(entry: dict[str, Any] | None, environment: str) -> dict[str, Any]:
    if not entry:
        return {
            "status": "WAITING",
            "reason": "no_mt5_login_yet",
            "verified_at": None,
            "server": None,
            "market_data": None,
            "account_validation": None,
            "worker_slot": None,
        }
    servers = [
        s
        for s in (entry.get("servers") or [])
        if isinstance(s, dict)
        and str(s.get("environment") or "").lower() == environment
    ]
    # Do not promote connectable / omitted-environment rows into PASS.
    # Environment must match verified evidence explicitly.
    if not servers:
        return {
            "status": "WAITING",
            "reason": "no_mt5_login_yet",
            "verified_at": entry.get("last_success_at"),
            "server": None,
            "market_data": None,
            "account_validation": None,
            "worker_slot": None,
        }
    latest = sorted(
        servers,
        key=lambda s: str(s.get("verified_at") or ""),
    )[-1]
    return {
        "status": "PASS",
        "reason": "",
        "verified_at": latest.get("verified_at"),
        "server": latest.get("name"),
        "market_data": latest.get("market_data_ok"),
        "account_validation": bool(latest.get("balance_observed")),
        "worker_slot": latest.get("slot_id"),
        "login_masked": latest.get("login_masked"),
    }


def build_verification_matrix() -> dict[str, Any]:
    registry = {r["slug"]: r for r in broker_registry_rows()}
    store = load_evidence()
    rows: list[dict[str, Any]] = []
    for slug in TARGET_BROKERS:
        meta = registry.get(slug) or {}
        entry = evidence_for_broker(slug)
        servers = verified_servers_for_broker(slug)
        demo = _env_status(entry, "demo")
        if demo["status"] != "PASS":
            demo = _proven(servers, "demo") or demo
        live = _env_status(entry, "live")
        if live["status"] != "PASS":
            live = _proven(servers, "live") or live
        rows.append(
            {
                "broker": slug,
                "name": meta.get("name") or slug,
                "connectable": bool(meta.get("connectable")),
                "connection_status": meta.get("connection_status") or "not_verified",
                "verification_status": meta.get("verification_status")
                or "NOT_VERIFIED",
                "display_label": meta.get("display_label") or "Not verified",
                "trade_allowed": bool(meta.get("trade_allowed")),
                "trading_enabled": bool(meta.get("trading_enabled")),
                "demo": demo,
                "live": live,
                "verified_servers": servers,
                "recovery": {
                    "status": (
                        "PASS"
                        if demo["status"] == "PASS" or live["status"] == "PASS"
                        else "WAITING"
                    ),
                    "reason": (
                        ""
                        if demo["status"] == "PASS" or live["status"] == "PASS"
                        else "requires_verified_session"
                    ),
                },
            }
        )
    return {
        "brokers": rows,
        "evidence_updated_at": store.get("updated_at"),
        "credentials_exposed": False,
        "live_orders_submitted": False,
        "note": (
            "PASS requires a real Windows MT5 authenticate+verify. "
            "WAITING means the broker is open and the first login of that account "
            "type has not happened yet; it turns to PASS by itself."
        ),
    }
