"""Automatic assignment of customer broker accounts to free worker slots.

A customer who connects an MT5 account in Broker Accounts gets the next free
isolated slot on the existing Windows host, oldest connection first. Only
accounts with active vault credentials qualify. An account already bound to a
worker is never assigned twice. When every slot is busy the account waits
(queued) — slots are never shared and capacity is never exceeded.

Verification of a new login (read-only) gets a slot for any account type.
Keeping a slot for TRADING needs an environment in QF_AUTO_ASSIGN_ENVIRONMENTS
(default demo and live; live orders also
need the platform live switch) and a paid plan, or an active
free demo trial on a demo account.
"""

from __future__ import annotations

import os
from typing import Any
from uuid import UUID

from core.logging import get_logger

logger = get_logger(__name__)


def allowed_environments() -> tuple[str, ...]:
    raw = os.environ.get("QF_AUTO_ASSIGN_ENVIRONMENTS", "demo,live")
    envs = tuple(e.strip().lower() for e in raw.split(",") if e.strip())
    return tuple(e for e in envs if e in {"demo", "live"})


def next_unassigned_account(
    *,
    taken_account_ids: set[str],
    fetch: Any | None = None,
    taken_user_ids: set[str] | None = None,
) -> tuple[UUID, UUID] | None:
    """(user_id, broker_account_id) of the oldest eligible unbound account.

    One active worker per user (the provisioner enforces it): an account whose
    owner already has a worker waits until that worker is released, instead
    of being handed to a slot that would alias the existing worker.
    """
    envs = allowed_environments()
    if not envs:
        return None
    if fetch is None:
        from app.infrastructure.persistence.direct_postgres import (
            direct_postgres_available,
            fetch as _fetch,
        )

        if not direct_postgres_available():
            return None
        fetch = _fetch
    try:
        rows = fetch(
            """
            SELECT a.id, a.user_id
              FROM public.broker_accounts a
             WHERE lower(a.status) = 'active'
               AND EXISTS (
                     SELECT 1 FROM public.broker_credentials c
                      WHERE c.broker_account_id = a.id
                        AND lower(c.credential_type) = 'password'
                        AND coalesce(lower(c.status), 'active') = 'active')
               -- The owner/admin account runs on the shared platform
               -- terminal; a worker must never log into it.
               AND NOT EXISTS (
                     SELECT 1 FROM public.users u
                      WHERE u.id = a.user_id
                        AND (lower(u.role::text) IN ('owner', 'admin')
                             OR lower(coalesce(u.status::text, 'active'))
                                IN ('suspended', 'deactivated')))
               -- A slot is used either to verify a new connection, or to
               -- trade for a paying subscriber. A verified account without
               -- an active subscription stays "connected" in the UI but
               -- does not hold a terminal other customers need.
               -- Verifying a new login (read-only) works for any account
               -- type, so real-account customers are never stuck waiting.
               -- Trading needs an allowed environment and either a paid
               -- plan or, on a demo account, an active free demo trial.
               AND (
                     coalesce(a.metadata->>'verification', '') <> 'connected'
                  OR (lower(a.environment) = ANY($1::text[])
                      AND (EXISTS (
                             SELECT 1 FROM public.licenses l
                              WHERE l.user_id = a.user_id
                                AND lower(l.status) = 'active'
                                AND (l.expires_at IS NULL OR l.expires_at > now()))
                        OR (lower(a.environment) = 'demo'
                            AND EXISTS (
                             SELECT 1 FROM public.demo_trials t
                              WHERE t.user_id = a.user_id::text
                                AND t.expires_at > now())))))
             -- Longest wait first. Reconnecting joins the end of the line.
             ORDER BY coalesce(nullif(a.metadata->>'submitted_at', '')::timestamptz,
                               a.created_at)
             LIMIT 200
            """,
            list(envs),
        )
    except Exception:
        logger.exception("auto_assign_query_failed")
        return None
    busy_users = taken_user_ids or set()
    for r in rows:
        if str(r["id"]) in taken_account_ids or str(r["user_id"]) in busy_users:
            continue
        return UUID(str(r["user_id"])), UUID(str(r["id"]))
    return None


