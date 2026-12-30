"""Phase 6.1 — durable multi-account dispatch queue (non-executing).

Persists planned intents, supports restart recovery, idempotent enqueue,
and exclusive worker claim/ACK with leases. Never calls OMS / order_send /
MT5 gateway. LIVE submit stays forced off.
"""

from __future__ import annotations

import logging
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from threading import Lock
from typing import Any
from uuid import UUID, uuid4

from app.application.services.multi_account_dispatch_dry_run import (
    DispatchPlan,
    DispatchTarget,
    plan_signal_dispatch,
)
from app.domain.multi_account.dispatch_queue import (
    DEFAULT_LEASE_SECONDS,
    DEFAULT_MAX_ATTEMPTS,
    DeliveryStatus,
    DispatchEvent,
    DispatchJob,
    QueueMetrics,
    assert_delivery_transition,
    lease_deadline,
    retry_delay_seconds,
)
from app.domain.multi_account.feature_gates import (
    multi_account_dispatch_allowed,
)
from app.domain.multi_account.signal_dispatch import (
    AccountExecutionState,
    CentralSignalIntent,
)

logger = logging.getLogger(__name__)

_SECRET_KEYS = frozenset(
    {
        "password",
        "token",
        "secret",
        "sealed_credentials",
        "credential",
        "api_key",
        "login_password",
    }
)


def _sanitize_payload(payload: dict[str, Any] | None) -> dict[str, Any]:
    if not payload:
        return {}
    return {k: v for k, v in payload.items() if k.lower() not in _SECRET_KEYS}


