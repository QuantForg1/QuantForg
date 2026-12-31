"""A customer's own connected account, for ``GET /trading/session``.

That endpoint only knew the shared platform terminal, so a customer whose
account MT5 had accepted on its own terminal still got "NOT_CONNECTED" and saw
the Connect form again (31 Dec 2026). Display only: nothing here lets an order
through. Robot orders are decided per account on the server.
"""

from __future__ import annotations

import json
from typing import Any
from uuid import UUID

from core.logging import get_logger

logger = get_logger(__name__)

_QUERY = """
SELECT a.external_account_id, a.server, a.environment, a.metadata,
       (SELECT c.state FROM public.robot_account_controls c
         WHERE c.broker_account_id = a.id) AS robot_state
  FROM public.broker_accounts a
 WHERE a.user_id = $1::uuid
   AND lower(a.status) = 'active'
   AND a.metadata->>'verification' = 'connected'
   -- Set for customers' own terminals only, never for the platform account.
   AND coalesce(a.metadata->>'assignment', '') <> ''
 ORDER BY a.updated_at DESC
 LIMIT 1
"""

_ROBOT = {
    "RUNNING": ("Running", "ROBOT_RUNNING"),
    "PAUSED": ("Paused", "ROBOT_PAUSED"),
}


def session_fields(user_id: UUID, *, fetch: Any | None = None) -> dict[str, Any]:
    """Fields that replace the "not connected" ones; empty when there are none."""
    if fetch is None:
        from app.infrastructure.persistence.direct_postgres import fetch as _fetch

        fetch = _fetch
    try:
        rows = fetch(_QUERY, str(user_id))
    except Exception:
        logger.exception("customer_session_view_failed")
        return {}
    if not rows:
        return {}
    row = rows[0]
    meta = row.get("metadata") or {}
    if isinstance(meta, str):
        meta = json.loads(meta)
    from app.domain.trading.trading_context import mask_broker_login

    state = str(row.get("robot_state") or "").upper()
    robot, ux_state = _ROBOT.get(state, ("Stopped", "ROBOT_READY"))
    # Verified but without a plan: connected, and the robot does not trade.
    trading = robot == "Running" and meta.get("assignment") != "verified_idle"
    return {
        "broker": "Connected",
        "account": mask_broker_login(int(row.get("external_account_id") or 0)),
        "server": str(row.get("server") or "—"),
        "connection": "Healthy",
        "connection_status": "RUNNING" if trading else "CONNECTED",
        "robot": robot,
        "trading": "Enabled" if trading else "Disabled",
        "balance": meta.get("balance") or None,
        "equity": meta.get("equity") or None,
        "currency": str(meta.get("currency") or ""),
        "ux_state": ux_state,
        "session_code": "SESSION_MATCHED",
        "catalogue_unavailable": False,
        "catalogue_last_error": None,
        "account_unavailable": False,
        "open_positions": meta.get("open_positions") or None,
        "last_verified": meta.get("synced_at") or meta.get("last_verified") or None,
        "robot_blocked_reason": None,
        "owned": True,
        "ownership": "owned",
        "ownership_block_reason": None,
        "account_mode": str(row.get("environment") or "").lower() or None,
        "trade_allowed": True,
        "mt5_terminal": "connected",
        "broker_authenticated": True,
        "connection_layers": {
            "linked": True,
            "worker_assigned": True,
            "terminal_started": True,
            "authenticated": True,
            "market_data": True,
            "synced": True,
            "dispatch_ready": trading,
            "trading_permitted": trading,
            "not_ready_reasons": [],
            "path": "customer_terminal",
            "summary": "trading_permitted" if trading else "authenticated",
        },
    }
