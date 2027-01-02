"""Authenticated MT5 Windows worker ↔ Railway control-plane APIs (Phase 1C).

Every route requires ``Authorization: Bearer <WORKER_SERVICE_TOKEN>``.
Outbound HTTPS from Windows only — no inbound Windows ports.
Passwords are never accepted or returned on these routes.
LIVE multi-account submit remains off.
"""

from __future__ import annotations

import asyncio
from decimal import Decimal
from types import SimpleNamespace
from typing import Annotated, Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from app.application.services import worker_wakeup
from app.application.services.multi_account_dispatch_dry_run import DispatchTarget
from app.application.services.multi_account_dispatch_queue import (
    get_durable_dispatch_queue,
)
from app.application.services.multi_account_eligibility_service import (
    AccountReadiness,
    WorkerReadiness,
)
from app.application.services.multi_account_ops_service import owner_ops_snapshot
from app.domain.exceptions.auth import AuthorizationError
from app.domain.exceptions.base import NotFoundError
from app.domain.institutional_trading.owner_live_limits import (
    OWNER_DAILY_LOSS_PCT,
    OWNER_MAX_AGGREGATE_OPEN_RISK_PCT,
    OWNER_MAX_PLANNED_RISK_PCT,
)
from app.domain.multi_account.effective_risk import RiskSettingProposal
from app.domain.multi_account.feature_gates import multi_account_live_submit_allowed
from app.domain.multi_account.signal_dispatch import CentralSignalIntent
from app.presentation.dependencies.mt5_workers import WorkerApi, WorkerAuth
from app.presentation.schemas.mt5_workers import (
    DispatchAckRequest,
    DispatchClaimRequest,
    DispatchDemoEnqueueRequest,
    DispatchExecuteAuthorizeRequest,
    DispatchExecutionResultRequest,
    DispatchFailRequest,
    DispatchLabEnqueueRequest,
    LabAttestAssignmentRequest,
    WorkerHealthRequest,
    WorkerHeartbeatRequest,
    WorkerHostRegisterRequest,
    WorkerIdRequest,
    WorkerJournalRequest,
    WorkerRegisterRequest,
    WorkerVerificationReport,
)
from core.config.settings import AppEnvironment, get_settings

router = APIRouter(prefix="/mt5-workers", tags=["mt5-workers"])


@router.post("/hosts/register")
async def register_host(
    body: WorkerHostRegisterRequest,
    _: WorkerAuth,
    api: WorkerApi,
) -> dict[str, Any]:
    return {
        "ok": True,
        **api.ensure_host(
            host_code=body.host_code,
            max_terminals=body.max_terminals,
            region=body.region,
        ),
    }


@router.post("/register")
async def register_worker(
    body: WorkerRegisterRequest,
    _: WorkerAuth,
    api: WorkerApi,
) -> dict[str, Any]:
    return api.register(
        host_code=body.host_code,
        slot_id=body.slot_id,
        platform=body.platform,
        max_terminals=body.max_terminals,
        user_id=body.user_id,
        broker_account_id=body.broker_account_id,
    )


@router.get("/slots/{host_code}")
async def slot_map(
    host_code: str,
    _: WorkerAuth,
    api: WorkerApi,
    wait: Annotated[float, Query(ge=0, le=25)] = 0.0,
    seen: Annotated[str, Query(max_length=40)] = "",
) -> dict[str, Any]:
    """Slots of a host. With ``wait`` it answers when something changed.

    The database is read in a thread and only once per answer.
    """
    if wait and seen:
        await worker_wakeup.wait_for_change(seen, wait)
    version = worker_wakeup.version()  # before reading: no change is missed
    out = await asyncio.to_thread(api.slot_map, host_code=host_code)
    return {**out, "version": version}


@router.get("/assignments/{worker_id}")
async def get_assignment(
    worker_id: UUID,
    _: WorkerAuth,
    api: WorkerApi,
) -> dict[str, Any]:
    return api.get_assignment(worker_id)