def account_still_active(
    broker_account_id: UUID | str, *, fetch: Any | None = None
) -> bool:
    """False once the account is revoked/removed or admin-disabled (its slot
    must be freed).

    Unknown (storage unreadable) counts as active so a read failure never
    tears down a working customer session.
    """
    if fetch is None:
        from app.infrastructure.persistence.direct_postgres import (
            direct_postgres_available,
            fetch as _fetch,
        )

        if not direct_postgres_available():
            return True
        fetch = _fetch
    try:
        rows = fetch(
            "SELECT status FROM public.broker_accounts WHERE id = $1::uuid",
            str(broker_account_id),
        )
    except Exception:
        logger.exception("account_active_check_failed")
        return True
    if not rows:
        return False
    # Revoked (removed) or disabled by an admin: free the slot.
    return str(rows[0].get("status") or "").lower() not in {
        "revoked",
        "inactive",
        "disabled",
    }


def finished_accounts(
    account_ids: set[str], *, fetch: Any | None = None
) -> list[tuple[str, bool]]:
    """(account id, was verified) of bound accounts that must give up their slot:
    disconnected or removed, or verified with no plan or demo trial left.

    A read problem returns nothing, so it never interrupts a working customer.
    """
    ids = sorted(account_ids)
    if not ids:
        return []
    if fetch is None:
        from app.infrastructure.persistence.direct_postgres import (
            direct_postgres_available,
            fetch as _fetch,
        )

        if not direct_postgres_available():
            return []
        fetch = _fetch
    from app.application.services.entitlements import check_trading_entitlement

    out: list[tuple[str, bool]] = []
    try:
        rows = fetch(
            "SELECT id, user_id, lower(status) AS status, environment, "
            "metadata->>'verification' AS verification "
            "FROM public.broker_accounts WHERE id = ANY($1::uuid[])",
            ids,
        )
        for r in rows:
            if str(r["status"]) != "active":
                out.append((str(r["id"]), False))
                continue
            if str(r.get("verification") or "") != "connected":
                continue
            ent = check_trading_entitlement(
                user_id=UUID(str(r["user_id"])),
                environment=str(r.get("environment") or "") or None,
            )
            if not ent.allowed and ent.reason in {
                "SUBSCRIPTION_INACTIVE",
                "ACCOUNT_SUSPENDED",
            }:
                out.append((str(r["id"]), True))
    except Exception:
        logger.exception("finished_accounts_check_failed")
        return []
    return out


def accounts_awaiting_answer(
    account_ids: set[str], *, fetch: Any | None = None
) -> list[str]:
    """Of these accounts, the ones whose owner still sees "verifying"."""
    if not account_ids:
        return []
    if fetch is None:
        from app.infrastructure.persistence.direct_postgres import fetch as _fetch

        fetch = _fetch
    try:
        rows = fetch(
            "SELECT id FROM public.broker_accounts WHERE id = ANY($1::uuid[]) "
            "AND lower(status) = 'active' "
            "AND metadata->>'verification' = 'verifying'",
            sorted(account_ids),
        )
    except Exception:
        logger.exception("awaiting_answer_check_failed")
        return []
    return [str(r["id"]) for r in rows]


def queue_depth(*, taken_account_ids: set[str], fetch: Any | None = None) -> int:
    """Eligible accounts still waiting for a slot (for capacity monitoring)."""
    count = 0
    seen = set(taken_account_ids)
    while True:
        nxt = next_unassigned_account(
            taken_account_ids=seen, fetch=fetch, taken_user_ids=set()
        )
        if nxt is None:
            return count
        seen.add(str(nxt[1]))
        count += 1
        if count > 200:
            return count
