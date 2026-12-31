"""Start the robot by itself once MT5 has verified a customer's account.

The customer agrees on the connect form ("start the robot when MT5 accepts this
account"); the agreement is stored for the account type they connected
(``metadata.auto_start`` = ``demo`` or ``live``). A demo account without a stored
answer starts too (no money at risk). A live account never starts unless the
customer ticked it for a live account: a login entered as demo that MT5 reports
as real money waits for Start.

A robot that an admin stopped (Disconnect) runs again by itself once the account
is enabled and MT5 has verified it, if it was running before. A robot the
customer stopped or paused is left alone. Nothing here skips a check: a plan (or
the demo trial) is still required, and every order is checked again on the
server before it is sent.
"""

from __future__ import annotations

import json
from typing import Any
from uuid import UUID

from core.logging import get_logger

logger = get_logger(__name__)

STARTED = "started"
ALREADY_SET = "already_set"
NEEDS_START = "needs_customer_start"
NEEDS_PLAN = "needs_plan"
TRIAL_ACCOUNT_USED = "trial_account_used"
UNAVAILABLE = "unavailable"

_REASON = "Started automatically after MT5 verified the account"
# Written by the admin portal ("Admin disable: ...", "Admin suspend: ...").
ADMIN_STOP_PREFIX = "Admin "


def stopped_by_admin(state: Any, reason: Any) -> bool:
    return str(state or "") == "STOPPED" and str(reason or "").startswith(
        ADMIN_STOP_PREFIX
    )


def customer_agreed(metadata: Any, environment: str) -> bool:
    if isinstance(metadata, str):
        try:
            metadata = json.loads(metadata)
        except ValueError:
            metadata = {}
    answer = str((metadata or {}).get("auto_start") or "").strip().lower()
    env = (environment or "").strip().lower()
    if env == "demo":
        return answer != "off"
    return env == "live" and answer == "live"


def auto_start_after_verification(
    *,
    broker_account_id: UUID | str,
    user_id: UUID | str,
    environment: str,
    dp: Any | None = None,
) -> str:
    """Never raises: a problem here must not undo the verification."""
    try:
        return _auto_start(str(broker_account_id), str(user_id), environment, dp)
    except Exception:
        logger.exception("robot_auto_start_failed")
        return UNAVAILABLE


def _auto_start(account_id: str, user_id: str, environment: str, dp: Any) -> str:
    if dp is None:
        from app.infrastructure.persistence import direct_postgres

        if not direct_postgres.direct_postgres_available():
            return UNAVAILABLE
        dp = direct_postgres
    env = (environment or "").strip().lower()
    rows = dp.fetch(
        """
        SELECT a.server, a.external_account_id, a.metadata,
               c.state AS control_state, c.reason AS control_reason,
               (SELECT e.state_after FROM public.robot_control_events e
                 WHERE e.broker_account_id = a.id
                 ORDER BY e.created_at DESC LIMIT 1) AS customer_choice
          FROM public.broker_accounts a
          LEFT JOIN public.robot_account_controls c ON c.broker_account_id = a.id
         WHERE a.id = $1::uuid AND a.user_id = $2::uuid
           AND lower(a.status) = 'active'
        """,
        account_id,
        user_id,
    )
    if not rows:
        return UNAVAILABLE
    row = rows[0]
    state = row.get("control_state")
    if state and not stopped_by_admin(state, row.get("control_reason")):
        return ALREADY_SET
    # Admin stops are not control events: the last event is the customer's own.
    choice = str(row.get("customer_choice") or "")
    if choice and choice != "RUNNING":
        return ALREADY_SET
    if choice != "RUNNING" and not customer_agreed(row.get("metadata"), env):
        return NEEDS_START

    from app.application.services import demo_trial
    from app.application.services.entitlements import check_trading_entitlement

    uid = UUID(user_id)
    ent = check_trading_entitlement(user_id=uid, environment=env)
    if not ent.allowed and env == "demo":
        try:
            if demo_trial.status(user_id).get("state") == "available":
                demo_trial.start(user_id)
                ent = check_trading_entitlement(user_id=uid, environment=env)
        except demo_trial.TrialError:
            pass
    if not ent.allowed:
        return NEEDS_PLAN
    if ent.source == "trial" and not demo_trial.claim_account(
        user_id, str(row["server"] or ""), str(row["external_account_id"] or "")
    ):
        return TRIAL_ACCOUNT_USED
    dp.execute_transaction(
        [
            (
                """
                INSERT INTO public.robot_account_controls
                    (broker_account_id, user_id, state, reason, updated_by, updated_at)
                VALUES ($1::uuid, $2::uuid, 'RUNNING', $3, $2::uuid, now())
                ON CONFLICT (broker_account_id) DO UPDATE
                   SET state = 'RUNNING', reason = EXCLUDED.reason,
                       updated_by = EXCLUDED.updated_by, updated_at = now()
                 WHERE public.robot_account_controls.state = 'STOPPED'
                   AND public.robot_account_controls.reason LIKE 'Admin %'
                """,
                (account_id, user_id, _REASON),
            ),
            (
                """
                INSERT INTO public.robot_control_events
                    (broker_account_id, user_id, action, state_before, state_after,
                     reason, actor_id, readiness)
                VALUES ($1::uuid, $2::uuid, 'start', 'STOPPED', 'RUNNING', $3,
                        $2::uuid, $4::jsonb)
                """,
                (
                    account_id,
                    user_id,
                    _REASON,
                    json.dumps({"source": "mt5_verification", "environment": env}),
                ),
            ),
        ]
    )
    logger.info("robot_auto_started", broker_account_id=account_id, environment=env)
    return STARTED