@router.post("/heartbeat")
async def worker_heartbeat(
    body: WorkerHeartbeatRequest,
    _: WorkerAuth,
    api: WorkerApi,
) -> dict[str, Any]:
    out = api.heartbeat(
        worker_id=body.worker_id,
        slot_id=body.slot_id,
        lifecycle=body.lifecycle,
        ready=body.ready,
    )
    if body.account:
        await asyncio.to_thread(
            api.record_account_balance, body.worker_id, body.account
        )
    return out


@router.post("/journal")
async def worker_journal(
    body: WorkerJournalRequest,
    _: WorkerAuth,
    api: WorkerApi,
) -> dict[str, Any]:
    """Display only: these trades never reach risk, sizing or dispatch."""
    return await asyncio.to_thread(api.record_journal, body.worker_id, body.report)


@router.post("/health")
async def worker_health(
    body: WorkerHealthRequest,
    _: WorkerAuth,
    api: WorkerApi,
) -> dict[str, Any]:
    return api.report_health(
        worker_id=body.worker_id,
        cpu_percent=body.cpu_percent,
        ram_percent=body.ram_percent,
        disk_percent=body.disk_percent,
        healthy=body.healthy,
        details=body.details,
    )


@router.post("/release")
async def release_worker(
    body: WorkerIdRequest,
    _: WorkerAuth,
    api: WorkerApi,
) -> dict[str, Any]:
    return api.release(worker_id=body.worker_id)


@router.post("/revoke")
async def revoke_worker(
    body: WorkerIdRequest,
    _: WorkerAuth,
    api: WorkerApi,
) -> dict[str, Any]:
    return api.revoke(worker_id=body.worker_id)


@router.post("/reconnect")
async def reconnect_worker(
    body: WorkerIdRequest,
    _: WorkerAuth,
    api: WorkerApi,
) -> dict[str, Any]:
    return api.reconnect(worker_id=body.worker_id)


@router.post("/stale/scan")
async def scan_stale_workers(
    _: WorkerAuth,
    api: WorkerApi,
) -> dict[str, Any]:
    return api.scan_stale()


@router.post("/credentials/authorize")
async def authorize_credentials(
    body: WorkerIdRequest,
    _: WorkerAuth,
    api: WorkerApi,
) -> dict[str, Any]:
    """Assignment check only — never returns decrypted passwords."""
    return api.authorize_credentials(worker_id=body.worker_id)


@router.post("/credentials/claim")
async def claim_sealed_credentials(
    body: WorkerIdRequest,
    _: WorkerAuth,
    api: WorkerApi,
) -> dict[str, Any]:
    """Issue opaque sealed envelope for assigned worker. No plaintext password field."""
    return api.claim_sealed_credentials(worker_id=body.worker_id)


@router.post("/verification/report")
async def report_verification(
    body: WorkerVerificationReport,
    _: WorkerAuth,
    api: WorkerApi,
) -> dict[str, Any]:
    """Accept redacted Windows MT5 verification evidence. Never accepts passwords."""
    return api.report_verification(body.model_dump())


@router.get("/ops/summary")
async def worker_ops_summary(
    _: WorkerAuth,
    api: WorkerApi,
) -> dict[str, Any]:
    """Worker + verification + Phase 7 owner ops snapshot (no passwords)."""
    worker_summary = api.ops_summary()
    snap = owner_ops_snapshot(worker_summary=worker_summary)
    # Preserve legacy worker summary keys while adding Phase 7 aggregates.
    return {
        **worker_summary,
        **snap,
        "live_submit_allowed": False,
    }