@dataclass
class DurableDispatchQueue:
    """Process-local durable queue with optional snapshot for restart tests.

    Production may mirror rows via ``postgres_signal_dispatch``; this class is
    the behavioral source of truth for unit tests and in-process recovery.
    """

    lease_seconds: int = DEFAULT_LEASE_SECONDS
    max_attempts: int = DEFAULT_MAX_ATTEMPTS
    _lock: Lock = field(default_factory=Lock, repr=False)
    _jobs: dict[str, DispatchJob] = field(default_factory=dict, repr=False)
    _by_id: dict[UUID, str] = field(default_factory=dict, repr=False)
    _events: list[DispatchEvent] = field(default_factory=list, repr=False)
    _signals: dict[str, CentralSignalIntent] = field(default_factory=dict, repr=False)
    # Per-user dispatch kill switch — blocks new claims/enqueues for that user
    # only. Never arms global ITE emergency stop or flips feature flags.
    _killed_users: set[UUID] = field(default_factory=set, repr=False)
    _kill_audit: list[dict[str, Any]] = field(default_factory=list, repr=False)

    # ------------------------------------------------------------------ enqueue
    def enqueue_plan(
        self,
        plan: DispatchPlan,
        *,
        signal: CentralSignalIntent,
        now: datetime | None = None,
    ) -> list[DispatchJob]:
        """Idempotently persist plan items. Blocked items are stored as blocked."""
        ts = now or datetime.now(UTC)
        out: list[DispatchJob] = []
        pending_events: list[DispatchEvent] = []
        with self._lock:
            self._signals[signal.idempotency_key] = signal
            for item in plan.items:
                key = item.idempotency_key
                existing = self._jobs.get(key)
                if existing is not None:
                    out.append(deepcopy(existing))
                    continue
                delivery = (
                    DeliveryStatus.PENDING
                    if item.intent.state is AccountExecutionState.QUEUED
                    else DeliveryStatus.NONE
                )
                if item.intent.state is AccountExecutionState.BLOCKED:
                    delivery = DeliveryStatus.NONE
                if item.intent.state is AccountExecutionState.ELIGIBLE:
                    # Dispatch flag off → eligible but not queued for delivery.
                    delivery = DeliveryStatus.NONE
                user_killed = item.intent.user_id in self._killed_users
                state = item.intent.state
                block_reason = item.intent.block_reason
                if user_killed:
                    state = AccountExecutionState.BLOCKED
                    block_reason = "user_kill_switch"
                    delivery = DeliveryStatus.NONE
                job = DispatchJob(
                    intent_id=item.intent.execution_id,
                    signal_id=signal.signal_id,
                    user_id=item.intent.user_id,
                    broker_account_id=item.intent.broker_account_id,
                    idempotency_key=key,
                    state=state,
                    delivery_status=delivery,
                    block_reason=block_reason,
                    kill_switch=user_killed,
                    max_attempts=self.max_attempts,
                    available_at=ts,
                    payload=_sanitize_payload(
                        {
                            "symbol": signal.symbol,
                            "side": signal.side,
                            "quality": signal.quality,
                            "entry": (
                                str(signal.entry) if signal.entry is not None else None
                            ),
                            "stop_loss": (
                                str(signal.stop_loss)
                                if signal.stop_loss is not None
                                else None
                            ),
                            "take_profit": (
                                str(signal.take_profit)
                                if signal.take_profit is not None
                                else None
                            ),
                            "volume": (
                                str(item.intent.planned_volume)
                                if item.intent.planned_volume is not None
                                else (
                                    str(
                                        (signal.metadata or {}).get("volume")
                                        or (item.evaluation.effective or {}).get(
                                            "max_lot"
                                        )
                                        or "0.01"
                                    )
                                )
                            ),
                            # Order-time age check refuses stale signals.
                            "signal_at": signal.created_at.isoformat(),
                            "account_environment": str(
                                (signal.metadata or {}).get("account_environment")
                                or "demo"
                            ),
                            "delivery_suppressed": True,
                            "live_submit_allowed": False,
                            "dispatch_allowed": plan.dispatch_allowed,
                            "effective": item.evaluation.effective,
                            "user_kill_switch": user_killed,
                        }
                    ),
                    created_at=ts,
                    updated_at=ts,
                )
                self._jobs[key] = job
                self._by_id[job.intent_id] = key
                event = DispatchEvent.create(
                    intent_id=job.intent_id,
                    user_id=job.user_id,
                    broker_account_id=job.broker_account_id,
                    event_type="enqueued",
                    detail=job.state.value,
                )
                self._events.append(event)
                mirrored = deepcopy(job)
                out.append(mirrored)
                pending_events.append(event)
        self._mirror_signal(signal)
        for job in out:
            self._mirror_job(job)
        for event in pending_events:
            self._mirror_event(event)
        return out

    def plan_and_enqueue(
        self,
        *,
        signal: CentralSignalIntent,
        targets: list[DispatchTarget],
        settings: Any | None = None,
        require_readiness: bool = True,
    ) -> tuple[DispatchPlan, list[DispatchJob]]:
        """Plan + enqueue durable delivery jobs when dispatch is enabled.

        LIVE_SUBMIT must not refuse planning. Production historically set
        MULTI_ACCOUNT_LIVE_SUBMIT_ENABLED=true, which incorrectly blocked all
        multi-account ITE/queue planning via ``live_submit_armed_refused``.

        Queue delivery remains suppressed — this module never calls OMS or
        order_send. LIVE submit stays gated at a dedicated OMS path.
        """
        plan = plan_signal_dispatch(
            signal=signal,
            targets=targets,
            settings=settings,
            require_readiness=require_readiness,
        )
        # Delivery foundation: never arm submit from the queue alone.
        if plan.live_submit_allowed:
            plan = DispatchPlan(
                signal_id=plan.signal_id,
                signal_idempotency_key=plan.signal_idempotency_key,
                dispatch_allowed=plan.dispatch_allowed,
                live_submit_allowed=False,
                items=plan.items,
                created_at=plan.created_at,
            )
        jobs = self.enqueue_plan(plan, signal=signal)
        return plan, jobs

    # ------------------------------------------------------------------ claim
    def claim_next(
        self,
        *,
        worker_id: UUID,
        user_id: UUID,
        broker_account_id: UUID,
        now: datetime | None = None,
    ) -> DispatchJob | None:
        """Exclusive claim for the worker's assigned account only."""
        ts = now or datetime.now(UTC)
        event: DispatchEvent | None = None
        claimed: DispatchJob | None = None
        with self._lock:
            self._expire_leases_unlocked(ts)
            if user_id in self._killed_users:
                return None
            candidates = [
                j
                for j in self._jobs.values()
                if j.user_id == user_id
                and j.broker_account_id == broker_account_id
                and not j.kill_switch
                and j.state is AccountExecutionState.QUEUED
                and j.delivery_status
                in {
                    DeliveryStatus.PENDING,
                    DeliveryStatus.FAILED,
                    DeliveryStatus.EXPIRED,
                }
                and j.available_at <= ts
                and (
                    j.lease_owner_worker_id is None
                    or (j.lease_expires_at is not None and j.lease_expires_at <= ts)
                )
            ]
            if not candidates:
                return None
            candidates.sort(key=lambda j: (j.available_at, j.created_at))
            job = candidates[0]
            assert_delivery_transition(job.delivery_status, DeliveryStatus.CLAIMED)
            job.delivery_status = DeliveryStatus.CLAIMED
            job.lease_owner_worker_id = worker_id
            job.lease_expires_at = lease_deadline(now=ts, seconds=self.lease_seconds)
            job.attempt_count += 1
            job.updated_at = ts
            event = DispatchEvent.create(
                intent_id=job.intent_id,
                user_id=job.user_id,
                broker_account_id=job.broker_account_id,
                worker_id=worker_id,
                event_type="claimed",
                detail=f"attempt={job.attempt_count}",
            )
            self._events.append(event)
            claimed = deepcopy(job)
        if claimed is not None:
            self._mirror_job(claimed)
        if event is not None:
            self._mirror_event(event)
        return claimed

    def mark_delivered(
        self,
        *,
        intent_id: UUID,
        worker_id: UUID,
        now: datetime | None = None,
    ) -> DispatchJob:
        return self._mutate_claimed(
            intent_id=intent_id,
            worker_id=worker_id,
            new_status=DeliveryStatus.DELIVERED,
            event_type="delivered",
            now=now,
            set_delivered=True,
        )

    def acknowledge(
        self,
        *,
        intent_id: UUID,
        worker_id: UUID,
        now: datetime | None = None,
        detail: str = "",
    ) -> DispatchJob:
        """Worker ACK of delivery (not broker fill). Never triggers order_send."""
        ts = now or datetime.now(UTC)
        with self._lock:
            job = self._require_leased(intent_id, worker_id, ts)
            # Allow ACK from claimed or delivered.
            if job.delivery_status is DeliveryStatus.CLAIMED:
                assert_delivery_transition(
                    job.delivery_status, DeliveryStatus.DELIVERED
                )
                job.delivery_status = DeliveryStatus.DELIVERED
                job.delivered_at = ts
            assert_delivery_transition(job.delivery_status, DeliveryStatus.ACKED)
            job.delivery_status = DeliveryStatus.ACKED
            job.acked_at = ts
            job.lease_owner_worker_id = worker_id
            job.lease_expires_at = None
            job.updated_at = ts
            if detail:
                job.last_error = ""
            event = DispatchEvent.create(
                intent_id=job.intent_id,
                user_id=job.user_id,
                broker_account_id=job.broker_account_id,
                worker_id=worker_id,
                event_type="acked",
                detail=detail or "delivery_ack",
            )
            self._events.append(event)
            result = deepcopy(job)
        self._mirror_job(result)
        self._mirror_event(event)
        return result

    def mark_submitting(
        self,
        *,
        intent_id: UUID,
        worker_id: UUID,
        now: datetime | None = None,
    ) -> DispatchJob:
        """Mark claimed intent as SUBMITTING before broker order_send."""
        ts = now or datetime.now(UTC)
        with self._lock:
            job = self._require_leased(intent_id, worker_id, ts)
            if job.state in {
                AccountExecutionState.FILLED,
                AccountExecutionState.REJECTED,
                AccountExecutionState.UNKNOWN,
            }:
                return deepcopy(job)
            job.state = AccountExecutionState.SUBMITTING
            job.updated_at = ts
            safe = dict(job.payload or {})
            safe["submitting_at"] = ts.isoformat()
            job.payload = safe
            event = DispatchEvent.create(
                intent_id=job.intent_id,
                user_id=job.user_id,
                broker_account_id=job.broker_account_id,
                worker_id=worker_id,
                event_type="submitting",
                detail="oms_authorized_order_send",
            )
            self._events.append(event)
            result = deepcopy(job)
        self._mirror_job(result)
        self._mirror_event(event)
        return result

    def record_broker_execution(
        self,
        *,
        intent_id: UUID,
        worker_id: UUID,
        ok: bool,
        retcode: int | None,
        order_ticket: int | None,
        deal_ticket: int | None,
        detail: str = "",
        broker_payload: dict[str, Any] | None = None,
        outcome: str | None = None,
        now: datetime | None = None,
    ) -> DispatchJob:
        """Record actual broker response. Idempotent on terminal states.

        ACK alone is insufficient — this is the only path that marks FILLED /
        REJECTED / UNKNOWN from multi-account OMS execution.

        ``unknown`` means order_send may have reached the broker; retries must
        reconcile before any new order_send.
        """
        from app.application.services.multi_account_oms_execution import (
            classify_broker_execution_outcome,
        )

        ts = now or datetime.now(UTC)
        payload = broker_payload or {}
        order_send_raw = payload.get("order_send")
        order_send_attempted: bool | None = (
            None if order_send_raw is None else bool(order_send_raw)
        )
        resolved = (outcome or "").strip().lower() or classify_broker_execution_outcome(
            ok=ok,
            retcode=retcode,
            order_ticket=order_ticket,
            detail=detail,
            uncertain_flag=bool(payload.get("uncertain")),
            order_send_attempted=order_send_attempted,
        )
        with self._lock:
            key = self._by_id.get(intent_id)
            if key is None:
                raise KeyError("intent_not_found")
            job = self._jobs[key]
            if job.lease_owner_worker_id != worker_id and job.delivery_status not in {
                DeliveryStatus.ACKED,
                DeliveryStatus.DELIVERED,
                DeliveryStatus.CLAIMED,
            }:
                raise PermissionError("lease_owner_mismatch")
            # Idempotent: already terminal with same ticket → return as-is.
            if job.state in {
                AccountExecutionState.FILLED,
                AccountExecutionState.REJECTED,
                AccountExecutionState.UNKNOWN,
            }:
                existing_ticket = str((job.payload or {}).get("order_ticket") or "")
                if order_ticket is not None and existing_ticket == str(order_ticket):
                    return deepcopy(job)
                if resolved == "filled" and job.state is AccountExecutionState.FILLED:
                    return deepcopy(job)
                if (
                    resolved == "rejected"
                    and job.state is AccountExecutionState.REJECTED
                ):
                    return deepcopy(job)
                if resolved == "unknown" and job.state is AccountExecutionState.UNKNOWN:
                    return deepcopy(job)
                # Already terminal with a different outcome — keep first evidence.
                return deepcopy(job)

            if job.delivery_status is DeliveryStatus.CLAIMED:
                job.delivery_status = DeliveryStatus.DELIVERED
                job.delivered_at = ts
            if job.delivery_status is DeliveryStatus.DELIVERED:
                job.delivery_status = DeliveryStatus.ACKED
                job.acked_at = ts
            job.lease_owner_worker_id = worker_id
            job.lease_expires_at = None
            job.updated_at = ts
            safe = dict(job.payload or {})
            if broker_payload:
                for k, v in broker_payload.items():
                    if str(k).lower() in {
                        "password",
                        "token",
                        "secret",
                        "sealed",
                        "credential",
                    }:
                        continue
                    safe[k] = v
            if order_ticket is not None:
                safe["order_ticket"] = order_ticket
            if deal_ticket is not None:
                safe["deal_ticket"] = deal_ticket
            if retcode is not None:
                safe["retcode"] = retcode
            safe["broker_execution_at"] = ts.isoformat()
            safe["broker_execution_ok"] = resolved == "filled"
            safe["execution_outcome"] = resolved
            if resolved == "unknown":
                safe["order_send_uncertain"] = True
                safe["retry_order_send_allowed"] = False
                job.state = AccountExecutionState.UNKNOWN
                job.last_error = (detail or "uncertain_broker_outcome")[:500]
                event_type = "broker_uncertain"
            elif resolved == "filled":
                safe["order_send_uncertain"] = False
                safe["retry_order_send_allowed"] = False
                job.state = AccountExecutionState.FILLED
                job.last_error = ""
                event_type = "broker_filled"
            else:
                safe["order_send_uncertain"] = False
                safe["retry_order_send_allowed"] = True
                job.state = AccountExecutionState.REJECTED
                job.last_error = (detail or f"retcode={retcode}")[:500]
                event_type = "broker_rejected"
            job.payload = safe
            event = DispatchEvent.create(
                intent_id=job.intent_id,
                user_id=job.user_id,
                broker_account_id=job.broker_account_id,
                worker_id=worker_id,
                event_type=event_type,
                detail=detail or event_type,
            )
            self._events.append(event)
            result = deepcopy(job)
        self._mirror_job(result)
        self._mirror_event(event)
        return result

    def fail(
        self,
        *,
        intent_id: UUID,
        worker_id: UUID,
        reason: str,
        now: datetime | None = None,
    ) -> DispatchJob:
        ts = now or datetime.now(UTC)
        with self._lock:
            job = self._require_leased(intent_id, worker_id, ts)
            assert_delivery_transition(job.delivery_status, DeliveryStatus.FAILED)
            job.delivery_status = DeliveryStatus.FAILED
            job.last_error = (reason or "failed")[:500]
            job.lease_owner_worker_id = None
            job.lease_expires_at = None
            job.updated_at = ts
            if job.attempt_count >= job.max_attempts:
                assert_delivery_transition(
                    job.delivery_status, DeliveryStatus.DEAD_LETTER
                )
                job.delivery_status = DeliveryStatus.DEAD_LETTER
                job.state = AccountExecutionState.DEAD_LETTER
                event_type = "dead_letter"
            else:
                delay = retry_delay_seconds(job.attempt_count)
                job.next_retry_at = ts + timedelta(seconds=delay)
                job.available_at = job.next_retry_at
                assert_delivery_transition(
                    DeliveryStatus.FAILED, DeliveryStatus.PENDING
                )
                job.delivery_status = DeliveryStatus.PENDING
                event_type = "failed"
            event = DispatchEvent.create(
                intent_id=job.intent_id,
                user_id=job.user_id,
                broker_account_id=job.broker_account_id,
                worker_id=worker_id,
                event_type=event_type,
                detail=job.last_error,
            )
            self._events.append(event)
            result = deepcopy(job)
        self._mirror_job(result)
        self._mirror_event(event)
        return result

    def cancel(
        self,
        *,
        intent_id: UUID,
        reason: str = "cancelled",
        now: datetime | None = None,
    ) -> DispatchJob:
        ts = now or datetime.now(UTC)
        with self._lock:
            key = self._by_id.get(intent_id)
            if key is None:
                raise KeyError("intent_not_found")
            job = self._jobs[key]
            if job.delivery_status not in {
                DeliveryStatus.ACKED,
                DeliveryStatus.DEAD_LETTER,
                DeliveryStatus.CANCELLED,
            }:
                assert_delivery_transition(
                    job.delivery_status, DeliveryStatus.CANCELLED
                )
            job.delivery_status = DeliveryStatus.CANCELLED
            job.state = AccountExecutionState.CANCELLED
            job.last_error = reason[:500]
            job.lease_owner_worker_id = None
            job.lease_expires_at = None
            job.updated_at = ts
            event = DispatchEvent.create(
                intent_id=job.intent_id,
                user_id=job.user_id,
                broker_account_id=job.broker_account_id,
                event_type="cancelled",
                detail=reason,
            )
            self._events.append(event)
            result = deepcopy(job)
        self._mirror_job(result)
        self._mirror_event(event)
        return result

    def is_user_kill_switched(self, user_id: UUID) -> bool:
        with self._lock:
            return user_id in self._killed_users

    def kill_switch_audit(self, *, limit: int = 50) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._kill_audit[-max(1, int(limit)) :])

    def set_kill_switch(
        self,
        *,
        user_id: UUID,
        enabled: bool,
        actor_user_id: UUID | None = None,
        reason: str = "",
    ) -> dict[str, Any]:
        """Block or restore dispatch for one user only.

        Does not arm global ITE kill-switch, does not flip feature flags, and
        does not cancel or manage open broker positions (PME/OMS untouched).
        """
        ts = datetime.now(UTC)
        n = 0
        with self._lock:
            if enabled:
                self._killed_users.add(user_id)
            else:
                self._killed_users.discard(user_id)
            for job in self._jobs.values():
                if job.user_id != user_id:
                    continue
                job.kill_switch = bool(enabled)
                # Do not mutate open broker positions / PME. Queue claims are
                # blocked via kill_switch + _killed_users; terminal ACK/DL
                # rows stay as historical evidence.
                job.updated_at = ts
                n += 1
            entry = {
                "actor_user_id": str(actor_user_id) if actor_user_id else None,
                "target_user_id": str(user_id),
                "enabled": bool(enabled),
                "reason": (reason or "")[:500],
                "jobs_touched": n,
                "at": ts.isoformat(),
                "scope": "per_user_dispatch_only",
                "global_ite_kill_switch": False,
                "feature_flags_unchanged": True,
                "positions_unaffected": True,
            }
            self._kill_audit.append(entry)
        self._persist_kill_audit(entry)
        return {
            "ok": True,
            "user_id": str(user_id),
            "enabled": bool(enabled),
            "jobs_touched": n,
            "audit": entry,
            "live_submit_allowed": False,
            "positions_unaffected": True,
            "global_settings_unchanged": True,
        }

    def _persist_kill_audit(self, entry: dict[str, Any]) -> None:
        """Best-effort durable audit — never raises to callers."""
        try:
            import json
            from uuid import uuid4 as _uuid4

            from app.infrastructure.persistence.direct_postgres import (
                direct_postgres_available,
                execute,
            )

            if not direct_postgres_available():
                return
            actor = entry.get("actor_user_id")
            target = entry.get("target_user_id")
            if not target:
                return
            execute(
                """
                INSERT INTO audit_logs (
                    id, action, outcome, resource_type, resource_id,
                    actor_user_id, occurred_at, ip_address, user_agent,
                    message, metadata, created_at, updated_at
                ) VALUES (
                    $1, 'update', 'success', 'dispatch_user_kill_switch',
                    $2::uuid,
                    $3::uuid, NOW(), '', '',
                    $4, $5::jsonb, NOW(), NOW()
                )
                """,
                _uuid4(),
                target,
                actor or target,
                (
                    f"per-user dispatch kill_switch "
                    f"{'enabled' if entry.get('enabled') else 'disabled'}: "
                    f"{(entry.get('reason') or '')[:200]}"
                )[:1000],
                json.dumps(
                    {
                        "target_user_id": target,
                        "enabled": bool(entry.get("enabled")),
                        "jobs_touched": int(entry.get("jobs_touched") or 0),
                        "scope": "per_user_dispatch_only",
                        "global_ite_kill_switch": False,
                        "feature_flags_unchanged": True,
                        "positions_unaffected": True,
                    }
                ),
            )
        except Exception:
            logger.warning("dispatch_user_kill_switch_audit_failed")

    def revoke_account_jobs(self, *, broker_account_id: UUID, reason: str) -> int:
        n = 0
        with self._lock:
            for job in self._jobs.values():
                if job.broker_account_id != broker_account_id:
                    continue
                if job.delivery_status in {
                    DeliveryStatus.ACKED,
                    DeliveryStatus.CANCELLED,
                    DeliveryStatus.DEAD_LETTER,
                }:
                    continue
                job.state = AccountExecutionState.BLOCKED
                job.block_reason = reason
                job.delivery_status = DeliveryStatus.CANCELLED
                job.lease_owner_worker_id = None
                job.lease_expires_at = None
                job.updated_at = datetime.now(UTC)
                n += 1
                self._events.append(
                    DispatchEvent.create(
                        intent_id=job.intent_id,
                        user_id=job.user_id,
                        broker_account_id=job.broker_account_id,
                        event_type="cancelled",
                        detail=reason,
                    )
                )
        return n

    def expire_leases(self, *, now: datetime | None = None) -> int:
        ts = now or datetime.now(UTC)
        with self._lock:
            return self._expire_leases_unlocked(ts)

    def recover_after_restart(self, *, now: datetime | None = None) -> int:
        """Release claimed leases so pending work can be reclaimed."""
        ts = now or datetime.now(UTC)
        recovered = 0
        mirrored_jobs: list[DispatchJob] = []
        mirrored_events: list[DispatchEvent] = []
        with self._lock:
            for job in self._jobs.values():
                if job.delivery_status is DeliveryStatus.CLAIMED:
                    job.delivery_status = DeliveryStatus.PENDING
                    job.lease_owner_worker_id = None
                    job.lease_expires_at = None
                    job.available_at = ts
                    job.updated_at = ts
                    recovered += 1
                    event = DispatchEvent.create(
                        intent_id=job.intent_id,
                        user_id=job.user_id,
                        broker_account_id=job.broker_account_id,
                        event_type="restart_recovered",
                        detail="lease_released",
                    )
                    self._events.append(event)
                    mirrored_jobs.append(deepcopy(job))
                    mirrored_events.append(event)
        for job in mirrored_jobs:
            self._mirror_job(job)
        for event in mirrored_events:
            self._mirror_event(event)
        return recovered

    def snapshot(self) -> dict[str, Any]:
        """Serializable snapshot for restart tests (no secrets)."""
        with self._lock:
            return {
                "jobs": [j.to_public_dict() for j in self._jobs.values()],
                "events": [
                    {
                        "event_id": str(e.event_id),
                        "intent_id": str(e.intent_id),
                        "user_id": str(e.user_id),
                        "broker_account_id": str(e.broker_account_id),
                        "worker_id": str(e.worker_id) if e.worker_id else None,
                        "event_type": e.event_type,
                        "detail": e.detail,
                    }
                    for e in self._events
                ],
            }

    @classmethod
    def from_snapshot(
        cls, data: dict[str, Any], *, lease_seconds: int = DEFAULT_LEASE_SECONDS
    ) -> DurableDispatchQueue:
        q = cls(lease_seconds=lease_seconds)
        for raw in data.get("jobs") or []:
            job = DispatchJob(
                intent_id=UUID(raw["intent_id"]),
                signal_id=UUID(raw["signal_id"]),
                user_id=UUID(raw["user_id"]),
                broker_account_id=UUID(raw["broker_account_id"]),
                idempotency_key=raw["idempotency_key"],
                state=AccountExecutionState(raw["state"]),
                delivery_status=DeliveryStatus(raw["delivery_status"]),
                block_reason=raw.get("block_reason"),
                attempt_count=int(raw.get("attempt_count") or 0),
                max_attempts=int(raw.get("max_attempts") or DEFAULT_MAX_ATTEMPTS),
                lease_owner_worker_id=(
                    UUID(raw["lease_owner_worker_id"])
                    if raw.get("lease_owner_worker_id")
                    else None
                ),
                lease_expires_at=(
                    datetime.fromisoformat(raw["lease_expires_at"])
                    if raw.get("lease_expires_at")
                    else None
                ),
                available_at=datetime.fromisoformat(raw["available_at"]),
                kill_switch=bool(raw.get("kill_switch")),
                last_error=str(raw.get("last_error") or ""),
                payload=_sanitize_payload(raw.get("payload") or {}),
            )
            q._jobs[job.idempotency_key] = job
            q._by_id[job.intent_id] = job.idempotency_key
        return q

    def get(self, intent_id: UUID) -> DispatchJob | None:
        with self._lock:
            key = self._by_id.get(intent_id)
            return deepcopy(self._jobs[key]) if key else None

    def get_by_idempotency(self, key: str) -> DispatchJob | None:
        with self._lock:
            job = self._jobs.get(key)
            return deepcopy(job) if job else None

    def list_for_user(self, user_id: UUID) -> list[DispatchJob]:
        with self._lock:
            return [deepcopy(j) for j in self._jobs.values() if j.user_id == user_id]

    def events_for_user(self, user_id: UUID) -> list[DispatchEvent]:
        with self._lock:
            return [e for e in self._events if e.user_id == user_id]

    def metrics(self) -> QueueMetrics:
        with self._lock:
            by_d: dict[str, int] = {}
            by_s: dict[str, int] = {}
            claimed = failed = dead = expired = kill = 0
            depth = 0
            for j in self._jobs.values():
                by_d[j.delivery_status.value] = by_d.get(j.delivery_status.value, 0) + 1
                by_s[j.state.value] = by_s.get(j.state.value, 0) + 1
                if j.delivery_status is DeliveryStatus.CLAIMED:
                    claimed += 1
                if j.delivery_status is DeliveryStatus.FAILED:
                    failed += 1
                if j.delivery_status is DeliveryStatus.DEAD_LETTER:
                    dead += 1
                if j.delivery_status is DeliveryStatus.EXPIRED:
                    expired += 1
                if j.kill_switch:
                    kill += 1
                if (
                    j.state is AccountExecutionState.QUEUED
                    and j.delivery_status
                    in {
                        DeliveryStatus.PENDING,
                        DeliveryStatus.FAILED,
                        DeliveryStatus.EXPIRED,
                    }
                    and not j.kill_switch
                ):
                    depth += 1
            return QueueMetrics(
                depth=depth,
                by_delivery_status=by_d,
                by_execution_state=by_s,
                claimed=claimed,
                failed=failed,
                dead_letter=dead,
                expired_leases=expired,
                kill_switched=kill,
            )

    def live_submit_armed(self) -> bool:
        return False

    def dispatch_flag(self, settings: Any | None = None) -> bool:
        return multi_account_dispatch_allowed(settings)

    # ------------------------------------------------------------------ private
    def _mirror_signal(self, signal: CentralSignalIntent) -> None:
        try:
            from app.infrastructure.persistence import (
                postgres_signal_dispatch as pg_dispatch,
            )

            pg_dispatch.upsert_central_signal(signal)
        except Exception:
            logger.debug("dispatch_queue_pg_mirror_signal_skipped", exc_info=True)

    def _mirror_job(self, job: DispatchJob) -> None:
        try:
            from app.infrastructure.persistence import (
                postgres_signal_dispatch as pg_dispatch,
            )

            pg_dispatch.upsert_intent_job(job)
        except Exception:
            logger.debug("dispatch_queue_pg_mirror_job_skipped", exc_info=True)

    def _mirror_event(self, event: DispatchEvent) -> None:
        try:
            from app.infrastructure.persistence import (
                postgres_signal_dispatch as pg_dispatch,
            )

            pg_dispatch.record_delivery_event(
                intent_id=event.intent_id,
                user_id=event.user_id,
                broker_account_id=event.broker_account_id,
                event_type=event.event_type,
                worker_id=event.worker_id,
                detail=event.detail,
            )
        except Exception:
            logger.debug("dispatch_queue_pg_mirror_event_skipped", exc_info=True)

    def _require_leased(
        self, intent_id: UUID, worker_id: UUID, ts: datetime
    ) -> DispatchJob:
        key = self._by_id.get(intent_id)
        if key is None:
            raise KeyError("intent_not_found")
        job = self._jobs[key]
        if job.lease_owner_worker_id != worker_id:
            raise PermissionError("lease_owner_mismatch")
        if job.lease_expires_at is not None and job.lease_expires_at < ts:
            raise TimeoutError("lease_expired")
        return job

    def _mutate_claimed(
        self,
        *,
        intent_id: UUID,
        worker_id: UUID,
        new_status: DeliveryStatus,
        event_type: str,
        now: datetime | None,
        set_delivered: bool = False,
    ) -> DispatchJob:
        ts = now or datetime.now(UTC)
        with self._lock:
            job = self._require_leased(intent_id, worker_id, ts)
            assert_delivery_transition(job.delivery_status, new_status)
            job.delivery_status = new_status
            if set_delivered:
                job.delivered_at = ts
            job.updated_at = ts
            event = DispatchEvent.create(
                intent_id=job.intent_id,
                user_id=job.user_id,
                broker_account_id=job.broker_account_id,
                worker_id=worker_id,
                event_type=event_type,
            )
            self._events.append(event)
            result = deepcopy(job)
        self._mirror_job(result)
        self._mirror_event(event)
        return result

    def _expire_leases_unlocked(self, ts: datetime) -> int:
        n = 0
        for job in self._jobs.values():
            if (
                job.delivery_status is DeliveryStatus.CLAIMED
                and job.lease_expires_at is not None
                and job.lease_expires_at <= ts
            ):
                assert_delivery_transition(job.delivery_status, DeliveryStatus.EXPIRED)
                job.delivery_status = DeliveryStatus.EXPIRED
                job.lease_owner_worker_id = None
                job.lease_expires_at = None
                job.available_at = ts
                job.updated_at = ts
                # Re-queue for retry unless maxed.
                if job.attempt_count >= job.max_attempts:
                    job.delivery_status = DeliveryStatus.DEAD_LETTER
                    job.state = AccountExecutionState.DEAD_LETTER
                    et = "dead_letter"
                else:
                    assert_delivery_transition(
                        DeliveryStatus.EXPIRED, DeliveryStatus.PENDING
                    )
                    job.delivery_status = DeliveryStatus.PENDING
                    et = "expired"
                self._events.append(
                    DispatchEvent.create(
                        intent_id=job.intent_id,
                        user_id=job.user_id,
                        broker_account_id=job.broker_account_id,
                        event_type=et,
                        detail="lease_expired",
                    )
                )
                n += 1
        return n


# Process singleton for API wiring (tests may replace).
_QUEUE: DurableDispatchQueue | None = None
_QUEUE_LOCK = Lock()


def get_durable_dispatch_queue() -> DurableDispatchQueue:
    global _QUEUE
    with _QUEUE_LOCK:
        if _QUEUE is None:
            _QUEUE = DurableDispatchQueue()
        return _QUEUE


def reset_durable_dispatch_queue_for_tests() -> None:
    global _QUEUE
    with _QUEUE_LOCK:
        _QUEUE = DurableDispatchQueue()


def new_intent_id() -> UUID:
    return uuid4()
