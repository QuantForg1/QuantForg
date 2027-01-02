"""HTTP-facing MT5 worker control-plane facade (Phase 1C/1E).

Process + optional PostgreSQL durable state. Does not enable LIVE
multi-account submit. Passwords are never stored or returned in plaintext.
"""

from __future__ import annotations

import contextlib
import json
import logging
import os
import time
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from threading import Lock
from typing import Any
from uuid import UUID, uuid5

from app.application.services import worker_wakeup
from app.application.services.mt5_worker_control_plane import Mt5WorkerControlPlane
from app.application.services.mt5_worker_credential_seal import seal_credential_material
from app.domain.exceptions.auth import AuthorizationError
from app.domain.exceptions.base import NotFoundError, ValidationError
from app.domain.multi_account.feature_gates import multi_account_live_submit_allowed
from app.domain.multi_account.worker_lifecycle import WorkerLifecycleState
from app.domain.multi_account.worker_runtime import WorkerRuntime

logger = logging.getLogger(__name__)

# Stable lab namespace for demo slot synthetic owners (not SaaS users).
_LAB_NS = UUID("a7c4e2f1-9b30-4d5e-8f12-6c1d0a9b8e77")


_SWEEP_SECONDS = 15.0


def lab_ids_for_slot(*, host_code: str, slot_id: str) -> tuple[UUID, UUID]:
    """Deterministic lab user/account UUIDs for a host slot (integration only)."""
    key = f"{host_code.strip().lower()}::{slot_id.strip().lower()}"
    return (
        uuid5(_LAB_NS, f"user:{key}"),
        uuid5(_LAB_NS, f"account:{key}"),
    )


def _slot_key(host_code: str, slot_id: str) -> str:
    return f"{host_code.strip().lower()}::{slot_id.strip().lower()}"