@router.post("/dispatch/claim")
async def dispatch_claim(
    body: DispatchClaimRequest,
    _: WorkerAuth,
    api: WorkerApi,
) -> dict[str, Any]:
    """Claim next queued delivery job for this worker's assigned account.

    Delivery only — never invokes OMS / order_send. LIVE submit stays off.
    Claim is bound to the registered worker assignment (no body spoofing).
    """
    try:
        worker = api.require_worker(body.worker_id)
    except AuthorizationError as exc:
        code = getattr(exc, "code", None) or "worker_unauthorized"
        return {"ok": False, "error": code}
    assigned_ok = (
        worker.user_id == body.user_id
        and worker.broker_account_id == body.broker_account_id
    )
    if not assigned_ok:
        return {
            "ok": False,
            "error": "assignment_mismatch",
            "live_submit_allowed": False,
        }
    queue = get_durable_dispatch_queue()
    job = queue.claim_next(
        worker_id=body.worker_id,
        user_id=worker.user_id,
        broker_account_id=worker.broker_account_id,
    )
    if job is None:
        return {"ok": True, "job": None, "live_submit_allowed": False}
    from app.application.services.multi_account_oms_authorization import (
        preview_oms_authorization,
    )
    from app.domain.multi_account.feature_gates import (
        multi_account_live_submit_allowed,
    )

    public_job = job.to_public_dict()
    payload = public_job.get("payload") or {}
    worker_status = worker.public_status()
    oms_preview = preview_oms_authorization(
        user_id=worker.user_id,
        broker_account_id=worker.broker_account_id,
        symbol=payload.get("symbol") or payload.get("broker_symbol"),
        side=payload.get("side") or payload.get("action"),
        volume=payload.get("volume") or payload.get("lot") or payload.get("lots"),
        stop_loss=payload.get("stop_loss") or payload.get("sl"),
        worker_dispatch_ready=bool(worker_status.get("dispatch_ready")),
        ownership_verified=True,
        account_environment=str(payload.get("account_environment") or ""),
    )
    return {
        "ok": True,
        "job": public_job,
        "live_submit_allowed": False,
        "live_submit_flag": multi_account_live_submit_allowed(),
        "delivery_suppressed": True,
        "oms_authorization": oms_preview.to_public_dict(),
        "order_send": False,
    }


@router.post("/dispatch/ack")
async def dispatch_ack(
    body: DispatchAckRequest,
    _: WorkerAuth,
) -> dict[str, Any]:
    """Acknowledge delivery (not broker fill). No order_send."""
    queue = get_durable_dispatch_queue()
    try:
        job = queue.acknowledge(
            intent_id=body.intent_id,
            worker_id=body.worker_id,
            detail=body.detail,
        )
    except KeyError:
        return {"ok": False, "error": "intent_not_found"}
    except PermissionError:
        return {"ok": False, "error": "lease_owner_mismatch"}
    except TimeoutError:
        return {"ok": False, "error": "lease_expired"}
    return {
        "ok": True,
        "job": job.to_public_dict(),
        "live_submit_allowed": False,
        "broker_fill": False,
        "note": "delivery_ack_is_not_broker_execution",
    }


@router.post("/dispatch/execute-authorize")
async def dispatch_execute_authorize(
    body: DispatchExecuteAuthorizeRequest,
    _: WorkerAuth,
    api: WorkerApi,
) -> dict[str, Any]:
    """Authorize OMS execution for a claimed intent. Does not order_send."""
    from app.application.services.multi_account_oms_execution import (
        authorize_worker_execution,
    )

    try:
        worker = api.require_worker(body.worker_id)
    except AuthorizationError as exc:
        return {
            "ok": False,
            "error": getattr(exc, "code", None) or "worker_unauthorized",
            "order_send_allowed": False,
        }
    queue = get_durable_dispatch_queue()
    job = queue.get(body.intent_id)
    if job is None:
        return {"ok": False, "error": "intent_not_found", "order_send_allowed": False}
    if job.lease_owner_worker_id != body.worker_id:
        return {
            "ok": False,
            "error": "lease_owner_mismatch",
            "order_send_allowed": False,
        }
    if (
        job.user_id != worker.user_id
        or job.broker_account_id != worker.broker_account_id
    ):
        return {
            "ok": False,
            "error": "assignment_mismatch",
            "order_send_allowed": False,
        }
    # Already terminal / uncertain → never re-arm order_send.
    if job.state.value in {"filled", "rejected", "unknown"}:
        payload = dict(job.payload or {})
        return {
            "ok": False,
            "error": "intent_terminal",
            "state": job.state.value,
            "order_send_allowed": False,
            "order_send": False,
            "retry_order_send_allowed": bool(payload.get("retry_order_send_allowed")),
            "order_send_uncertain": bool(payload.get("order_send_uncertain")),
            "live_submit_allowed": False,
        }
    auth = authorize_worker_execution(
        worker=worker,
        intent_id=body.intent_id,
        job_payload=dict(job.payload or {}),
        job_user_id=job.user_id,
        job_broker_account_id=job.broker_account_id,
        job_idempotency_key=job.idempotency_key,
        account_environment=body.account_environment,
        account_snapshot=body.account_snapshot,
    )
    if auth.order_send_allowed:
        try:
            queue.mark_submitting(intent_id=body.intent_id, worker_id=body.worker_id)
        except (KeyError, PermissionError, TimeoutError):
            return {
                "ok": False,
                "error": "lease_invalid_for_submit",
                "order_send_allowed": False,
                "order_send": False,
                "live_submit_allowed": False,
            }
    return {
        "ok": auth.ok,
        "authorization": auth.to_public_dict(),
        "order_send_allowed": auth.order_send_allowed,
        "order_send": False,
        "live_submit_allowed": False,
    }


