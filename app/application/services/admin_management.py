"""Admin portal: manage customers, their feature access and broker accounts.

Every write:
* is refused for the acting admin's own account and for owner/admin accounts
  (they are managed by the designated-owner policy, never from this portal);
* is recorded in ``public.audit_logs`` with the admin as actor and a reason;
* never closes positions. Stopping a robot or removing a broker stops new
  entries; open positions keep their broker-side stop loss / take profit.

Role changes are limited to ``trader`` / ``viewer``: owner/admin can never be
granted here (``require_roles`` also ignores those roles unless the email is
the designated owner).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from core.logging import get_logger

logger = get_logger(__name__)

FEATURES = ("robot_trading", "signals", "ai_assistant", "broker_connect")
FEATURE_LABELS = {
    "robot_trading": "Robot trading",
    "signals": "Signals",
    "ai_assistant": "AI Assistant",
    "broker_connect": "Connect brokers",
}
ASSIGNABLE_ROLES = ("trader", "viewer")
PRIVILEGED_ROLES = frozenset({"owner", "admin"})
STATUS_ACTIONS = {
    "suspend": ("suspended", "suspend"),
    "reactivate": ("active", "activate"),
    "deactivate": ("deactivated", "deactivate"),
}
BROKER_ACTIONS = ("disable", "enable", "remove")


class AdminActionError(Exception):
    def __init__(self, code: str, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


@dataclass(frozen=True, slots=True)
class Actor:
    user_id: UUID
    email: str
    ip: str = ""
    user_agent: str = ""


def _db() -> tuple[Any, Any, Any]:
    from app.infrastructure.persistence.direct_postgres import (
        direct_postgres_available,
        execute,
        execute_transaction,
        fetch,
    )

    if not direct_postgres_available():
        raise AdminActionError("store_unavailable", "Database is unavailable", 503)
    return fetch, execute, execute_transaction


def _reason(reason: str) -> str:
    text = (reason or "").strip()
    if len(text) < 3:
        raise AdminActionError(
            "reason_required", "Give a short reason (3+ characters)."
        )
    return text[:500]


def _audit_sql(
    actor: Actor,
    *,
    action: str,
    resource_type: str,
    resource_id: str,
    message: str,
    metadata: dict[str, Any],
) -> tuple[str, tuple[Any, ...]]:
    return (
        """
        INSERT INTO public.audit_logs
            (action, outcome, resource_type, resource_id, actor_user_id,
             ip_address, user_agent, message, metadata)
        VALUES ($1, 'success', $2, $3::uuid, $4::uuid, $5, $6, $7, $8::jsonb)
        """,
        (
            action,
            resource_type,
            resource_id,
            str(actor.user_id),
            actor.ip[:64],
            actor.user_agent[:512],
            message[:1000],
            json.dumps({"admin_portal": True, "actor_email": actor.email, **metadata}),
        ),
    )


def _target(fetch: Any, user_id: UUID, actor: Actor) -> dict[str, Any]:
    rows = fetch(
        "SELECT id, email, display_name, role::text AS role, status::text AS status "
        "FROM public.users WHERE id = $1::uuid",
        str(user_id),
    )
    if not rows:
        raise AdminActionError("user_not_found", "User not found", 404)
    row: dict[str, Any] = dict(rows[0])
    if str(row["id"]) == str(actor.user_id):
        raise AdminActionError(
            "self_action", "You cannot change your own account here.", 403
        )
    if str(row.get("role") or "").lower() in PRIVILEGED_ROLES:
        raise AdminActionError(
            "privileged_target",
            "Owner and admin accounts cannot be changed from the admin portal.",
            403,
        )
    return row


# ------------------------------------------------------------------ reading


def list_users(
    *, query: str = "", status: str = "", limit: int = 200, fetch: Any | None = None
) -> dict[str, Any]:
    if fetch is None:
        fetch = _db()[0]
    q = (query or "").strip().lower()
    st = (status or "").strip().lower()
    rows = fetch(
        """
        SELECT u.id, u.email, u.display_name, u.role::text AS role,
               u.status::text AS status, u.created_at, u.last_login_at,
               (SELECT count(*) FROM public.broker_accounts a
                 WHERE a.user_id = u.id AND lower(a.status) <> 'revoked') AS brokers,
               (SELECT l.status FROM public.licenses l WHERE l.user_id = u.id
                 ORDER BY l.created_at DESC LIMIT 1) AS license_status,
               (SELECT l.expires_at FROM public.licenses l WHERE l.user_id = u.id
                 ORDER BY l.created_at DESC LIMIT 1) AS license_expires_at,
               (SELECT count(*) FROM public.user_access_overrides o
                 WHERE o.user_id = u.id AND o.allowed = false) AS restrictions,
               coalesce(
                 (SELECT c.country_code FROM public.user_contact_details c
                   WHERE c.user_id = u.id),
                 (SELECT p.country_code FROM public.user_profiles p
                   WHERE p.user_id = u.id)
               ) AS country_code
          FROM public.users u
         WHERE ($1 = '' OR lower(u.email) LIKE '%' || $1 || '%'
                OR lower(coalesce(u.display_name, '')) LIKE '%' || $1 || '%')
           AND ($2 = '' OR lower(u.status::text) = $2)
         ORDER BY u.created_at DESC
         LIMIT $3
        """,
        q,
        st,
        max(1, min(int(limit), 500)),
    )
    users = [_user_row(r) for r in rows]
    counts: dict[str, int] = {}
    for u in users:
        counts[u["status"]] = counts.get(u["status"], 0) + 1
    return {"users": users, "count": len(users), "by_status": counts}


def _iso(v: Any) -> str | None:
    return v.isoformat() if hasattr(v, "isoformat") else (str(v) if v else None)


def _user_row(r: dict[str, Any]) -> dict[str, Any]:
    license_status = str(r.get("license_status") or "").lower()
    return {
        "id": str(r["id"]),
        "email": r.get("email"),
        "display_name": r.get("display_name") or "",
        "role": str(r.get("role") or "").lower(),
        "status": str(r.get("status") or "").lower(),
        "created_at": _iso(r.get("created_at")),
        "last_login_at": _iso(r.get("last_login_at")),
        "brokers": int(r.get("brokers") or 0),
        "subscription": license_status or "none",
        "subscription_expires_at": _iso(r.get("license_expires_at")),
        "restrictions": int(r.get("restrictions") or 0),
        "country": str(r.get("country_code") or "").strip().upper(),
        "manageable": str(r.get("role") or "").lower() not in PRIVILEGED_ROLES,
    }


def user_detail(user_id: UUID, *, fetch: Any | None = None) -> dict[str, Any]:
    if fetch is None:
        fetch = _db()[0]
    rows = fetch(
        """
        SELECT u.id, u.email, u.display_name, u.role::text AS role,
               u.status::text AS status, u.created_at, u.last_login_at,
               0 AS brokers, NULL AS license_status, NULL AS license_expires_at,
               0 AS restrictions
          FROM public.users u WHERE u.id = $1::uuid
        """,
        str(user_id),
    )
    if not rows:
        raise AdminActionError("user_not_found", "User not found", 404)
    user = _user_row(rows[0])
    access_rows = fetch(
        "SELECT feature, allowed, reason, updated_at FROM public.user_access_overrides "
        "WHERE user_id = $1::uuid",
        str(user_id),
    )
    overrides = {str(r["feature"]): r for r in access_rows}
    user["access"] = [
        {
            "feature": f,
            "label": FEATURE_LABELS[f],
            "allowed": bool(overrides[f]["allowed"]) if f in overrides else True,
            "overridden": f in overrides,
            "reason": str(overrides[f].get("reason") or "") if f in overrides else "",
        }
        for f in FEATURES
    ]
    user["brokers_list"] = list_brokers(user_id=user_id, fetch=fetch)["brokers"]
    lic = fetch(
        "SELECT id, status, tier, expires_at, created_at FROM public.licenses "
        "WHERE user_id = $1::uuid ORDER BY created_at DESC LIMIT 5",
        str(user_id),
    )
    user["licenses"] = [
        {
            "id": str(r["id"]),
            "status": str(r.get("status") or "").lower(),
            "plan": r.get("tier"),
            "expires_at": _iso(r.get("expires_at")),
            "created_at": _iso(r.get("created_at")),
        }
        for r in lic
    ]
    if user["licenses"]:
        user["subscription"] = user["licenses"][0]["status"]
        user["subscription_expires_at"] = user["licenses"][0]["expires_at"]
    user["brokers"] = len([b for b in user["brokers_list"] if b["status"] != "revoked"])
    user["restrictions"] = len([a for a in user["access"] if not a["allowed"]])
    user["audit"] = recent_audit(user_id=user_id, fetch=fetch)
    user["profile"] = _profile(fetch, user_id)
    user["trading_accounts"] = _trading_accounts(fetch, user_id)
    user["trial"] = _trial(fetch, user_id)
    return user


def _profile(fetch: Any, user_id: UUID) -> dict[str, Any]:
    """Profile and contact details the customer entered (never public)."""
    out: dict[str, Any] = {}
    try:
        rows = fetch(
            "SELECT full_name, username, country_code, timezone, preferred_language, "
            "trading_experience, risk_level FROM public.user_profiles "
            "WHERE user_id = $1::uuid",
            str(user_id),
        )
        if rows:
            out.update({k: rows[0].get(k) for k in rows[0]})
    except Exception:  # optional table; show what exists
        logger.debug("admin_profile_part_unavailable", exc_info=True)
    try:
        from app.application.services import user_contact

        contact = user_contact.get(user_id, fetch=fetch)
        country = contact.get("country_code") or out.get("country_code")
        out.update({k: v for k, v in contact.items() if v is not None})
        if country:
            out["country_code"] = str(country).strip().upper()
    except Exception:  # optional table; show what exists
        logger.debug("admin_profile_part_unavailable", exc_info=True)
    try:
        rows = fetch(
            "SELECT goal FROM public.user_onboarding WHERE user_id = $1",
            str(user_id),
        )
        if rows:
            out["goal"] = rows[0].get("goal")
    except Exception:  # optional table; show what exists
        logger.debug("admin_profile_part_unavailable", exc_info=True)
    return out


def _dec(v: Any) -> float | None:
    try:
        return round(float(v), 2) if v is not None and v != "" else None
    except (TypeError, ValueError):
        return None


def _trading_accounts(fetch: Any, user_id: UUID) -> list[dict[str, Any]]:
    """Latest MT5 snapshot per login: balance, positions and recent deals."""
    try:
        rows = fetch(
            """
            SELECT DISTINCT ON (login) login, balance, equity, margin, free_margin,
                   margin_level, profit, leverage, position_count, snapshot,
                   synced_at
              FROM public.portfolio_syncs
             WHERE user_id = $1::uuid
             ORDER BY login, synced_at DESC
            """,
            str(user_id),
        )
    except Exception:
        return []
    out: list[dict[str, Any]] = []
    for r in rows:
        snap = r.get("snapshot") or {}
        if isinstance(snap, str):
            import json

            try:
                snap = json.loads(snap)
            except ValueError:
                snap = {}
        acct = snap.get("account") or {}
        positions = [
            {
                "ticket": p.get("ticket"),
                "symbol": p.get("symbol"),
                "side": p.get("side"),
                "volume": _dec(p.get("volume")),
                "open_price": _dec(p.get("open_price")),
                "current_price": _dec(p.get("current_price")),
                "stop_loss": _dec(p.get("stop_loss")),
                "take_profit": _dec(p.get("take_profit")),
                "profit": _dec(p.get("profit")),
                "opened_at": p.get("opened_at"),
                "comment": p.get("comment"),
            }
            for p in (snap.get("positions") or [])[:50]
            if isinstance(p, dict)
        ]
        deals = [
            {
                "ticket": d.get("ticket"),
                "time": d.get("time"),
                "symbol": d.get("symbol"),
                "side": d.get("side"),
                "type": d.get("deal_type"),
                "volume": _dec(d.get("volume")),
                "price": _dec(d.get("price")),
                "profit": _dec(d.get("profit")),
                "commission": _dec(d.get("commission")),
                "swap": _dec(d.get("swap")),
                "comment": d.get("comment"),
            }
            for d in (snap.get("history_deals") or [])
            if isinstance(d, dict)
        ]
        deals.sort(key=lambda d: str(d.get("time") or ""), reverse=True)
        closed = [d for d in deals if d["type"] in {"entry_out", "entry_inout"}]
        out.append(
            {
                "login_masked": f"•••{str(r.get('login'))[-3:]}",
                "server": acct.get("server"),
                "currency": acct.get("currency") or "USD",
                "balance": _dec(r.get("balance")),
                "equity": _dec(r.get("equity")),
                "margin": _dec(r.get("margin")),
                "free_margin": _dec(r.get("free_margin")),
                "margin_level": _dec(r.get("margin_level")),
                "floating_profit": _dec(r.get("profit")),
                "leverage": r.get("leverage"),
                "position_count": int(r.get("position_count") or len(positions)),
                "positions": positions,
                "deals": deals[:100],
                "realized_profit": round(
                    sum(
                        (d["profit"] or 0) + (d["commission"] or 0) + (d["swap"] or 0)
                        for d in closed
                    ),
                    2,
                ),
                "synced_at": _iso(r.get("synced_at")),
            }
        )
    return out


def _trial(fetch: Any, user_id: UUID) -> dict[str, Any] | None:
    try:
        rows = fetch(
            "SELECT started_at, expires_at, (expires_at > now()) AS active "
            "FROM public.demo_trials "
            "WHERE user_id = $1 ORDER BY started_at DESC LIMIT 1",
            str(user_id),
        )
    except Exception:
        return None
    if not rows:
        return None
    r = rows[0]
    return {
        "started_at": _iso(r.get("started_at")),
        "expires_at": _iso(r.get("expires_at")),
        "status": "active" if r.get("active") else "ended",
    }


PLAN_TIERS = {
    "starter": "Starter",
    "professional": "Professional",
    "enterprise": "Premium",
}


def grant_plan(
    user_id: UUID,
    *,
    tier: str,
    days: int | None,
    reason: str,
    actor: Actor,
    db: Any | None = None,
) -> dict[str, Any]:
    """Give a customer a plan without payment (complimentary). Audited."""
    tier = (tier or "").strip().lower()
    if tier not in PLAN_TIERS:
        raise AdminActionError(
            "unknown_plan", "Choose Starter, Professional or Premium."
        )
    if days is not None and not 1 <= int(days) <= 3650:
        raise AdminActionError("bad_duration", "Duration must be 1 to 3650 days.")
    fetch, _execute, tx = db or _db()
    note = _reason(reason)
    target = _target(fetch, user_id, actor)
    # Ending the old plan and adding the new one is ONE statement: a customer
    # with no plan yet changes no row in the UPDATE, and the transaction
    # helper rejects any statement that changes no row.
    insert = (
        "WITH ended AS (UPDATE public.licenses SET status = 'expired', "
        "updated_at = now() WHERE user_id = $1::uuid "
        "AND lower(status) = 'active' AND lower(tier) <> 'trial' RETURNING id) "
        "INSERT INTO public.licenses "
        "(user_id, tier, status, seats, issued_at, expires_at, notes, "
        "created_at, updated_at) VALUES ($1::uuid, $2, 'active', 1, now(), "
        "CASE WHEN $3::int IS NULL THEN NULL "
        "ELSE now() + make_interval(days => $3::int) END, $4, now(), now())"
    )
    stmts: list[tuple[str, tuple[Any, ...]]] = [
        (
            insert,
            (
                str(user_id),
                tier,
                int(days) if days else None,
                f"Admin grant by {actor.email}: {note}",
            ),
        ),
        _audit_sql(
            actor,
            action="activate",
            resource_type="user_plan",
            resource_id=str(user_id),
            message=(
                f"grant {PLAN_TIERS[tier]} plan "
                f"({f'{days} days' if days else 'no expiry'}) to "
                f"{target.get('email')}: {note}"
            ),
            metadata={"target_user_id": str(user_id), "tier": tier, "days": days},
        ),
    ]
    tx(stmts)
    _clear_entitlement_cache()
    return {"user_id": str(user_id), "tier": tier, "days": days, "granted": True}


def revoke_plan(
    user_id: UUID, *, reason: str, actor: Actor, db: Any | None = None
) -> dict[str, Any]:
    """End every active paid or granted plan now. Audited."""
    fetch, _execute, tx = db or _db()
    note = _reason(reason)
    target = _target(fetch, user_id, actor)
    from app.infrastructure.persistence.direct_postgres import TransactionNoRow

    try:
        tx(
            [
                (
                    "UPDATE public.licenses SET status = 'revoked', "
                    "revoked_at = now(), updated_at = now() "
                    "WHERE user_id = $1::uuid "
                    "AND lower(status) = 'active' AND lower(tier) <> 'trial'",
                    (str(user_id),),
                ),
                _audit_sql(
                    actor,
                    action="revoke",
                    resource_type="user_plan",
                    resource_id=str(user_id),
                    message=f"end plan for {target.get('email')}: {note}",
                    metadata={"target_user_id": str(user_id)},
                ),
            ]
        )
    except TransactionNoRow as exc:
        raise AdminActionError(
            "no_active_plan", "This customer has no active plan to end.", 409
        ) from exc
    _clear_entitlement_cache()
    return {"user_id": str(user_id), "revoked": True}


def _clear_entitlement_cache() -> None:
    try:
        from app.application.services import entitlements

        clear = getattr(entitlements, "clear_cache", None)
        if callable(clear):
            clear()
    except Exception:  # optional table; show what exists
        logger.debug("admin_profile_part_unavailable", exc_info=True)


def _waiting_positions(rows: list[dict[str, Any]]) -> dict[str, int]:
    """Place in line (1 = next) of accounts waiting for a free terminal."""
    line = [
        r
        for r in rows
        if str(r.get("status") or "").lower() == "active"
        and not r.get("slot_id")
        and str(r.get("role") or "") not in PRIVILEGED_ROLES
        and str(r.get("assignment") or "") == "pending_terminal"
    ]
    line.sort(key=lambda r: str(r.get("submitted_at") or r.get("created_at") or ""))
    return {str(r["id"]): n for n, r in enumerate(line, start=1)}


def list_brokers(
    *,
    user_id: UUID | None = None,
    include_removed: bool = False,
    fetch: Any | None = None,
) -> dict[str, Any]:
    if fetch is None:
        fetch = _db()[0]
    rows = fetch(
        """
        SELECT a.id, a.user_id, u.email, a.label, a.external_account_id,
               a.server, a.environment, a.status, a.created_at, a.updated_at,
               a.metadata->>'verification' AS verification,
               a.metadata->>'assignment' AS assignment,
               a.metadata->>'admin_note' AS admin_note,
               a.metadata->>'submitted_at' AS submitted_at,
               lower(u.role::text) AS role,
               (SELECT w.slot_id FROM public.mt5_worker_control_plane w
                 WHERE w.broker_account_id = a.id AND NOT w.revoked LIMIT 1)
                 AS slot_id,
               c.state AS robot_state, c.reason AS robot_reason
          FROM public.broker_accounts a
          JOIN public.users u ON u.id = a.user_id
          LEFT JOIN public.robot_account_controls c ON c.broker_account_id = a.id
         WHERE ($1::uuid IS NULL OR a.user_id = $1::uuid)
           AND ($2 OR lower(a.status) <> 'revoked')
         ORDER BY a.updated_at DESC NULLS LAST
         LIMIT 500
        """,
        str(user_id) if user_id else None,
        bool(include_removed),
    )
    waiting = _waiting_positions(rows)
    return {
        "brokers": [
            {
                "id": str(r["id"]),
                "user_id": str(r["user_id"]),
                "email": r.get("email"),
                "broker": r.get("label") or "",
                "account": _mask(r.get("external_account_id")),
                "server": r.get("server") or "",
                "environment": str(r.get("environment") or "").lower(),
                "status": _shown_status(r.get("status")),
                "slot": str(r.get("slot_id") or ""),
                "waiting_position": waiting.get(str(r["id"]), 0),
                "verification": r.get("verification") or "",
                "assignment": r.get("assignment") or "",
                "robot_state": _robot_state(r),
                "robot_label": _robot_label(r),
                "admin_note": r.get("admin_note") or "",
                "updated_at": _iso(r.get("updated_at")),
            }
            for r in rows
        ]
    }


def _robot_state(row: dict[str, Any]) -> str:
    from app.application.services.robot_control_service import default_state

    return str(
        row.get("robot_state")
        or default_state({"verification": row.get("verification")})
    )


def _robot_label(row: dict[str, Any]) -> str:
    """What the robot does on this account, in words an admin can act on."""
    from app.application.services.customer_auto_start import stopped_by_admin

    status = str(row.get("status") or "").lower()
    state = str(row.get("robot_state") or "")
    if status == "revoked":
        return "off, account removed"
    if status == "inactive":
        return "off while disconnected"
    waiting = str(row.get("verification") or "") == "verifying"
    if waiting and (not state or stopped_by_admin(state, row.get("robot_reason"))):
        return "starts after MT5 login"
    if not state and _robot_state(row) != "RUNNING":
        return "waiting for the customer to press Start"
    return {
        "RUNNING": "running",
        "PAUSED": "paused by the customer",
        "EMERGENCY_STOPPED": "emergency stop",
        "STOPPED": (
            "stopped by admin"
            if stopped_by_admin(state, row.get("robot_reason"))
            else "stopped by the customer"
        ),
    }.get(_robot_state(row), _robot_state(row).lower())


def _mask(account: Any) -> str:
    s = str(account or "")
    return s if len(s) <= 4 else "•" * (len(s) - 4) + s[-4:]


def recent_audit(
    *, user_id: UUID | None = None, limit: int = 30, fetch: Any | None = None
) -> list[dict[str, Any]]:
    if fetch is None:
        fetch = _db()[0]
    rows = fetch(
        """
        SELECT l.action, l.resource_type, l.resource_id, l.message, l.occurred_at,
               l.metadata->>'actor_email' AS actor_email,
               l.metadata->>'target_user_id' AS target_user_id
          FROM public.audit_logs l
         WHERE (l.metadata->>'admin_portal') = 'true'
           AND ($1::text IS NULL OR l.metadata->>'target_user_id' = $1::text)
         ORDER BY l.occurred_at DESC
         LIMIT $2
        """,
        str(user_id) if user_id else None,
        max(1, min(int(limit), 200)),
    )
    return [
        {
            "action": r.get("action"),
            "resource_type": r.get("resource_type"),
            "message": r.get("message"),
            "actor": r.get("actor_email"),
            "at": _iso(r.get("occurred_at")),
        }
        for r in rows
    ]


# ------------------------------------------------------------------ writes


def _stop_robots_sql(
    user_id: str, actor: Actor, note: str
) -> list[tuple[str, tuple[Any, ...]]]:
    """Set every robot of the user to STOPPED (no new entries)."""
    return [
        (
            """
            INSERT INTO public.robot_account_controls
                (broker_account_id, user_id, state, reason, updated_by, updated_at)
            SELECT a.id, a.user_id, 'STOPPED', $2, $3::uuid, now()
              FROM public.broker_accounts a
             WHERE a.user_id = $1::uuid
            ON CONFLICT (broker_account_id) DO UPDATE
               SET state = 'STOPPED', reason = EXCLUDED.reason,
                   updated_by = EXCLUDED.updated_by, updated_at = now()
            """,
            (user_id, note[:300], str(actor.user_id)),
        )
    ]


def _resume_robots_sql(
    fetch: Any, user_id: str, actor: Actor
) -> list[tuple[str, tuple[Any, ...]]]:
    """Robots that ran until the user was suspended run again.

    A robot the customer stopped or paused, and a broker an admin disconnected,
    stay as they are.
    """
    rows = fetch(
        """
        SELECT c.broker_account_id
          FROM public.robot_account_controls c
          JOIN public.broker_accounts a ON a.id = c.broker_account_id
         WHERE c.user_id = $1::uuid AND c.state = 'STOPPED'
           AND lower(a.status) = 'active'
           AND (c.reason LIKE 'Admin suspend:%'
                OR c.reason LIKE 'Admin deactivate:%')
           AND (SELECT e.state_after FROM public.robot_control_events e
                 WHERE e.broker_account_id = c.broker_account_id
                 ORDER BY e.created_at DESC LIMIT 1) = 'RUNNING'
        """,
        user_id,
    )
    return [
        (
            """
            UPDATE public.robot_account_controls
               SET state = 'RUNNING', reason = 'Resumed: user reactivated',
                   updated_by = $2::uuid, updated_at = now()
             WHERE broker_account_id = $1::uuid AND state = 'STOPPED'
            """,
            (str(r["broker_account_id"]), str(actor.user_id)),
        )
        for r in rows
    ]


def set_user_status(
    user_id: UUID, action: str, *, reason: str, actor: Actor, db: Any | None = None
) -> dict[str, Any]:
    if action not in STATUS_ACTIONS:
        raise AdminActionError("unknown_action", f"Unknown action {action}")
    fetch, _execute, tx = db or _db()
    note = _reason(reason)
    target = _target(fetch, user_id, actor)
    new_status, audit_action = STATUS_ACTIONS[action]
    before = str(target.get("status") or "").lower()
    if before == new_status:
        return {"user_id": str(user_id), "status": new_status, "changed": False}
    stmts: list[tuple[str, tuple[Any, ...]]] = [
        (
            """
            UPDATE public.users
               SET status = $2,
                   deactivated_at = CASE WHEN $2 = 'deactivated' THEN now()
                                         WHEN $2 = 'active' THEN NULL
                                         ELSE deactivated_at END,
                   updated_at = now()
             WHERE id = $1::uuid
            """,
            (str(user_id), new_status),
        )
    ]
    if new_status != "active":
        robots = fetch(
            "SELECT 1 FROM public.broker_accounts WHERE user_id = $1::uuid LIMIT 1",
            str(user_id),
        )
        if robots:
            stmts += _stop_robots_sql(str(user_id), actor, f"Admin {action}: {note}")
    else:
        stmts += _resume_robots_sql(fetch, str(user_id), actor)
    stmts.append(
        _audit_sql(
            actor,
            action=audit_action,
            resource_type="user",
            resource_id=str(user_id),
            message=f"{action} user {target.get('email')}: {note}",
            metadata={
                "target_user_id": str(user_id),
                "before": before,
                "after": new_status,
            },
        )
    )
    tx(stmts)
    logger.info(
        "admin_user_status", user_id=str(user_id), before=before, after=new_status
    )
    return {"user_id": str(user_id), "status": new_status, "changed": True}


def update_user(
    user_id: UUID,
    *,
    display_name: str | None,
    role: str | None,
    reason: str,
    actor: Actor,
    db: Any | None = None,
) -> dict[str, Any]:
    fetch, _execute, tx = db or _db()
    note = _reason(reason)
    target = _target(fetch, user_id, actor)
    changes: dict[str, Any] = {}
    if display_name is not None:
        name = display_name.strip()
        if not 1 <= len(name) <= 120:
            raise AdminActionError("invalid_name", "Name must be 1-120 characters.")
        if name != (target.get("display_name") or ""):
            changes["display_name"] = name
    if role is not None:
        r = role.strip().lower()
        if r not in ASSIGNABLE_ROLES:
            raise AdminActionError(
                "invalid_role", "Role can only be set to trader or viewer here.", 403
            )
        if r != str(target.get("role") or "").lower():
            changes["role"] = r
    if not changes:
        return {"user_id": str(user_id), "changed": False}
    tx(
        [
            (
                """
                UPDATE public.users
                   SET display_name = coalesce($2, display_name),
                       role = coalesce($3, role::text),
                       updated_at = now()
                 WHERE id = $1::uuid
                """,
                (str(user_id), changes.get("display_name"), changes.get("role")),
            ),
            _audit_sql(
                actor,
                action="update",
                resource_type="user",
                resource_id=str(user_id),
                message=f"update user {target.get('email')}: {note}",
                metadata={"target_user_id": str(user_id), "changes": changes},
            ),
        ]
    )
    return {"user_id": str(user_id), "changed": True, "changes": changes}


def set_access(
    user_id: UUID,
    feature: str,
    *,
    allowed: bool,
    reason: str,
    actor: Actor,
    db: Any | None = None,
) -> dict[str, Any]:
    if feature not in FEATURES:
        raise AdminActionError("unknown_feature", f"Unknown feature {feature}")
    fetch, _execute, tx = db or _db()
    note = _reason(reason)
    target = _target(fetch, user_id, actor)
    stmts: list[tuple[str, tuple[Any, ...]]] = []
    if allowed:
        # Restoring default access: remove the override row (if any).
        existing = fetch(
            "SELECT 1 FROM public.user_access_overrides "
            "WHERE user_id = $1::uuid AND feature = $2",
            str(user_id),
            feature,
        )
        if existing:
            stmts.append(
                (
                    "DELETE FROM public.user_access_overrides "
                    "WHERE user_id = $1::uuid AND feature = $2",
                    (str(user_id), feature),
                )
            )
    else:
        stmts.append(
            (
                """
                INSERT INTO public.user_access_overrides
                    (user_id, feature, allowed, reason, set_by, updated_at)
                VALUES ($1::uuid, $2, false, $3, $4::uuid, now())
                ON CONFLICT (user_id, feature) DO UPDATE
                   SET allowed = false, reason = EXCLUDED.reason,
                       set_by = EXCLUDED.set_by, updated_at = now()
                """,
                (str(user_id), feature, note, str(actor.user_id)),
            )
        )
        if feature == "robot_trading":
            robots = fetch(
                "SELECT 1 FROM public.broker_accounts WHERE user_id = $1::uuid LIMIT 1",
                str(user_id),
            )
            if robots:
                stmts += _stop_robots_sql(
                    str(user_id), actor, f"Access removed: {note}"
                )
    if not stmts:
        return {
            "user_id": str(user_id),
            "feature": feature,
            "allowed": True,
            "changed": False,
        }
    stmts.append(
        _audit_sql(
            actor,
            action="update" if allowed else "revoke",
            resource_type="user_access",
            resource_id=str(user_id),
            message=(
                f"{'restore' if allowed else 'remove'} {FEATURE_LABELS[feature]} "
                f"for {target.get('email')}: {note}"
            ),
            metadata={
                "target_user_id": str(user_id),
                "feature": feature,
                "allowed": allowed,
            },
        )
    )
    tx(stmts)
    clear_access_cache()
    return {
        "user_id": str(user_id),
        "feature": feature,
        "allowed": allowed,
        "changed": True,
    }


def _shown_status(raw: Any) -> str:
    status = str(raw or "").lower()
    return "disabled" if status == "inactive" else status


def broker_action(
    broker_account_id: UUID,
    action: str,
    *,
    reason: str,
    actor: Actor,
    db: Any | None = None,
) -> dict[str, Any]:
    """disable: stop using it (reversible); enable: allow again;
    remove: revoke the account and its stored credentials (permanent)."""
    if action not in BROKER_ACTIONS:
        raise AdminActionError("unknown_action", f"Unknown action {action}")
    fetch, _execute, tx = db or _db()
    note = _reason(reason)
    rows = fetch(
        "SELECT a.id, a.user_id, a.status, a.label, a.external_account_id, "
        "u.role::text AS role, u.email FROM public.broker_accounts a "
        "JOIN public.users u ON u.id = a.user_id WHERE a.id = $1::uuid",
        str(broker_account_id),
    )
    if not rows:
        raise AdminActionError("broker_not_found", "Broker account not found", 404)
    acc = rows[0]
    if str(acc.get("role") or "").lower() in PRIVILEGED_ROLES:
        raise AdminActionError(
            "privileged_target",
            "The owner's live broker cannot be changed from the admin portal.",
            403,
        )
    # Stored as "inactive": the table only allows pending/active/inactive/revoked,
    # and "disabled" made every Disconnect fail.
    before = _shown_status(acc.get("status"))
    if before == "revoked":
        raise AdminActionError(
            "already_removed", "This broker account was already removed.", 409
        )
    target_status = {"disable": "disabled", "enable": "active", "remove": "revoked"}[
        action
    ]
    if before == target_status:
        return {
            "broker_account_id": str(broker_account_id),
            "status": before,
            "changed": False,
        }
    if action == "enable" and before != "disabled":
        raise AdminActionError(
            "not_disabled", "Only a disabled broker can be enabled.", 409
        )
    now = datetime.now(UTC).isoformat()
    meta = (
        {"admin_note": note[:200], "selected": "false", "assignment": "disconnected"}
        if action != "enable"
        else {
            "admin_note": "",
            "selected": "true",
            "assignment": "pending_terminal",
            "submitted_at": now,  # joins the end of the waiting line
        }
    )
    stmts: list[tuple[str, tuple[Any, ...]]] = [
        (
            """
            UPDATE public.broker_accounts
               SET status = $2,
                   metadata = coalesce(metadata, '{}'::jsonb) || $3::jsonb,
                   updated_at = now()
             WHERE id = $1::uuid
            """,
            (
                str(broker_account_id),
                "inactive" if target_status == "disabled" else target_status,
                json.dumps(meta),
            ),
        )
    ]
    if action == "remove":
        stmts.append(
            (
                """
                UPDATE public.broker_credentials
                   SET status = 'revoked', updated_at = now()
                 WHERE broker_account_id = $1::uuid AND status <> 'revoked'
                """,
                (str(broker_account_id),),
            )
        )
    if action in {"disable", "remove"}:
        stmts.append(
            (
                """
                INSERT INTO public.robot_account_controls
                    (broker_account_id, user_id, state, reason, updated_by, updated_at)
                VALUES ($1::uuid, $2::uuid, 'STOPPED', $3, $4::uuid, now())
                ON CONFLICT (broker_account_id) DO UPDATE
                   SET state = 'STOPPED', reason = EXCLUDED.reason,
                       updated_by = EXCLUDED.updated_by, updated_at = now()
                """,
                (
                    str(broker_account_id),
                    str(acc["user_id"]),
                    f"Admin {action}: {note}"[:300],
                    str(actor.user_id),
                ),
            )
        )
    stmts.append(
        _audit_sql(
            actor,
            action={"disable": "deactivate", "enable": "activate", "remove": "revoke"}[
                action
            ],
            resource_type="broker_account",
            resource_id=str(broker_account_id),
            message=(
                f"{action} broker {acc.get('label')} for {acc.get('email')}: {note}"
            ),
            metadata={
                "target_user_id": str(acc["user_id"]),
                "before": before,
                "after": target_status,
            },
        )
    )
    _run_tx_tolerant(tx, stmts)
    logger.info(
        "admin_broker_action",
        broker_account_id=str(broker_account_id),
        action=action,
        before=before,
        after=target_status,
    )
    return {
        "broker_account_id": str(broker_account_id),
        "status": target_status,
        "changed": True,
    }


def _run_tx_tolerant(tx: Any, stmts: list[tuple[str, tuple[Any, ...]]]) -> None:
    """Credentials may already be revoked (0 rows): run without that update."""
    from app.infrastructure.persistence.direct_postgres import TransactionNoRow

    try:
        tx(stmts)
    except TransactionNoRow:
        tx([s for s in stmts if "broker_credentials" not in s[0]])


# --------------------------------------------------------- enforcement


_ACCESS_CACHE: dict[tuple[str, str], tuple[float, bool]] = {}
_ACCESS_TTL_S = 15.0


def clear_access_cache() -> None:
    _ACCESS_CACHE.clear()


def feature_allowed(
    user_id: UUID | str, feature: str, *, fetch: Any | None = None
) -> bool:
    """False only when an admin removed this feature for the user.

    Unknown (storage unreadable) → allowed, so an outage never locks out
    paying customers; billing/subscription checks still apply separately.
    """
    import time

    key = (str(user_id), feature)
    now = time.monotonic()
    hit = _ACCESS_CACHE.get(key)
    if hit and hit[0] > now:
        return hit[1]
    try:
        if fetch is None:
            from app.infrastructure.persistence.direct_postgres import (
                direct_postgres_available,
                fetch as _fetch,
            )

            if not direct_postgres_available():
                return True
            fetch = _fetch
        rows = fetch(
            "SELECT allowed FROM public.user_access_overrides "
            "WHERE user_id = $1::uuid AND feature = $2",
            str(user_id),
            feature,
        )
        allowed = not rows or bool(rows[0].get("allowed"))
    except Exception:
        logger.exception("feature_access_read_failed", feature=feature)
        return True
    _ACCESS_CACHE[key] = (now + _ACCESS_TTL_S, allowed)
    return allowed