@dataclass
class Mt5WorkerApiFacade:
    """Durable worker registration / heartbeat / revoke API."""

    plane: Mt5WorkerControlPlane
    stale_after: timedelta = field(default_factory=lambda: timedelta(seconds=45))
    _lock: Lock = field(default_factory=Lock)
    _slot_to_worker: dict[str, UUID] = field(default_factory=dict)
    _worker_to_slot: dict[UUID, str] = field(default_factory=dict)
    _revoked_workers: set[UUID] = field(default_factory=set)
    _hydrated: bool = False
    _swept_at: float = 0.0

    def __post_init__(self) -> None:
        assert self.plane.supervisor is not None
        self.plane.supervisor.stale_after = self.stale_after
        self.hydrate_from_postgres()

    def _public(self, worker: WorkerRuntime) -> dict[str, Any]:
        status = worker.public_status()
        slot = self._worker_to_slot.get(worker.worker_id, "")
        host_code = ""
        slot_id = ""
        if "::" in slot:
            host_code, slot_id = slot.split("::", 1)
        revoked = (
            worker.worker_id in self._revoked_workers
            or worker.lifecycle is WorkerLifecycleState.REVOKED
        )
        reasons = worker.not_ready_reasons(
            stale_after=self.stale_after,
            revoked=revoked,
        )
        status.update(
            {
                "host_code": host_code,
                "slot_id": slot_id,
                "revoked": revoked,
                "live_submit_enabled": multi_account_live_submit_allowed(),
                "credentials_exposed": False,
                "not_ready_reasons": reasons,
                "dispatch_ready": not reasons,
            }
        )
        return status

    def ensure_host(
        self,
        *,
        host_code: str,
        max_terminals: int = 4,
        region: str = "",
    ) -> dict[str, Any]:
        host = self.plane.capacity.ensure_host(
            host_code=host_code,
            max_terminals=max_terminals,
            region=region,
            notes="phase1c-windows-worker",
        )
        return {
            "host_id": str(host.host_id),
            "host_code": host.host_code,
            "max_terminals": host.max_terminals,
            "allocated_terminals": host.allocated_terminals,
            "free_slots": host.free_slots,
        }

    def register(
        self,
        *,
        host_code: str,
        slot_id: str,
        platform: str = "windows-local",
        max_terminals: int = 4,
        user_id: UUID | None = None,
        broker_account_id: UUID | None = None,
    ) -> dict[str, Any]:
        """Idempotent worker registration for one host slot."""
        slot = (slot_id or "").strip().lower()
        if not slot:
            raise ValidationError("slot_id is required", details={"field": "slot_id"})
        host = self.plane.capacity.ensure_host(
            host_code=host_code,
            max_terminals=max_terminals,
            notes="phase1c-windows-worker",
        )
        key = _slot_key(host_code, slot)
        with self._lock:
            existing_id = self._slot_to_worker.get(key)
            if existing_id is not None:
                if existing_id in self._revoked_workers:
                    raise AuthorizationError(
                        "Worker assignment revoked",
                        code="worker_revoked",
                        details={"worker_id": str(existing_id), "slot_id": slot},
                    )
                worker = self.plane.provisioner.get(existing_id)  # type: ignore[union-attr]
                if (
                    worker is not None
                    and worker.lifecycle is not WorkerLifecycleState.REVOKED
                    and not worker.metadata.get("lab_binding")
                    and not self._account_active(worker.broker_account_id)
                ):
                    # The customer's account was removed/rejected: free the
                    # slot for the next customer instead of holding it.
                    self._retire_for_reuse(worker, key)
                    worker = None
                if (
                    worker is not None
                    and worker.lifecycle is not WorkerLifecycleState.REVOKED
                    and user_id is None
                    and broker_account_id is None
                    and worker.metadata.get("lab_binding")
                    and self._has_waiting_customer()
                ):
                    # A customer is waiting: retire the lab binding and
                    # re-provision this slot for them below.
                    self._retire_for_reuse(worker, key)
                    worker = None
                if (
                    worker is not None
                    and worker.lifecycle is not WorkerLifecycleState.REVOKED
                ):
                    logger.info(
                        "mt5_worker_register_idempotent worker_id=%s slot=%s",
                        worker.worker_id,
                        slot,
                    )
                    self._persist(worker)
                    return {"ok": True, "idempotent": True, **self._public(worker)}

            lab_user, lab_acct = lab_ids_for_slot(host_code=host_code, slot_id=slot)
            if user_id is None and broker_account_id is None:
                # Free slot: take the oldest connected customer account that has
                # vault credentials and no worker yet (else stay a lab slot).
                from app.application.services.customer_account_assignment import (
                    next_unassigned_account,
                )

                picked = next_unassigned_account(
                    taken_account_ids=self._bound_account_ids(),
                    taken_user_ids=self._bound_user_ids(),
                )
                if picked is not None:
                    user_id, broker_account_id = picked
            owner = user_id or lab_user
            account = broker_account_id or lab_acct
            if user_id is not None:
                self._retire_stale_workers_for_user(user_id)
            worker = self.plane.provision_worker(
                user_id=owner,
                broker_account_id=account,
                host_id=host.host_id,
            )
            # Bind slot metadata without secrets.
            meta = dict(worker.metadata)
            meta.update(
                {
                    "slot_id": slot,
                    "host_code": host.host_code,
                    "platform": (platform or "windows-local")[:64],
                    "lab_binding": user_id is None,
                }
            )
            worker = self.plane.provisioner.save(  # type: ignore[union-attr]
                _with_metadata(worker, meta)
            )
            self._slot_to_worker[key] = worker.worker_id
            self._worker_to_slot[worker.worker_id] = key
            self._revoked_workers.discard(worker.worker_id)
        self._persist(worker)
        logger.info(
            "mt5_worker_registered worker_id=%s host=%s slot=%s",
            worker.worker_id,
            host.host_code,
            slot,
        )
        return {"ok": True, "idempotent": False, **self._public(worker)}

    def _retire_stale_workers_for_user(self, user_id: UUID) -> None:
        """Free workers still bound to this user's removed/rejected accounts.

        After an API restart the provisioner is rehydrated from storage while
        the slot map is empty, so a customer who reconnects with a new account
        hit a 409 ("already has an active worker for another account") against
        a worker of their old, revoked account. Caller holds ``self._lock``.
        """
        assert self.plane.provisioner is not None
        for w in self.plane.provisioner.list_for_user(user_id):
            if (
                w.lifecycle is WorkerLifecycleState.REVOKED
                or w.metadata.get("lab_binding")
                or self._account_active(w.broker_account_id)
            ):
                continue
            slot_key = self._worker_to_slot.pop(w.worker_id, None)
            if slot_key is not None:
                self._slot_to_worker.pop(slot_key, None)
            self._revoked_workers.add(w.worker_id)
            try:
                self._persist(
                    self.plane.provisioner.revoke(
                        worker_id=w.worker_id, user_id=w.user_id
                    )
                )
            except Exception:
                logger.warning("mt5_worker_retire_failed worker_id=%s", w.worker_id)

    def _retire_for_reuse(self, worker: WorkerRuntime, key: str) -> None:
        """Release a worker so its slot AND its owner can be provisioned again.

        Marking the worker revoked in the facade alone left the provisioner's
        one-active-worker-per-user/account indexes pointing at it, so the same
        customer reconnecting after a removed/rejected account got a 409
        ("User already has an active worker for another account") forever.
        Caller holds ``self._lock``.
        """
        assert self.plane.provisioner is not None
        self._revoked_workers.add(worker.worker_id)
        self._slot_to_worker.pop(key, None)
        self._worker_to_slot.pop(worker.worker_id, None)
        try:
            retired = self.plane.provisioner.revoke(
                worker_id=worker.worker_id, user_id=worker.user_id
            )
        except Exception:
            logger.warning("mt5_worker_retire_failed worker_id=%s", worker.worker_id)
            return
        self._persist(retired)

    def release_account(self, broker_account_id: UUID | str) -> bool:
        """Take this account off its terminal now (disconnect or removal).

        The VPS sees the change within seconds: it logs the account out, closes
        that MT5 and takes the next waiting customer. Never raises.
        """
        wanted = str(broker_account_id)
        try:
            assert self.plane.provisioner is not None
            with self._lock:
                for key, wid in list(self._slot_to_worker.items()):
                    worker = self.plane.provisioner.get(wid)
                    if worker is not None and str(worker.broker_account_id) == wanted:
                        self._retire_for_reuse(worker, key)
                        logger.info("mt5_slot_released slot=%s", key)
                        worker_wakeup.wake()
                        return True
        except Exception:
            logger.exception("mt5_slot_release_failed")
        return False

    def release_user(self, user_id: UUID) -> bool:
        """The customer sent their login again: log in anew, with that password.

        A terminal that is already logged in never checks again by itself, so
        the page would say "verifying" for good (31 Dec 2026). Never raises.
        """
        try:
            assert self.plane.provisioner is not None
            with self._lock:
                bound = [
                    str(w.broker_account_id)
                    for wid in self._slot_to_worker.values()
                    if (w := self.plane.provisioner.get(wid)) is not None
                    and w.user_id == user_id
                    and not w.metadata.get("lab_binding")
                ]
        except Exception:
            logger.exception("mt5_user_release_failed")
            return False
        released = [self.release_account(account_id) for account_id in bound]
        return any(released)

    def _relogin_unanswered_accounts(self) -> None:
        """Safety net: logged in here, but the customer still sees "verifying"."""
        assert self.plane.provisioner is not None
        with self._lock:
            ready = {
                str(w.broker_account_id)
                for wid in self._slot_to_worker.values()
                if (w := self.plane.provisioner.get(wid)) is not None
                and w.lifecycle is WorkerLifecycleState.READY
                and not w.metadata.get("lab_binding")
            }
        if not ready:
            return
        from app.application.services.customer_account_assignment import (
            accounts_awaiting_answer,
        )

        for account_id in accounts_awaiting_answer(ready):
            logger.warning("mt5_ready_account_still_verifying")
            self.release_account(account_id)

    def sweep_soon(self) -> None:
        """A customer changed something: check bound accounts now."""
        self._swept_at = 0.0
        worker_wakeup.wake()

    def _release_finished_accounts(self) -> None:
        """Free terminals of accounts that were removed or have no plan left."""
        now = time.monotonic()
        if self._swept_at and now - self._swept_at < _SWEEP_SECONDS:
            return
        self._swept_at = now
        from app.application.services.customer_account_assignment import (
            finished_accounts,
        )

        for account_id, verified in finished_accounts(self._bound_account_ids()):
            if self.release_account(account_id) and verified:
                from app.application.services import broker_connect_verification as bcv

                bcv.mark_idle(account_id)
        self._relogin_unanswered_accounts()

    def slot_map(self, *, host_code: str) -> dict[str, Any]:
        """Which worker each slot has now. Polled every few seconds by the VPS."""
        self._release_finished_accounts()
        prefix = _slot_key(host_code, "")
        assert self.plane.provisioner is not None
        slots: dict[str, str] = {}
        free = False
        with self._lock:
            for key, wid in self._slot_to_worker.items():
                if not key.startswith(prefix) or wid in self._revoked_workers:
                    continue
                slots[key[len(prefix) :]] = str(wid)
                worker = self.plane.provisioner.get(wid)
                free = free or bool(worker and worker.metadata.get("lab_binding"))
        return {
            "ok": True,
            "slots": slots,
            "waiting": free and self._has_waiting_customer(),
        }

    def _bound_account_ids(self) -> set[str]:
        """Broker accounts already bound to a live (non-revoked) worker."""
        assert self.plane.provisioner is not None
        out: set[str] = set()
        for wid in list(self._slot_to_worker.values()):
            if wid in self._revoked_workers:
                continue
            w = self.plane.provisioner.get(wid)
            if w is not None and w.lifecycle is not WorkerLifecycleState.REVOKED:
                out.add(str(w.broker_account_id))
        return out

    def _bound_user_ids(self) -> set[str]:
        """Users that already own a live worker (one worker per user)."""
        assert self.plane.provisioner is not None
        out: set[str] = set()
        for wid in list(self._slot_to_worker.values()):
            if wid in self._revoked_workers:
                continue
            w = self.plane.provisioner.get(wid)
            if w is not None and w.lifecycle is not WorkerLifecycleState.REVOKED:
                out.add(str(w.user_id))
        return out

    @staticmethod
    def _account_active(broker_account_id: UUID) -> bool:
        from app.application.services.customer_account_assignment import (
            account_still_active,
        )

        return account_still_active(broker_account_id)

    def _has_waiting_customer(self) -> bool:
        from app.application.services.customer_account_assignment import (
            next_unassigned_account,
        )

        return (
            next_unassigned_account(
                taken_account_ids=self._bound_account_ids(),
                taken_user_ids=self._bound_user_ids(),
            )
            is not None
        )

    def require_worker(self, worker_id: UUID) -> WorkerRuntime:
        assert self.plane.provisioner is not None
        worker = self.plane.provisioner.get(worker_id)
        if worker is None:
            raise NotFoundError(
                "Worker not found", details={"worker_id": str(worker_id)}
            )
        if (
            worker.worker_id in self._revoked_workers
            or worker.lifecycle is WorkerLifecycleState.REVOKED
        ):
            raise AuthorizationError(
                "Worker assignment revoked",
                code="worker_revoked",
                details={"worker_id": str(worker_id)},
            )
        return worker

    def _is_lab_bound_assignment(self, worker: WorkerRuntime) -> bool:
        """True when the worker is a disposable lab binding (not SaaS ownership)."""
        meta = dict(worker.metadata or {})
        if meta.get("lab_binding") is True:
            return True
        host = str(meta.get("host_code") or "").strip()
        slot = str(meta.get("slot_id") or "").strip()
        if not host or not slot:
            # Fall back to slot map when metadata was stripped on hydrate.
            mapped = self._worker_to_slot.get(worker.worker_id, "")
            if "::" in mapped:
                host, slot = mapped.split("::", 1)
        if not host or not slot:
            return False
        lab_user, lab_acct = lab_ids_for_slot(host_code=host, slot_id=slot)
        return worker.user_id == lab_user and worker.broker_account_id == lab_acct

    def lab_assignment_gate(self, worker: WorkerRuntime) -> str | None:
        """Fail-closed gate for staging lab enqueue.

        Registration alone is never enough. Returns an error code or None.
        """
        if worker.user_id is None or worker.broker_account_id is None:
            return "assignment_incomplete"
        if worker.last_heartbeat_at is None:
            return "heartbeat_required"
        login_ok = bool((worker.account_login_verified or "").strip())
        server_ok = bool((worker.server_verified or "").strip())
        if login_ok and server_ok:
            return None
        meta = dict(worker.metadata or {})
        # Staging lab attestation must be explicit after heartbeat — never
        # inferred solely from register-time lab_binding.
        if (
            self._is_lab_bound_assignment(worker)
            and meta.get("staging_lab_assignment_verified") is True
        ):
            return None
        return "assignment_unverified"

    def attest_staging_lab_assignment(self, *, worker_id: UUID) -> dict[str, Any]:
        """Mark a lab-bound worker assignment verified for staging enqueue only.

        Requires a prior heartbeat. Never sets production eligibility. Never
        exposes credentials.
        """
        worker = self.require_worker(worker_id)
        if worker.last_heartbeat_at is None:
            raise AuthorizationError(
                "Heartbeat required before lab assignment attestation",
                code="heartbeat_required",
                details={"worker_id": str(worker_id)},
            )
        if not self._is_lab_bound_assignment(worker):
            raise AuthorizationError(
                "Only lab-bound staging workers may be attested",
                code="lab_binding_required",
                details={"worker_id": str(worker_id)},
            )
        meta = dict(worker.metadata or {})
        meta["lab_binding"] = True
        meta["staging_lab_assignment_verified"] = True
        meta["staging_lab_assignment_verified_at"] = datetime.now(UTC).isoformat()
        assert self.plane.provisioner is not None
        updated = self.plane.provisioner.save(_with_metadata(worker, meta))
        self._persist(updated)
        return {
            "ok": True,
            "worker_id": str(updated.worker_id),
            "staging_lab_assignment_verified": True,
            "live_submit_allowed": False,
            "credentials_exposed": False,
        }

    def get_assignment(self, worker_id: UUID) -> dict[str, Any]:
        worker = self.require_worker(worker_id)
        return {
            "ok": True,
            "assignment": self._public(worker),
            "credentials": {
                "authorized": True,
                "credentials_exposed": False,
                "note": (
                    "Auth material is never returned by the control plane. "
                    "Local demo login uses QF_DEMO_* on the Windows host until "
                    "vault unwrap is wired for Connect UI."
                ),
            },
        }

    def heartbeat(
        self,
        *,
        worker_id: UUID,
        slot_id: str | None = None,
        lifecycle: str | None = None,
        ready: bool | None = None,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        worker = self.require_worker(worker_id)
        # Slot binding check when provided.
        if slot_id:
            expected = self._worker_to_slot.get(worker_id, "")
            if expected and not expected.endswith(f"::{slot_id.strip().lower()}"):
                raise AuthorizationError(
                    "Worker is not assigned to this slot",
                    code="slot_mismatch",
                    details={"worker_id": str(worker_id), "slot_id": slot_id},
                )
        updated = self.plane.heartbeat(
            worker_id=worker.worker_id, user_id=worker.user_id, now=now
        )
        # Optional lifecycle hint from agent (non-secret health only).
        if lifecycle and lifecycle != updated.lifecycle.value:
            try:
                target = WorkerLifecycleState(lifecycle)
                if target in {
                    WorkerLifecycleState.STARTING,
                    WorkerLifecycleState.AUTHENTICATING,
                    WorkerLifecycleState.VERIFYING,
                    WorkerLifecycleState.READY,
                    WorkerLifecycleState.DISCONNECTED,
                    WorkerLifecycleState.ERROR,
                    WorkerLifecycleState.RECONNECTING,
                }:
                    # Only apply if transition is valid; otherwise keep heartbeat.
                    with contextlib.suppress(ValidationError):
                        updated = self.plane.provisioner.save(  # type: ignore[union-attr]
                            updated.with_lifecycle(target)
                        )
            except ValueError:
                pass
        _ = ready  # informational; READY still requires verify path
        self._persist(updated)
        return {"ok": True, "idempotent": True, **self._public(updated)}

    def record_account_balance(self, worker_id: UUID, account: dict[str, str]) -> None:
        """Keep the owner's page current. Display only, never used for risk."""
        worker = self.require_worker(worker_id)
        if not worker.metadata.get("lab_binding"):
            _persist_verified_balance(worker.broker_account_id, account)

    def record_journal(self, worker_id: UUID, report: dict[str, Any]) -> dict[str, Any]:
        """File the slot's trades in its owner's journal. Display only."""
        from app.application.services.broker_sync import apply_slot_journal

        worker = self.require_worker(worker_id)
        if worker.metadata.get("lab_binding") or worker.broker_account_id is None:
            return {"ok": False, "error": "no_customer_account"}
        return apply_slot_journal(str(worker.broker_account_id), report)

    def report_health(
        self,
        *,
        worker_id: UUID,
        cpu_percent: float = 0.0,
        ram_percent: float = 0.0,
        disk_percent: float = 0.0,
        healthy: bool = True,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        worker = self.require_worker(worker_id)
        # Host metrics only — strip any accidental secret keys.
        safe_details = {
            k: v
            for k, v in dict(details or {}).items()
            if "password" not in str(k).lower()
            and "secret" not in str(k).lower()
            and "token" not in str(k).lower()
        }
        self.plane.capacity.update_metrics(
            worker.host_id,
            cpu_percent=cpu_percent,
            ram_percent=ram_percent,
            disk_percent=disk_percent,
            healthy=healthy,
        )
        hb = self.plane.heartbeat(worker_id=worker.worker_id, user_id=worker.user_id)
        self._persist(hb)
        return {
            "ok": True,
            **self._public(hb),
            "host_metrics_accepted": True,
            "details_keys": sorted(safe_details.keys()),
        }

    def release(self, *, worker_id: UUID) -> dict[str, Any]:
        worker = self.require_worker(worker_id)
        stopped = self.plane.provisioner.stop(  # type: ignore[union-attr]
            worker_id=worker.worker_id, user_id=worker.user_id
        )
        self._persist(stopped)
        return {"ok": True, **self._public(stopped)}

    def revoke(self, *, worker_id: UUID) -> dict[str, Any]:
        assert self.plane.provisioner is not None
        worker = self.plane.provisioner.get(worker_id)
        if worker is None:
            raise NotFoundError(
                "Worker not found", details={"worker_id": str(worker_id)}
            )
        revoked = self.plane.provisioner.revoke(
            worker_id=worker.worker_id, user_id=worker.user_id
        )
        with self._lock:
            self._revoked_workers.add(worker.worker_id)
            key = self._worker_to_slot.pop(worker.worker_id, None)
            if key:
                self._slot_to_worker.pop(key, None)
        try:
            from app.infrastructure.persistence import (
                postgres_mt5_worker_control_plane as cp_store,
            )

            mark_revoked = cp_store.mark_revoked

            mark_revoked(worker.worker_id)
        except Exception:
            logger.warning("mt5_worker_cp_mark_revoked_failed")
        self._persist(revoked)
        logger.info("mt5_worker_revoked worker_id=%s", worker.worker_id)
        return {"ok": True, **self._public(revoked)}

    def reconnect(self, *, worker_id: UUID) -> dict[str, Any]:
        worker = self.require_worker(worker_id)
        assert self.plane.supervisor is not None
        updated, delay = self.plane.supervisor.request_reconnect(
            worker_id=worker.worker_id, user_id=worker.user_id
        )
        self._persist(updated)
        return {
            "ok": True,
            "reconnect_backoff_seconds": delay,
            **self._public(updated),
        }

    def scan_stale(self, *, now: datetime | None = None) -> dict[str, Any]:
        stale = self.plane.scan_stale(now=now)
        for worker in stale:
            self._persist(worker)
        return {
            "ok": True,
            "stale_count": len(stale),
            "workers": [self._public(w) for w in stale],
        }

    def report_verification(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Persist redacted broker verification evidence. Never stores passwords.

        When a portable slot reports successful DEMO/LIVE auth (`trade_allowed`
        and login/server), also promote the bound control-plane worker to READY
        so Phase 11 section C identity fields are populated. Failures never
        invent READY.
        """
        from app.domain.broker_connectivity.broker_verification_evidence import (
            ingest_worker_report,
            ops_snapshot,
        )

        reporter = str(payload.get("worker_id") or "").strip()
        if reporter:
            key = _slot_key(
                str(payload.get("host_code") or ""), str(payload.get("slot_id") or "")
            )
            with self._lock:
                current = self._slot_to_worker.get(key)
            if current is not None and str(current) != reporter:
                # A late answer about an account that was disconnected: the slot
                # belongs to another customer now and must not inherit it.
                logger.info("verification_report_outdated slot=%s", key)
                return {
                    "ok": True,
                    "outdated": True,
                    "credentials_exposed": False,
                    "worker_ready_applied": False,
                    "worker": None,
                }

        entry = ingest_worker_report(payload)
        try:
            from app.infrastructure.persistence import (
                postgres_mt5_broker_verification as ver_store,
            )

            ver_store.upsert_evidence(entry)
        except Exception:
            logger.warning("mt5_broker_verification_pg_persist_failed")

        self._record_connect_verification(payload)
        worker_status: dict[str, Any] | None = None
        applied = self._apply_slot_verification_to_worker(payload)
        if applied is not None:
            worker_status = self._public(applied)

        return {
            "ok": True,
            "credentials_exposed": False,
            "broker_slug": entry.get("broker_slug"),
            "connectable": bool(entry.get("connectable")),
            "connection_status": entry.get("connection_status"),
            "worker_ready_applied": worker_status is not None
            and bool(worker_status.get("ready")),
            "worker": worker_status,
            "evidence": ops_snapshot(),
        }

    def _record_connect_verification(self, payload: dict[str, Any]) -> None:
        """Tell the customer whether MT5 accepted their account (never 'saved')."""
        from app.application.services import broker_connect_verification as bcv

        key = _slot_key(
            str(payload.get("host_code") or ""), str(payload.get("slot_id") or "")
        )
        with self._lock:
            worker_id = self._slot_to_worker.get(key)
        if worker_id is None or worker_id in self._revoked_workers:
            return
        assert self.plane.provisioner is not None
        worker = self.plane.provisioner.get(worker_id)
        if worker is None or worker.metadata.get("lab_binding"):
            return
        account_id = worker.broker_account_id
        if bool(payload.get("ok")) and bool(payload.get("trade_allowed")):
            bcv.mark(account_id, state=bcv.CONNECTED)
            _persist_verified_environment(account_id, payload)
            _persist_verified_balance(account_id, payload)
            _record_verified_server(account_id)
            env = _verified_or_stored_environment(account_id, payload)
            # The customer agreed on the connect form: no second "Start" press.
            # Only with the account type MT5 itself reported, never a guess.
            from app.application.services.customer_auto_start import (
                auto_start_after_verification,
            )

            auto_start_after_verification(
                broker_account_id=account_id,
                user_id=worker.user_id,
                environment=_reported_environment(payload),
            )
            # Verified. Without an active subscription the robot does not
            # trade, so the terminal is handed back for other customers; the
            # account stays verified/connected in the user's UI.
            from app.application.services.entitlements import (
                check_trading_entitlement,
            )

            if not check_trading_entitlement(
                user_id=worker.user_id, environment=env or None
            ).allowed:
                bcv.mark_idle(account_id)
                try:
                    self.revoke(worker_id=worker_id)
                except Exception:
                    logger.warning("verified_unsubscribed_worker_release_failed")
            return
        verdict = bcv.classify_failure(str(payload.get("error") or ""))
        if verdict is None:
            # Our side (terminal/IPC): retry, still verifying. Admins see why.
            error = str(payload.get("error") or "")
            self._note_worker_error(worker, error)
            if error.startswith("broker_not_reached"):
                bcv.mark(
                    account_id,
                    state=bcv.VERIFYING,
                    code="SERVER_NOT_REACHED",
                    message=bcv.SERVER_NOT_REACHED_MESSAGE,
                )
            return
        state, code, message = verdict
        if (
            code == "INVALID_CREDENTIALS"
            and bcv.is_auth_failure(str(payload.get("error") or ""))
            and bcv.count_auth_failure(account_id) < bcv.AUTH_FAILURES_BEFORE_REJECT
        ):
            return  # first -6 may be a cold terminal: retry before rejecting
        bcv.mark(account_id, state=state, code=code, message=message)
        # Free the slot: a rejected account is not kept on a terminal.
        try:
            self.revoke(worker_id=worker_id)
        except Exception:
            logger.warning("rejected_account_worker_revoke_failed")

    def _note_worker_error(self, worker: WorkerRuntime, error: str) -> None:
        """Keep the last terminal problem on the worker row (no secrets)."""
        if error.startswith("broker_not_reached"):
            note = "broker_server_unknown_on_vps"
        else:
            note = "terminal_no_answer" if "(-10005" in error else error[:80]
        assert self.plane.provisioner is not None
        try:
            self._persist(self.plane.provisioner.save(replace(worker, last_error=note)))
        except Exception:
            logger.warning("mt5_worker_error_note_failed")

    def _apply_slot_verification_to_worker(
        self, payload: dict[str, Any]
    ) -> WorkerRuntime | None:
        """Bind successful MT5 verify evidence onto the registered slot worker."""
        host_code = str(payload.get("host_code") or "").strip()
        slot_id = str(payload.get("slot_id") or "").strip()
        login = str(payload.get("login") or "").strip()
        server = str(payload.get("server") or "").strip()
        trade_allowed = bool(payload.get("trade_allowed"))
        ok_flag = payload.get("ok")
        success = bool(ok_flag is True or ok_flag is None) and trade_allowed
        if not success or not host_code or not slot_id or not login or not server:
            return None

        key = _slot_key(host_code, slot_id)
        with self._lock:
            worker_id = self._slot_to_worker.get(key)
        if worker_id is None:
            # Best-effort hydrate then retry once.
            self.hydrate_from_postgres()
            with self._lock:
                worker_id = self._slot_to_worker.get(key)
        if worker_id is None:
            logger.info(
                "verification_worker_slot_unbound host=%s slot=%s",
                host_code,
                slot_id,
            )
            return None
        if worker_id in self._revoked_workers:
            return None

        worker = self.require_worker(worker_id)
        # The terminal must be logged into the assigned customer's account.
        # A slot that reports another login is never marked ready.
        from app.application.services.worker_credential_vault import (
            assigned_account_login,
        )

        expected = assigned_account_login(
            broker_account_id=worker.broker_account_id, user_id=worker.user_id
        )
        if expected is not None and expected != login:
            logger.warning(
                "verification_login_mismatch host=%s slot=%s",
                host_code,
                slot_id,
            )
            return None
        assert self.plane.supervisor is not None
        session = str(
            payload.get("runtime_session_id")
            or worker.runtime_session_id
            or f"verify-{slot_id}"
        )
        updated = self.plane.supervisor.advance_start_auth_verify(
            worker_id=worker.worker_id,
            user_id=worker.user_id,
            login=login,
            server=server,
            trade_allowed=True,
            runtime_session_id=session,
        )
        self._persist(updated)
        return updated

    def ops_summary(self) -> dict[str, Any]:
        """Admin/ops snapshot of workers + verification evidence (no passwords)."""
        from app.domain.broker_connectivity.broker_verification_evidence import (
            ops_snapshot,
        )
        from app.domain.broker_connectivity.mt5_server_catalogue import (
            catalogue_snapshot,
        )
        from app.domain.broker_connectivity.verification_matrix import (
            build_verification_matrix,
        )

        assert self.plane.provisioner is not None
        by_id = getattr(self.plane.provisioner, "_by_id", {})
        workers = [self._public(w) for w in by_id.values()]
        hosts = self.plane.capacity.summary()
        control_plane_rows = 0
        try:
            from app.infrastructure.persistence import (
                postgres_mt5_worker_control_plane as cp_store,
            )

            if cp_store.table_ready():
                control_plane_rows = len(cp_store.load_all_workers() or [])
        except Exception:
            control_plane_rows = 0
        lifecycle_ready = sum(1 for w in workers if w.get("ready") is True)
        dispatch_ready = sum(1 for w in workers if w.get("dispatch_ready") is True)
        reason_counts: dict[str, int] = {}
        for w in workers:
            for reason in w.get("not_ready_reasons") or []:
                reason_counts[str(reason)] = reason_counts.get(str(reason), 0) + 1
        return {
            "ok": True,
            "credentials_exposed": False,
            "live_submit_enabled": multi_account_live_submit_allowed(),
            "hosts": hosts,
            "workers": workers,
            "worker_count": len(workers),
            "ready_count": lifecycle_ready,
            "dispatch_ready_count": dispatch_ready,
            "not_ready_count": max(0, len(workers) - dispatch_ready),
            "not_ready_reason_counts": reason_counts,
            "control_plane_worker_count": control_plane_rows,
            "execution_workers_note": (
                "Runtime registration persists to mt5_worker_control_plane "
                "(authoritative for Windows agent heartbeat/lifecycle). "
                "public.execution_workers remains the Phase-1a ownership "
                "assignment registry and may stay at 0 until ownership-bound "
                "provisioning writes it. Do not treat the two tables as "
                "duplicates or auto-backfill without Owner approval."
            ),
            "verification": ops_snapshot(),
            "verification_matrix": build_verification_matrix(),
            "registry": catalogue_snapshot(),
            "note": (
                "Windows MT5 workers report heartbeats outbound to Railway. "
                "Brokers stay connectable=false until verification evidence exists. "
                "Existing Windows host retained — no new VPS. "
                "Host agents that target Staging will leave Production control-plane "
                "rows stale — that is expected until a dedicated Production agent "
                "onboarding is authorized."
            ),
        }

    def authorize_credentials(self, *, worker_id: UUID) -> dict[str, Any]:
        """Confirm assignment may access vault — never returns plaintext password."""
        worker = self.require_worker(worker_id)
        return {
            "ok": True,
            "authorized": True,
            "worker_id": str(worker.worker_id),
            "user_id": str(worker.user_id),
            "broker_account_id": str(worker.broker_account_id),
            "credentials_exposed": False,
            "login_verified": worker.account_login_verified,
            "server_verified": worker.server_verified,
            "note": "No decrypted credential payload is included in this response.",
        }

    def claim_sealed_credentials(self, *, worker_id: UUID) -> dict[str, Any]:
        """Issue a sealed envelope for the assigned worker only.

        Plaintext passwords are never present as a ``password`` JSON field.
        Lab mode uses ``QF_DEMO_*`` on the API host only when explicitly set
        for integration; production vault unwrap is preferred when wired.
        """
        worker = self.require_worker(worker_id)
        token = (self.plane.service_token or "").strip()
        if len(token) < 16:
            raise AuthorizationError(
                "Worker credential seal not configured",
                code="worker_seal_not_configured",
            )
        # The customer's own credentials from the encrypted vault, bound to
        # this worker's assigned account and its owner. Lab env material is
        # only a fallback when no vault row exists.
        from app.application.services.worker_credential_vault import (
            load_vault_credential,
        )

        vault = load_vault_credential(
            broker_account_id=worker.broker_account_id, user_id=worker.user_id
        )
        if vault is not None:
            login, server, secret = vault.login, vault.server, vault.password
        else:
            login = (
                worker.account_login_verified
                or (os.environ.get("QF_DEMO_LOGIN") or "").strip()
            )
            server = (
                worker.server_verified
                or (os.environ.get("QF_DEMO_SERVER") or "").strip()
            )
            secret = (os.environ.get("QF_DEMO_PASSWORD") or "").strip()
        # Never log secret. If no material, authorize=false without inventing.
        if not login or not server or not secret:
            return {
                "ok": True,
                "authorized": True,
                "credentials_exposed": False,
                "sealed": False,
                "worker_id": str(worker.worker_id),
                "broker_account_id": str(worker.broker_account_id),
                "error": "credential_material_unavailable",
                "note": (
                    "No sealed envelope issued. Provide authorized vault material "
                    "or QF_DEMO_* on the API for lab-only tests. NOT a successful "
                    "MT5 authentication proof."
                ),
            }
        sealed = seal_credential_material(
            service_token=token,
            worker_id=worker.worker_id,
            login=login,
            server=server,
            password=secret,
        )
        return {
            "ok": True,
            "credential_source": "vault" if vault is not None else "lab_env",
            **sealed,
        }

    def hydrate_from_postgres(self) -> int:
        """Restore in-memory indexes from durable table when available."""
        if self._hydrated:
            return 0
        self._hydrated = True
        try:
            from app.infrastructure.persistence import (
                postgres_mt5_worker_control_plane as cp_store,
            )

            load_all_workers = cp_store.load_all_workers
        except Exception:
            return 0
        try:
            rows = load_all_workers()
        except Exception:
            logger.warning("mt5_worker_cp_hydrate_failed")
            return 0
        restored = 0
        assert self.plane.provisioner is not None
        for row in rows:
            try:
                worker_id = UUID(str(row["worker_id"]))
                host_code = str(row.get("host_code") or "")
                slot_id = str(row.get("slot_id") or "")
                key = _slot_key(host_code, slot_id)
                user_id = (
                    UUID(str(row["user_id"]))
                    if row.get("user_id")
                    else uuid5(_LAB_NS, f"orphan-user:{worker_id}")
                )
                account_id = (
                    UUID(str(row["broker_account_id"]))
                    if row.get("broker_account_id")
                    else uuid5(_LAB_NS, f"orphan-acct:{worker_id}")
                )
                host_id = (
                    UUID(str(row["host_id"]))
                    if row.get("host_id")
                    else self.plane.capacity.ensure_host(
                        host_code=host_code or "unknown-host", max_terminals=8
                    ).host_id
                )
                lifecycle = WorkerLifecycleState(
                    str(row.get("lifecycle_status") or "pending")
                )
                lab_user, lab_acct = (
                    lab_ids_for_slot(host_code=host_code, slot_id=slot_id)
                    if host_code and slot_id
                    else (None, None)
                )
                restored_meta: dict[str, Any] = {
                    "restored": True,
                    "slot_id": slot_id,
                    "host_code": host_code,
                }
                if (
                    lab_user is not None
                    and user_id == lab_user
                    and account_id == lab_acct
                ):
                    restored_meta["lab_binding"] = True
                worker = WorkerRuntime(
                    worker_id=worker_id,
                    worker_code=f"restored-{slot_id or worker_id.hex[:8]}",
                    user_id=user_id,
                    broker_account_id=account_id,
                    host_id=host_id,
                    lifecycle=lifecycle,
                    runtime_session_id=str(row.get("runtime_session_id") or ""),
                    last_heartbeat_at=row.get("last_heartbeat_at"),
                    last_health_check_at=row.get("last_health_check_at"),
                    last_error=str(row.get("last_error") or ""),
                    attempt_count=int(row.get("attempt_count") or 0),
                    trade_allowed=row.get("trade_allowed"),
                    account_login_verified=str(row.get("account_login_verified") or ""),
                    server_verified=str(row.get("server_verified") or ""),
                    metadata=restored_meta,
                )
                self.plane.provisioner._by_id[worker_id] = worker
                if (
                    bool(row.get("revoked"))
                    or lifecycle is WorkerLifecycleState.REVOKED
                ):
                    self._revoked_workers.add(worker_id)
                else:
                    self._slot_to_worker[key] = worker_id
                    self._worker_to_slot[worker_id] = key
                    if lifecycle not in {
                        WorkerLifecycleState.STOPPED,
                        WorkerLifecycleState.REVOKED,
                    }:
                        self.plane.provisioner._active_by_user[user_id] = worker_id
                        self.plane.provisioner._active_by_account[account_id] = (
                            worker_id
                        )
                restored += 1
            except Exception:
                logger.exception("mt5_worker_cp_hydrate_row_failed")
        if restored:
            logger.info("mt5_worker_cp_hydrated count=%s", restored)
        return restored

    def _persist(self, worker: WorkerRuntime) -> None:
        slot = self._worker_to_slot.get(worker.worker_id, "")
        host_code = ""
        slot_id = ""
        if "::" in slot:
            host_code, slot_id = slot.split("::", 1)
        try:
            from app.infrastructure.persistence import (
                postgres_mt5_worker_control_plane as cp_store,
            )

            upsert_worker_row = cp_store.upsert_worker_row

            upsert_worker_row(
                {
                    "worker_id": str(worker.worker_id),
                    "host_code": host_code
                    or str(worker.metadata.get("host_code") or "unknown"),
                    "slot_id": slot_id
                    or str(worker.metadata.get("slot_id") or "unknown"),
                    "host_id": str(worker.host_id),
                    "user_id": str(worker.user_id),
                    "broker_account_id": str(worker.broker_account_id),
                    "lifecycle_status": worker.lifecycle.value,
                    "runtime_session_id": worker.runtime_session_id,
                    "platform": str(worker.metadata.get("platform") or "windows-local"),
                    "last_heartbeat_at": worker.last_heartbeat_at,
                    "last_health_check_at": worker.last_health_check_at,
                    "last_error": worker.last_error,
                    "attempt_count": worker.attempt_count,
                    "trade_allowed": worker.trade_allowed,
                    "account_login_verified": worker.account_login_verified,
                    "server_verified": worker.server_verified,
                    "revoked": worker.worker_id in self._revoked_workers
                    or worker.lifecycle is WorkerLifecycleState.REVOKED,
                    "metadata": worker.metadata,
                }
            )
        except Exception:
            logger.warning(
                "mt5_worker_cp_persist_failed worker_id=%s", worker.worker_id
            )


def _record_verified_server(account_id: Any) -> None:
    """Add the server MT5 just accepted to the shared verified list."""
    try:
        from app.application.services.verified_broker_servers import record
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT a.server, a.environment, b.slug FROM public.broker_accounts a "
            "JOIN public.brokers b ON b.id = a.broker_id WHERE a.id = $1::uuid",
            str(account_id),
        )
        if rows:
            record(
                str(rows[0]["slug"] or ""),
                str(rows[0]["server"] or ""),
                str(rows[0]["environment"] or ""),
            )
    except Exception:
        logger.warning("verified_server_hook_failed")


def _reported_environment(payload: dict[str, Any]) -> str:
    """demo/live as MT5 reported it ("" when the terminal could not say).

    Workers send the mapped ``environment``; older ones ``trade_mode``.
    """
    mode = str(payload.get("trade_mode") or "").strip().lower()
    if mode in {"demo", "contest"}:
        return "demo"
    if mode in {"real", "live"}:
        return "live"
    env = str(payload.get("environment") or "").strip().lower()
    return env if env in {"demo", "live"} else ""


def _persist_verified_balance(account_id: Any, payload: dict[str, Any]) -> None:
    """Keep the balance MT5 showed at login for the customer's own page."""
    values = {
        key: str(payload[key])
        for key in ("balance", "equity", "currency", "open_positions")
        if payload.get(key) not in (None, "")
    }
    login = str(payload.get("login") or "")
    if not values or not login:
        return
    values["synced_at"] = datetime.now(UTC).isoformat()
    try:
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "UPDATE public.broker_accounts "
            "SET metadata = coalesce(metadata, '{}'::jsonb) || $2::jsonb "
            "WHERE id = $1::uuid AND status <> 'revoked' "
            "AND external_account_id = $3",
            str(account_id),
            json.dumps(values),
            login,
        )
    except Exception:
        logger.warning("verified_balance_persist_failed")


def _persist_verified_environment(account_id: Any, payload: dict[str, Any]) -> None:
    """Store the account type MT5 reported (demo/live) on the account.

    Some brokers use one server for demo and real accounts (e.g. RoboForex-ECN),
    so the type guessed from the server name at sign-up can be wrong. Robot
    start and the free trial read this column. Never raises.
    """
    env = _reported_environment(payload)
    if not env:
        return
    try:
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "UPDATE public.broker_accounts SET environment = $2, updated_at = now() "
            "WHERE id = $1::uuid AND lower(coalesce(environment, '')) <> $2",
            str(account_id),
            env,
        )
    except Exception:
        logger.warning("verified_environment_persist_failed")


def _verified_or_stored_environment(account_id: Any, payload: dict[str, Any]) -> str:
    """demo/live for the entitlement check: MT5 trade_mode first, else stored."""
    env = _reported_environment(payload)
    if env:
        return env
    try:
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT environment FROM public.broker_accounts WHERE id = $1::uuid",
            str(account_id),
        )
        return str(rows[0]["environment"] or "").lower() if rows else ""
    except Exception:
        return ""


def _with_metadata(worker: WorkerRuntime, metadata: dict[str, Any]) -> WorkerRuntime:
    from app.domain.multi_account.execution_worker_registry import (
        assert_tenant_safe_worker_metadata,
    )

    return replace(
        worker,
        metadata=assert_tenant_safe_worker_metadata(metadata),
        updated_at=datetime.now(UTC),
    )