@router.post("/dispatch/execution-result")
async def dispatch_execution_result(
    body: DispatchExecutionResultRequest,
    _: WorkerAuth,
    api: WorkerApi,
) -> dict[str, Any]:
    """Persist actual broker response. Never invents fills from ACK."""
    from app.application.services.multi_account_oms_execution import (
        build_position_reconciliation_record,
        parse_broker_execution_report,
    )

    try:
        worker = api.require_worker(body.worker_id)
    except AuthorizationError as exc:
        return {
            "ok": False,
            "error": getattr(exc, "code", None) or "worker_unauthorized",
        }
    queue = get_durable_dispatch_queue()
    job = queue.get(body.intent_id)
    if job is None:
        return {"ok": False, "error": "intent_not_found"}
    if (
        job.user_id != worker.user_id
        or job.broker_account_id != worker.broker_account_id
    ):
        return {"ok": False, "error": "assignment_mismatch"}
    report = parse_broker_execution_report(
        intent_id=body.intent_id,
        worker_id=body.worker_id,
        body={
            "ok": body.ok,
            "retcode": body.retcode,
            "order_ticket": body.order_ticket,
            "deal_ticket": body.deal_ticket,
            "symbol": body.symbol,
            "side": body.side,
            "volume": body.volume,
            "price": body.price,
            "environment": body.environment,
            "idempotency_key": body.idempotency_key,
            "comment": body.comment,
            "detail": body.detail,
            "uncertain": body.uncertain,
            "order_send": body.order_send,
        },
    )

    outcome = str((report.raw_safe or {}).get("execution_outcome") or "")
    try:
        updated = queue.record_broker_execution(
            intent_id=body.intent_id,
            worker_id=body.worker_id,
            ok=report.ok,
            retcode=report.retcode,
            order_ticket=report.order_ticket,
            deal_ticket=report.deal_ticket,
            detail=body.detail or report.broker_comment,
            broker_payload=report.raw_safe,
            outcome=outcome or None,
        )
    except KeyError:
        return {"ok": False, "error": "intent_not_found"}
    except PermissionError:
        return {"ok": False, "error": "lease_owner_mismatch"}
    except TimeoutError:
        return {"ok": False, "error": "lease_expired"}
    reconcile = build_position_reconciliation_record(
        report=report,
        user_id=worker.user_id,
        broker_account_id=worker.broker_account_id,
    )
    resolved = str((updated.payload or {}).get("execution_outcome") or outcome)
    return {
        "ok": True,
        "job": updated.to_public_dict(),
        "broker_fill": resolved == "filled",
        "execution_outcome": resolved,
        "order_send_uncertain": resolved == "unknown",
        "retry_order_send_allowed": bool(
            (updated.payload or {}).get("retry_order_send_allowed")
        ),
        "order_send": True,
        "retcode": report.retcode,
        "order_ticket": report.order_ticket,
        "deal_ticket": report.deal_ticket,
        "position_reconciliation": reconcile,
        "live_submit_allowed": False,
    }


