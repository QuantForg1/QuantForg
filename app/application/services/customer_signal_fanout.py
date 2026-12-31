"""Send each robot signal to customers' own MT5 accounts.

When the trend strategy produces a valid signal, one delivery job is queued per
customer account that is ready: MT5 verified the login, the customer pressed
Start in Robot control, and the account is not the owner's. The account's
worker then claims the job, the server re-checks everything at order time
(subscription or free demo trial, demo/live switch, robot state, risk %
sizing from the account's own equity, daily loss, signal age) and only then
sends the order on that account.

Owner switch: MULTI_ACCOUNT_DISPATCH_ENABLED (Railway). Live accounts also
need MULTI_ACCOUNT_LIVE_SUBMIT_ENABLED and the Live Trading switch; nothing
here changes those.
"""

from __future__ import annotations

import os
from decimal import Decimal
from typing import Any
from uuid import UUID

from core.logging import get_logger

logger = get_logger(__name__)

_TARGETS_SQL = """
SELECT a.id::text AS broker_account_id, a.user_id::text AS user_id
  FROM public.broker_accounts a
  JOIN public.robot_account_controls r
    ON r.broker_account_id = a.id AND r.user_id = a.user_id
  JOIN public.users u ON u.id = a.user_id
 WHERE a.status <> 'revoked'
   AND coalesce(a.metadata->>'verification', '') = 'connected'
   AND upper(r.state) = 'RUNNING'
   AND lower(coalesce(u.role::text, 'user')) NOT IN ('owner', 'admin')
   AND lower(coalesce(u.status::text, 'active')) = 'active'
"""


def ready_targets() -> list[tuple[UUID, UUID]]:
    """(user_id, broker_account_id) for every account ready to receive signals."""
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return []
    from app.infrastructure.persistence.direct_postgres import (
        direct_postgres_available,
        fetch,
    )

    if not direct_postgres_available():
        return []
    return [
        (UUID(str(r["user_id"])), UUID(str(r["broker_account_id"])))
        for r in fetch(_TARGETS_SQL)
    ]


def fan_out_signal(
    *,
    signal_key: str,
    symbol: str,
    side: str,
    entry: Decimal,
    stop_loss: Decimal,
    take_profit: Decimal,
    timeframe: str,
    targets: list[tuple[UUID, UUID]] | None = None,
    settings: Any | None = None,
) -> dict[str, Any]:
    """Queue one job per ready customer account. Idempotent per signal key."""
    from app.application.services.multi_account_dispatch_dry_run import DispatchTarget
    from app.application.services.multi_account_dispatch_queue import (
        get_durable_dispatch_queue,
    )
    from app.application.services.multi_account_eligibility_service import (
        AccountReadiness,
        WorkerReadiness,
    )
    from app.domain.multi_account.feature_gates import multi_account_dispatch_allowed
    from app.domain.multi_account.signal_dispatch import CentralSignalIntent

    if not multi_account_dispatch_allowed(settings):
        return {"queued": 0, "skipped": "dispatch_disabled"}
    rows = ready_targets() if targets is None else targets
    if not rows:
        return {"queued": 0, "skipped": "no_ready_accounts"}
    sd = "BUY" if side.lower() in {"buy", "long", "1"} else "SELL"
    signal = CentralSignalIntent.create(
        symbol=symbol,
        side=sd,
        quality=80,
        entry=entry,
        stop_loss=stop_loss,
        take_profit=take_profit,
        strategy_id="trend_following",
        trace_id=signal_key,
        idempotency_key=f"trend:{signal_key}",
        metadata={"source": "trend_live_executor", "timeframe": timeframe},
    )
    plan_targets = [
        DispatchTarget(
            user_id=user_id,
            broker_account_id=account_id,
            # None = the customer's own saved risk preferences (strictest of
            # owner, admin and customer limits).
            proposal=None,
            account=AccountReadiness(
                status="active", ownership_verified=True, user_id=user_id
            ),
            # The worker's own readiness is re-checked when it claims the job.
            worker=WorkerReadiness(present=True, ready=True),
        )
        for user_id, account_id in rows
    ]
    queue = get_durable_dispatch_queue()
    _plan, jobs = queue.plan_and_enqueue(
        signal=signal, targets=plan_targets, settings=settings
    )
    queued = sum(
        1 for j in jobs if str(getattr(j.state, "value", j.state)).upper() == "QUEUED"
    )
    if queued:
        from app.application.services import worker_wakeup

        worker_wakeup.wake()
    logger.info(
        "customer_signal_fanout",
        signal_key=signal_key,
        targets=len(plan_targets),
        queued=queued,
    )
    return {"queued": queued, "targets": len(plan_targets), "jobs": len(jobs)}