@router.post("/dispatch/fail")
async def dispatch_fail(
    body: DispatchFailRequest,
    _: WorkerAuth,
) -> dict[str, Any]:
    """Report delivery failure with idempotent retry / dead-letter."""
    queue = get_durable_dispatch_queue()
    try:
        job = queue.fail(
            intent_id=body.intent_id,
            worker_id=body.worker_id,
            reason=body.reason,
        )
    except KeyError:
        return {"ok": False, "error": "intent_not_found"}
    except PermissionError:
        return {"ok": False, "error": "lease_owner_mismatch"}
    except TimeoutError:
        return {"ok": False, "error": "lease_expired"}
    return {"ok": True, "job": job.to_public_dict(), "live_submit_allowed": False}


@router.post("/dispatch/recover")
async def dispatch_recover(
    _: WorkerAuth,
) -> dict[str, Any]:
    """Release claimed leases after process restart (ops / worker token)."""
    queue = get_durable_dispatch_queue()
    recovered = queue.recover_after_restart()
    expired = queue.expire_leases()
    return {
        "ok": True,
        "recovered": recovered,
        "expired_leases": expired,
        "metrics": queue.metrics().to_dict(),
        "live_submit_allowed": False,
    }


def _lab_enqueue_allowed() -> bool:
    settings = get_settings()
    if multi_account_live_submit_allowed(settings):
        return False
    if settings.app_env == AppEnvironment.PRODUCTION:
        return False
    if settings.app_env == AppEnvironment.STAGING:
        return True
    return bool(getattr(settings, "qf_dispatch_lab_enabled", False))


def _lab_forbidden(error: str) -> JSONResponse:
    """Preserve lab error body shape while returning HTTP 403."""
    return JSONResponse(
        status_code=403,
        content={
            "ok": False,
            "error": error,
            "live_submit_allowed": False,
        },
    )


@router.post("/lab/attest-assignment", response_model=None)
async def lab_attest_assignment(
    body: LabAttestAssignmentRequest,
    _: WorkerAuth,
    api: WorkerApi,
) -> Any:
    """Staging-only: attest a lab worker assignment after heartbeat.

    Never enables LIVE submit. Forbidden in production.
    """
    if not _lab_enqueue_allowed():
        return _lab_forbidden("lab_enqueue_disabled")
    settings = get_settings()
    if settings.app_env != AppEnvironment.STAGING:
        # Local/dev lab flag alone is not enough for synthetic attestation.
        return _lab_forbidden("staging_attestation_required")
    try:
        return api.attest_staging_lab_assignment(worker_id=body.worker_id)
    except NotFoundError:
        return _lab_forbidden("worker_unauthorized")
    except AuthorizationError as exc:
        return _lab_forbidden(getattr(exc, "code", None) or "worker_unauthorized")


@router.post("/dispatch/lab-enqueue", response_model=None)
async def dispatch_lab_enqueue(
    body: DispatchLabEnqueueRequest,
    _: WorkerAuth,
    api: WorkerApi,
) -> Any:
    """Staging/lab enqueue for the assigned worker only.

    Forces delivery-suppressed queue planning with LIVE submit off.
    Forbidden in production app_env. Never calls OMS / order_send.
    Synthetic readiness is staging-only and requires a verified assignment
    (broker verify or explicit staging lab attestation after heartbeat).
    """
    if not _lab_enqueue_allowed():
        return _lab_forbidden("lab_enqueue_disabled")
    settings = get_settings()
    try:
        worker = api.require_worker(body.worker_id)
    except NotFoundError:
        return _lab_forbidden("worker_unauthorized")
    except AuthorizationError as exc:
        return _lab_forbidden(getattr(exc, "code", None) or "worker_unauthorized")

    gate = api.lab_assignment_gate(worker)
    if gate is not None:
        return _lab_forbidden(gate)

    queue = get_durable_dispatch_queue()
    if worker.user_id is not None and queue.is_user_kill_switched(worker.user_id):
        return {
            "ok": False,
            "error": "user_kill_switch",
            "live_submit_allowed": False,
            "delivery_suppressed": True,
            "user_id": str(worker.user_id),
            "note": "Per-user dispatch kill switch blocks new lab enqueue.",
        }

    side = (body.side or "BUY").strip().upper()
    if side not in {"BUY", "SELL"}:
        return {"ok": False, "error": "invalid_side", "live_submit_allowed": False}

    # Synthetic readiness is allowed only on staging after a verified assignment.
    # Never invent production eligibility from registration alone.
    use_synthetic = settings.app_env == AppEnvironment.STAGING
    broker_verified = bool(
        (worker.account_login_verified or "").strip()
        and (worker.server_verified or "").strip()
    )
    if not use_synthetic and not broker_verified:
        return _lab_forbidden("assignment_unverified")

    key = (body.idempotency_key or "").strip() or f"lab:{body.worker_id}:{uuid4()}"
    signal = CentralSignalIntent.create(
        symbol=(body.symbol or "XAUUSD").strip().upper(),
        side=side,
        quality=int(body.quality),
        entry=Decimal("4000"),
        stop_loss=Decimal("3990"),
        take_profit=Decimal("4010"),
        idempotency_key=key,
        metadata={
            "staging_lab_enqueue": True,
            "staging_lab_synthetic_readiness": use_synthetic and not broker_verified,
            "delivery_suppressed": True,
            "live_submit_allowed": False,
        },
    )
    if use_synthetic:
        proposal = RiskSettingProposal(
            planned_risk_pct=OWNER_MAX_PLANNED_RISK_PCT,
            aggregate_open_risk_pct=OWNER_MAX_AGGREGATE_OPEN_RISK_PCT,
            max_lot=Decimal("0.01"),
            daily_loss_pct=OWNER_DAILY_LOSS_PCT,
            max_concurrent_positions=1,
        )
        account = AccountReadiness(
            status="active",
            ownership_verified=True,
            user_id=worker.user_id,
        )
        worker_ready = WorkerReadiness(present=True, ready=True)
    else:
        # Non-staging lab path: broker-verified only; no synthetic ownership.
        proposal = RiskSettingProposal(
            planned_risk_pct=OWNER_MAX_PLANNED_RISK_PCT,
            aggregate_open_risk_pct=OWNER_MAX_AGGREGATE_OPEN_RISK_PCT,
            max_lot=Decimal("0.01"),
            daily_loss_pct=OWNER_DAILY_LOSS_PCT,
            max_concurrent_positions=1,
        )
        account = AccountReadiness(
            status="active",
            ownership_verified=True,
            user_id=worker.user_id,
        )
        worker_ready = WorkerReadiness(
            present=True,
            ready=True,
            trade_allowed=worker.trade_allowed,
        )
    target = DispatchTarget(
        user_id=worker.user_id,
        broker_account_id=worker.broker_account_id,
        proposal=proposal,
        account=account,
        worker=worker_ready,
    )
    # Lab overrides dispatch flag for enqueue only; LIVE submit stays false.
    lab_settings = SimpleNamespace(
        multi_account_dispatch_enabled=True,
        multi_account_live_submit_enabled=False,
    )
    plan, jobs = queue.plan_and_enqueue(
        signal=signal,
        targets=[target],
        settings=lab_settings,
    )
    return {
        "ok": True,
        "live_submit_allowed": False,
        "delivery_suppressed": True,
        "dispatch_allowed": plan.dispatch_allowed,
        "staging_lab_synthetic_readiness": use_synthetic and not broker_verified,
        "job_count": len(jobs),
        "jobs": [j.to_public_dict() for j in jobs],
        "assignment": {
            "worker_id": str(worker.worker_id),
            "user_id": str(worker.user_id),
            "broker_account_id": str(worker.broker_account_id),
        },
    }


@router.post("/dispatch/demo-enqueue", response_model=None)
async def dispatch_demo_enqueue(
    body: DispatchDemoEnqueueRequest,
    _: WorkerAuth,
    api: WorkerApi,
) -> Any:
    """Enqueue a DEMO-only intent for a dispatch_ready verified worker.

    Allowed in Production. Never enables LIVE order_send. Requires real
    login/server verification — no synthetic readiness.
    """
    try:
        worker = api.require_worker(body.worker_id)
    except NotFoundError:
        return {"ok": False, "error": "worker_unauthorized", "order_send": False}
    except AuthorizationError as exc:
        return {
            "ok": False,
            "error": getattr(exc, "code", None) or "worker_unauthorized",
            "order_send": False,
        }

    status = worker.public_status()
    if not status.get("dispatch_ready"):
        return {
            "ok": False,
            "error": "worker_not_dispatch_ready",
            "not_ready_reasons": status.get("not_ready_reasons") or [],
            "order_send": False,
        }
    if (
        not (worker.account_login_verified or "").strip()
        or not (worker.server_verified or "").strip()
    ):
        return {"ok": False, "error": "assignment_unverified", "order_send": False}
    if worker.user_id is None or worker.broker_account_id is None:
        return {"ok": False, "error": "assignment_incomplete", "order_send": False}

    queue = get_durable_dispatch_queue()
    if queue.is_user_kill_switched(worker.user_id):
        return {"ok": False, "error": "user_kill_switch", "order_send": False}

    side = (body.side or "BUY").strip().upper()
    if side not in {"BUY", "SELL"}:
        return {"ok": False, "error": "invalid_side", "order_send": False}

    key = (body.idempotency_key or "").strip() or f"demo:{body.worker_id}:{uuid4()}"
    signal = CentralSignalIntent.create(
        symbol=(body.symbol or "XAUUSD").strip().upper(),
        side=side,
        quality=int(body.quality),
        entry=Decimal(str(body.entry)),
        stop_loss=Decimal(str(body.stop_loss)),
        take_profit=Decimal(str(body.take_profit)),
        idempotency_key=key,
        metadata={
            "account_environment": "demo",
            "volume": str(body.volume or "0.01"),
            "demo_enqueue": True,
            "live_submit_allowed": False,
        },
    )
    proposal = RiskSettingProposal(
        planned_risk_pct=OWNER_MAX_PLANNED_RISK_PCT,
        aggregate_open_risk_pct=OWNER_MAX_AGGREGATE_OPEN_RISK_PCT,
        max_lot=Decimal(str(body.volume or "0.01")),
        daily_loss_pct=OWNER_DAILY_LOSS_PCT,
        max_concurrent_positions=1,
    )
    target = DispatchTarget(
        user_id=worker.user_id,
        broker_account_id=worker.broker_account_id,
        proposal=proposal,
        account=AccountReadiness(
            status="active",
            ownership_verified=True,
            user_id=worker.user_id,
        ),
        worker=WorkerReadiness(
            present=True,
            ready=True,
            trade_allowed=worker.trade_allowed,
        ),
    )
    demo_settings = SimpleNamespace(
        multi_account_dispatch_enabled=True,
        multi_account_live_submit_enabled=multi_account_live_submit_allowed(),
    )
    plan, jobs = queue.plan_and_enqueue(
        signal=signal,
        targets=[target],
        settings=demo_settings,
    )
    return {
        "ok": True,
        "account_environment": "demo",
        "live_submit_allowed": False,
        "order_send": False,
        "dispatch_allowed": plan.dispatch_allowed,
        "job_count": len(jobs),
        "jobs": [j.to_public_dict() for j in jobs],
        "assignment": {
            "worker_id": str(worker.worker_id),
            "user_id": str(worker.user_id),
            "broker_account_id": str(worker.broker_account_id),
            "login_masked": (
                str(worker.account_login_verified or "")[-4:].rjust(7, "*")
                if worker.account_login_verified
                else ""
            ),
            "server_verified": worker.server_verified,
        },
    }
