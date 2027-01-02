"""Local multi-slot worker supervisor for the existing Windows machine.

Manages isolated portable slots independently. Failure of one slot must not
stop others. Does not enable LIVE multi-user order submission.
"""

from __future__ import annotations

import logging
import os
import threading
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from services.mt5_worker_agent.paths import slot_terminal_exe
from services.mt5_worker_agent.railway_client import (
    RailwayClientConfig,
    RailwayWorkerClient,
)
from services.mt5_worker_agent.resources import (
    host_memory_summary,
    sample_terminal_processes,
)
from services.mt5_worker_agent.slot_manager import (
    list_configured_slot_ids,
    prepare_portable_slot,
    slot_status,
    start_slot_terminal,
    stop_slot_terminal,
)

logger = logging.getLogger("quantforg.mt5_worker_agent.supervisor")


_RESET_AFTER_INIT_FAILURES = 3
_RESET_COOLDOWN_SEC = 1800.0
# Two terminals may start at the same time; a third would starve this host.
_MAX_PARALLEL_LOGINS = 2
_CHANGE_POLL_SECONDS = 5.0
# The server keeps the request open this long and answers at once on a change.
_CHANGE_WAIT_SECONDS = 20.0
# No list on this host knows the broker: others must not wait behind retries.
_UNREACHED_RETRY_SECONDS = 60.0
# An empty slot asks the server for work this often. A new customer does not wait
# for it: slot_map (every 5 s) reports a waiting account and clears the pause.
_EMPTY_SLOT_RETRY_SECONDS = 300.0
_PREWARM_SECONDS = 240.0
_PREWARM_MARK = "qf_prewarmed"
_EMPTY_SLOT_ERRORS = frozenset({"no_assignment", "credential_material_unavailable"})


# Balance and open trades in the journal; closed trades go within a minute.
JOURNAL_EVERY_SECONDS = 180.0


@dataclass
class SlotRuntimeState:
    slot_id: str
    prepared: bool = False
    terminal_pid: int | None = None
    lifecycle: str = "pending"
    ready: bool = False
    last_error: str = ""
    last_heartbeat_at: str | None = None
    verified_login: str = ""
    verified_server: str = ""
    init_failures: int = 0
    last_reset_at: float = 0.0
    worker_id: str = ""
    railway_ok: bool = False
    revoked: bool = False
    retry_at: float = 0.0
    job: threading.Thread | None = None
    cancel: threading.Event = field(default_factory=threading.Event)
    account: dict[str, str] = field(default_factory=dict)
    account_at: float = 0.0
    reader: threading.Thread | None = None
    journal_sent: str = ""  # newest deal already in the owner's journal
    journal_at: float = 0.0


@dataclass
class LocalWorkerSupervisor:
    host_code: str = field(
        default_factory=lambda: (
            os.environ.get("QF_WORKER_HOST_CODE") or "local-windows-1"
        )
    )
    slot_ids: list[str] = field(default_factory=list)
    states: dict[str, SlotRuntimeState] = field(default_factory=dict)
    railway: RailwayWorkerClient | None = None
    _prewarm: threading.Thread | None = None
    _map_version: str = ""
    _orders_due: bool = False
    _login_gate: threading.Semaphore = field(
        default_factory=lambda: threading.Semaphore(_MAX_PARALLEL_LOGINS)
    )

    def __post_init__(self) -> None:
        if not self.slot_ids:
            self.slot_ids = list_configured_slot_ids()
        for slot_id in self.slot_ids:
            self.states[slot_id] = SlotRuntimeState(slot_id=slot_id)
        if self.railway is None:
            try:
                self.railway = RailwayWorkerClient(RailwayClientConfig.from_env())
            except ValueError as exc:
                logger.warning("railway_client_unavailable reason=%s", exc)

    def prepare_all(self, *, force: bool = False) -> dict[str, Any]:
        results: dict[str, Any] = {}
        for slot_id in self.slot_ids:
            try:
                path = prepare_portable_slot(slot_id, force=force)
                self.states[slot_id].prepared = True
                self.states[slot_id].lifecycle = "provisioning"
                results[slot_id] = {"ok": True, "path": str(path)}
            except Exception as exc:
                self.states[slot_id].last_error = type(exc).__name__
                self.states[slot_id].lifecycle = "error"
                results[slot_id] = {"ok": False, "error": type(exc).__name__}
                logger.exception("prepare_slot_failed slot=%s", slot_id)
        return results

    def start_all_terminals(self) -> dict[str, Any]:
        results: dict[str, Any] = {}
        for slot_id in self.slot_ids:
            try:
                pid = start_slot_terminal(slot_id)
                st = self.states[slot_id]
                st.terminal_pid = pid
                st.lifecycle = "starting"
                st.ready = False
                results[slot_id] = {"ok": True, "pid": pid}
            except Exception as exc:
                self.states[slot_id].last_error = type(exc).__name__
                self.states[slot_id].lifecycle = "error"
                results[slot_id] = {"ok": False, "error": type(exc).__name__}
                logger.exception("start_slot_failed slot=%s", slot_id)
        return results

    def stop_slot(self, slot_id: str) -> bool:
        ok = stop_slot_terminal(slot_id)
        st = self.states[slot_id]
        st.lifecycle = "stopped"
        st.ready = False
        st.terminal_pid = None
        return ok

    def stop_all(self) -> dict[str, bool]:
        return {slot_id: self.stop_slot(slot_id) for slot_id in self.slot_ids}

    def refresh_status(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for slot_id in self.slot_ids:
            status = slot_status(slot_id)
            st = self.states[slot_id]
            st.prepared = status.prepared
            st.terminal_pid = status.pid
            rows.append(
                {
                    "slot_id": slot_id,
                    "prepared": status.prepared,
                    "portable": status.portable,
                    "process_running": status.process_running,
                    "pid": status.pid,
                    "lifecycle": st.lifecycle,
                    "ready": st.ready,
                    "last_error": st.last_error,
                    "terminal_exe": status.terminal_exe,
                    "worker_id": st.worker_id,
                    "railway_ok": st.railway_ok,
                    "revoked": st.revoked,
                }
            )
        return rows

    def register_with_railway(self) -> dict[str, Any]:
        """Register host + each slot with the Railway control plane."""
        if self.railway is None:
            return {"ok": False, "error": "railway_client_unavailable"}
        host = self.railway.register_host(
            host_code=self.host_code,
            max_terminals=max(4, len(self.slot_ids)),
        )
        results: dict[str, Any] = {"host": host, "slots": {}}
        for slot_id in self.slot_ids:
            st = self.states[slot_id]
            if st.revoked:
                results["slots"][slot_id] = {"ok": False, "error": "revoked"}
                continue
            resp = self.railway.register_worker(
                host_code=self.host_code, slot_id=slot_id
            )
            ok = bool(resp.get("ok")) and bool(resp.get("worker_id"))
            if ok:
                st.worker_id = str(resp["worker_id"])
                st.railway_ok = True
                st.lifecycle = str(resp.get("lifecycle") or st.lifecycle)
                st.revoked = bool(resp.get("revoked"))
            else:
                st.railway_ok = False
                st.last_error = str(resp.get("error") or "register_failed")
            results["slots"][slot_id] = resp
            logger.info(
                "railway_register slot=%s ok=%s worker_id=%s",
                slot_id,
                ok,
                st.worker_id or "-",
            )
        return {"ok": all(v.get("ok") for v in results["slots"].values()), **results}

    def fetch_assignments(self) -> dict[str, Any]:
        if self.railway is None:
            return {"ok": False, "error": "railway_client_unavailable"}
        out: dict[str, Any] = {}
        for slot_id, st in self.states.items():
            if not st.worker_id:
                out[slot_id] = {"ok": False, "error": "not_registered"}
                continue
            resp = self.railway.get_assignment(worker_id=st.worker_id)
            if resp.get("status") == 401 or resp.get("status") == 403:
                st.revoked = True
                st.railway_ok = False
            out[slot_id] = resp
        return out

    def heartbeat_once(self) -> dict[str, Any]:
        now = datetime.now(UTC).isoformat()
        payload: dict[str, Any] = {
            "host_code": self.host_code,
            "at": now,
            "slots": self.refresh_status(),
            "resources": {
                "terminals": [
                    {
                        "pid": s.pid,
                        "exe_path": s.exe_path,
                        "working_set_mb": s.working_set_mb,
                        "cpu_seconds": s.cpu_seconds,
                    }
                    for s in sample_terminal_processes()
                ],
                "host_memory": host_memory_summary(),
            },
            "railway": {},
        }
        for slot_id, st in self.states.items():
            st.last_heartbeat_at = now
            if self.railway is None or not st.worker_id or st.revoked:
                continue
            try:
                hb = self.railway.heartbeat(
                    worker_id=st.worker_id,
                    slot_id=slot_id,
                    lifecycle=st.lifecycle,
                    ready=st.ready,
                    account=self._take_account(st),
                )
            except Exception as exc:  # connection reset / DNS / TLS during API redeploy
                hb = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
            payload["railway"][slot_id] = {
                "ok": bool(hb.get("ok")),
                "status": hb.get("status"),
                "error": hb.get("error"),
            }
            if hb.get("status") in {401, 403} or hb.get("revoked"):
                st.revoked = True
                st.ready = False
                st.railway_ok = False
                st.last_error = "revoked_or_unauthorized"
                logger.warning("railway_heartbeat_revoked slot=%s", slot_id)
            elif hb.get("ok"):
                st.railway_ok = True
            else:
                st.railway_ok = False
                # Network blip — keep worker_id for reconnect; do not clear.
                logger.warning(
                    "railway_heartbeat_failed slot=%s error=%s",
                    slot_id,
                    hb.get("error"),
                )
        return payload

    @staticmethod
    def _take_account(st: SlotRuntimeState) -> dict[str, str]:
        """The newest balance, once, and only of the account verified here."""
        account, st.account = st.account, {}
        if not st.ready or account.get("login") != st.verified_login:
            return {}
        return account

    def _send_journal(
        self, st: SlotRuntimeState, report: Any, cancel: threading.Event
    ) -> None:
        """Fill the owner's journal. The full history goes only when it changed."""
        if self.railway is None or not isinstance(report, dict) or not st.worker_id:
            return
        login = str((report.get("account") or {}).get("login") or "")
        if not st.ready or not login or login != st.verified_login:
            return
        deals = report.get("deals")
        mark = ""
        if deals is not None:
            mark = f"{login}:{len(deals)}:{deals[-1]['ticket'] if deals else 0}"
            if mark == st.journal_sent:
                report = {k: v for k, v in report.items() if k != "deals"}
        unchanged = "deals" not in report
        if unchanged and time.monotonic() - st.journal_at < JOURNAL_EVERY_SECONDS:
            return
        if cancel.is_set():
            return
        try:
            sent = self.railway.send_journal(worker_id=st.worker_id, report=report)
        except Exception as exc:
            logger.warning("journal_send_failed error=%s", type(exc).__name__)
            return
        st.journal_at = time.monotonic()
        if sent.get("ok") and mark:
            st.journal_sent = mark

    def read_accounts(self) -> None:
        """Refresh the balance of logged-in slots in the background."""
        from services.mt5_worker_agent import account_watch

        def job(exe: Path, st: SlotRuntimeState, cancel: threading.Event) -> None:
            try:
                account = account_watch.read_account(exe, cancel=cancel)
            except Exception:
                logger.exception("account_read_failed slot=%s", st.slot_id)
                return
            journal = account.pop("journal", None)
            if account and not cancel.is_set():
                st.account = account
                self._send_journal(st, journal, cancel)

        for slot_id, st in self.states.items():
            if not st.ready or (st.reader is not None and st.reader.is_alive()):
                continue
            now = time.monotonic()
            if st.account_at and now - st.account_at < account_watch.READ_EVERY_SECONDS:
                continue
            st.account_at = now
            exe = Path(self.terminal_exe_for(slot_id))
            st.reader = threading.Thread(
                target=job, args=(exe, st, st.cancel), daemon=True
            )
            st.reader.start()

    def refresh_registrations(
        self, *, changed: frozenset[str] = frozenset(), skip_idle: bool = False
    ) -> dict[str, Any]:
        """Re-register slots that are not ready (idempotent on the backend).

        A free lab slot is re-provisioned by the backend for the next waiting
        customer account; the slot then picks up its new worker id here.
        ``changed`` names slots whose account was taken away on the backend:
        those are re-registered even while they are ready.
        """
        if self.railway is None:
            return {"ok": False, "error": "railway_client_unavailable"}
        out: dict[str, Any] = {}
        for slot_id, st in self.states.items():
            if st.ready and slot_id not in changed:
                continue
            if skip_idle and st.worker_id and self._idle(st):
                continue
            resp = self.railway.register_worker(
                host_code=self.host_code, slot_id=slot_id
            )
            new_id = str(resp.get("worker_id") or "")
            if resp.get("ok") and new_id:
                if new_id != st.worker_id:
                    if st.worker_id:
                        self._release_session(slot_id, st)
                    logger.info("slot_rebound slot=%s worker_id=%s", slot_id, new_id)
                rebound = new_id != st.worker_id
                st.worker_id = new_id
                st.revoked = bool(resp.get("revoked"))
                st.railway_ok = True
                if rebound:
                    self.start_logins()  # do not wait for the other slots
            out[slot_id] = {"ok": bool(resp.get("ok")), "worker_id": new_id or None}
        return {"ok": True, "slots": out}

    @staticmethod
    def _idle(st: SlotRuntimeState) -> bool:
        """Empty, and asked for work not long ago."""
        return st.last_error in _EMPTY_SLOT_ERRORS and time.monotonic() < st.retry_at

    def _release_session(self, slot_id: str, st: SlotRuntimeState) -> None:
        """Log the previous customer out: stop a login, close MT5, forget it.

        Open trades are not touched; they stay at the broker with their stop
        loss and take profit.
        """
        from services.mt5_worker_agent.mt5_session import (
            clear_portable_saved_login,
            kill_slot_terminals,
        )

        st.cancel.set()
        for thread in (st.job, st.reader):
            if thread is not None:
                thread.join(15)
        st.cancel = threading.Event()
        st.job = None
        st.reader = None
        st.account = {}
        st.account_at = 0.0
        st.journal_sent = ""
        st.journal_at = 0.0
        st.ready = False
        st.verified_login = ""
        st.verified_server = ""
        st.last_error = ""
        st.init_failures = 0
        st.retry_at = 0.0
        try:
            exe = Path(self.terminal_exe_for(slot_id))
            if exe.is_file():
                kill_slot_terminals(exe)
                clear_portable_saved_login(exe)
            logger.info("slot_session_released slot=%s", slot_id)
        except Exception:
            logger.exception("slot_session_release_failed slot=%s", slot_id)

    def changed_slots(self, *, wait: float = 0.0) -> frozenset[str] | None:
        """Slots the backend has re-assigned; None = nothing to do or unknown."""
        if self.railway is None:
            return None
        try:
            resp = self.railway.slot_map(
                host_code=self.host_code, wait=wait, seen=self._map_version
            )
        except Exception:
            self._map_version = ""
            return None
        version = str(resp.get("version") or "")
        # Something happened: a new or removed account, or a customer's order.
        self._orders_due = bool(self._map_version) and version != self._map_version
        self._map_version = version
        remote = resp.get("slots")
        if not resp.get("ok") or not isinstance(remote, dict):
            return None
        changed = frozenset(
            slot_id
            for slot_id, st in self.states.items()
            if st.worker_id and str(remote.get(slot_id) or "") != st.worker_id
        )
        return changed if changed or resp.get("waiting") else None

    def wait_for_change(self, seconds: float) -> None:
        """Sleep, but act within seconds when an account comes or goes."""
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            left = max(0.0, deadline - time.monotonic())
            if self._map_version:
                changed = self.changed_slots(wait=min(_CHANGE_WAIT_SECONDS, left))
            else:  # an older server, or it did not answer: ask every few seconds
                time.sleep(min(_CHANGE_POLL_SECONDS, left))
                changed = self.changed_slots()
            if self._orders_due:
                self._orders_due = False
                self.deliver_orders()
            if changed is not None:
                try:
                    self.refresh_registrations(changed=changed)
                except Exception:
                    logger.exception("slot_refresh_cycle_failed")
                self.start_logins()

    def start_logins(self) -> None:
        """One background login per slot that needs one; never blocks."""
        for slot_id, st in self.states.items():
            if st.ready or st.revoked or not st.worker_id:
                continue
            if st.job is not None and st.job.is_alive():
                continue
            if time.monotonic() < st.retry_at:
                continue
            st.job = threading.Thread(
                target=self._login_job,
                args=(slot_id, st.cancel),
                name=f"slot-login-{slot_id}",
                daemon=True,
            )
            st.job.start()

    def prewarm_free_slots(self) -> None:
        """Let a new, empty slot do MT5's slow first start before a customer comes.

        The first start compiles MT5's own examples for minutes. One slot at a
        time, without any account, and only once per slot.
        """
        if self._prewarm is not None and self._prewarm.is_alive():
            return
        for slot_id, st in self.states.items():
            if st.ready or (st.job is not None and st.job.is_alive()):
                continue
            if st.last_error not in _EMPTY_SLOT_ERRORS:
                continue
            exe = Path(self.terminal_exe_for(slot_id))
            if not exe.is_file() or (exe.parent / _PREWARM_MARK).exists():
                continue
            self._prewarm = threading.Thread(
                target=self._prewarm_job, args=(slot_id, exe), daemon=True
            )
            self._prewarm.start()
            return

    def _prewarm_job(self, slot_id: str, exe: Path) -> None:
        import subprocess

        try:
            (exe.parent / _PREWARM_MARK).write_text("1", encoding="ascii")
            proc = subprocess.Popen(  # noqa: S603
                [str(exe), "/portable"], cwd=str(exe.parent)
            )
            logger.info("slot_prewarm_started slot=%s", slot_id)
            try:
                # A customer's login closes this terminal itself.
                proc.wait(_PREWARM_SECONDS)
            except subprocess.TimeoutExpired:
                proc.kill()  # only the process started here
            logger.info("slot_prewarm_done slot=%s", slot_id)
        except Exception:
            logger.exception("slot_prewarm_failed slot=%s", slot_id)

    def _login_job(self, slot_id: str, cancel: threading.Event) -> None:
        from services.mt5_worker_agent.auth_process import CANCELLED
        from services.mt5_worker_agent.broker_reach import login_with_server_lists
        from services.mt5_worker_agent.mt5_session import Mt5VerifyResult

        def _login(**kwargs: Any) -> Any:
            while not self._login_gate.acquire(timeout=1.0):
                if cancel.is_set():
                    break
            else:
                try:
                    return login_with_server_lists(cancel=cancel, **kwargs)
                finally:
                    self._login_gate.release()
            return Mt5VerifyResult(ok=False, trade_allowed=False, error=CANCELLED)

        try:
            self._log_provision_outcome(
                self.provision_assigned_accounts(authenticate=_login, only=slot_id)
            )
        except Exception:
            logger.exception("slot_provision_cycle_failed slot=%s", slot_id)

    def provision_assigned_accounts(
        self,
        *,
        authenticate: Any | None = None,
        unwrap: Any | None = None,
        only: str | None = None,
    ) -> dict[str, Any]:
        """Log each assigned slot into its customer's own MT5 account.

        For every registered, not-yet-ready slot with an assignment: claim the
        sealed envelope (vault credentials of exactly that account), unwrap it
        locally, authenticate on the slot's isolated portable terminal, and
        report redacted evidence. ``ready`` follows MT5's real trade_allowed;
        an authenticated account that cannot trade stays not ready. The
        password exists only in this call's memory and is never logged.
        """
        if self.railway is None:
            return {"ok": False, "error": "railway_client_unavailable"}
        token = (os.environ.get("WORKER_SERVICE_TOKEN") or "").strip()
        if len(token) < 16:
            return {"ok": False, "error": "worker_service_token_missing"}
        if authenticate is None:
            from services.mt5_worker_agent.mt5_session import authenticate_and_verify

            authenticate = authenticate_and_verify
        if unwrap is None:
            from app.application.services.mt5_worker_credential_seal import (
                unwrap_credential_material,
            )

            unwrap = unwrap_credential_material
        out: dict[str, Any] = {}
        for slot_id, st in self.states.items():
            if only is not None and slot_id != only:
                continue
            if not st.worker_id or st.revoked or st.ready:
                continue
            worker_id = st.worker_id
            assign = self.railway.get_assignment(worker_id=worker_id)
            assignment = (assign or {}).get("assignment") or {}
            if not assignment.get("broker_account_id"):
                st.last_error = "no_assignment"
                out[slot_id] = {"ok": False, "error": "no_assignment"}
                continue
            claim = self.railway.claim_sealed_credentials(worker_id=worker_id)
            envelope = str((claim or {}).get("sealed_envelope") or "")
            if not envelope:
                st.last_error = str((claim or {}).get("error") or "no_envelope")
                if st.last_error in _EMPTY_SLOT_ERRORS:
                    st.retry_at = time.monotonic() + _EMPTY_SLOT_RETRY_SECONDS
                out[slot_id] = {"ok": False, "error": st.last_error}
                continue
            try:
                material = unwrap(
                    service_token=token,
                    worker_id=worker_id,
                    sealed_envelope=envelope,
                )
            except ValueError as exc:
                st.last_error = str(exc)
                out[slot_id] = {"ok": False, "error": st.last_error}
                continue
            try:
                result = authenticate(
                    terminal_exe=self.terminal_exe_for(slot_id),
                    login=int(material["login"]),
                    password=material["secret"],
                    server=material["server"],
                )
            except Exception as exc:  # terminal/IPC failure: retry next tick
                st.last_error = f"authenticate_error:{type(exc).__name__}"
                out[slot_id] = {"ok": False, "error": st.last_error}
                continue
            finally:
                material = {}
            if st.worker_id != worker_id or result.error == "cancelled:slot_released":
                # The account was disconnected meanwhile: say nothing about it,
                # the slot already belongs to someone else.
                out[slot_id] = {"ok": False, "error": "slot_released"}
                continue
            if str(result.error or "").startswith("initialize_failed"):
                st.init_failures += 1
                if st.init_failures >= _RESET_AFTER_INIT_FAILURES:
                    self._reset_slot(slot_id, st)
            else:
                st.init_failures = 0
            if str(result.error or "").startswith("broker_not_reached"):
                st.retry_at = time.monotonic() + _UNREACHED_RETRY_SECONDS
            trade_ok = bool(result.ok and result.trade_allowed)
            env = {0: "demo", 1: "demo", 2: "live"}.get(
                result.trade_mode if result.trade_mode is not None else -1, "unknown"
            )
            report = self.railway.report_verification(
                {
                    "ok": trade_ok,
                    "broker_slug": str(assignment.get("broker_slug") or "unknown"),
                    "environment": env,
                    "server": result.server,
                    "login": str(result.login or ""),
                    "trade_allowed": bool(result.trade_allowed),
                    "market_data_ok": bool(result.market_data_ok),
                    "balance": result.balance,
                    "equity": result.equity,
                    "currency": result.currency,
                    "symbols_total": result.symbols_total,
                    "quote_symbol": result.quote_symbol,
                    "host_code": self.host_code,
                    "slot_id": slot_id,
                    "worker_id": worker_id,
                    "source": "windows_mt5_customer_vault",
                    "error": result.error[:200],
                }
            )
            st.ready = trade_ok and bool(report.get("worker_ready_applied"))
            st.verified_login = str(result.login or "")
            st.verified_server = result.server
            st.last_error = "" if st.ready else (result.error or "not_ready")
            out[slot_id] = {
                "ok": st.ready,
                "trade_allowed": bool(result.trade_allowed),
                "error": st.last_error,
            }
            logger.info(
                "slot_provision slot=%s ready=%s trade_allowed=%s error=%s",
                slot_id,
                st.ready,
                bool(result.trade_allowed),
                st.last_error or "-",
            )
        return {"ok": True, "slots": out}

    def deliver_orders(self) -> None:
        """Claim and place customers' robot orders.

        The server decides at order time (subscription/trial, live switches,
        robot state, risk sizing, signal age); this only carries it out. Orders
        are only ever queued for an account that is logged in here.
        """
        serving = any(st.ready for st in self.states.values())
        if self.railway is None or not serving or not self._execute_enabled():
            return
        try:
            from services.mt5_worker_agent.main import cmd_railway_dispatch_poll

            cmd_railway_dispatch_poll(ack=True, execute=True, environment="auto")
        except Exception:
            logger.exception("dispatch_poll_in_supervisor_failed")

    def run_forever(self, *, interval_seconds: float = 30.0) -> None:
        logger.info(
            "local_supervisor_start host=%s slots=%s",
            self.host_code,
            ",".join(self.slot_ids),
        )
        if self.railway is not None:
            reg: dict[str, Any] = {}
            for attempt in range(1, 61):
                try:
                    reg = self.register_with_railway()
                    break
                except Exception:
                    logger.exception("railway_register_failed attempt=%s", attempt)
                    time.sleep(10.0)
            logger.info(
                "railway_register_complete ok=%s",
                reg.get("ok"),
            )
        next_update_check = time.monotonic() + 120.0
        while True:
            if time.monotonic() >= next_update_check:
                next_update_check = time.monotonic() + 300.0
                if self._self_update_enabled() and self._apply_self_update():
                    logger.warning("worker_restarting_for_update")
                    raise SystemExit(0)
            if self._paused():
                if not getattr(self, "_pause_logged", False):
                    logger.warning("worker_paused: MT5 terminals closed, idling")
                    self._pause_logged = True
                    self._close_slot_terminals()
                time.sleep(30.0)
                continue
            self._pause_logged = False
            try:
                self.refresh_registrations(skip_idle=True)
            except Exception:
                logger.exception("slot_refresh_cycle_failed")
            # Before new logins start: then the last round says which are empty.
            self.prewarm_free_slots()
            self.start_logins()
            self.read_accounts()
            try:
                report = self.heartbeat_once()
            except Exception:
                logger.exception("heartbeat_cycle_failed")
                time.sleep(min(interval_seconds, 10.0))
                continue
            self.deliver_orders()
            ready_count = sum(1 for s in report["slots"] if s.get("ready"))
            running = sum(1 for s in report["slots"] if s.get("process_running"))
            railway_ok = sum(1 for s in report["slots"] if s.get("railway_ok"))
            logger.info(
                "local_supervisor_tick ready=%s running=%s railway_ok=%s terminals=%s",
                ready_count,
                running,
                railway_ok,
                len(report["resources"]["terminals"]),
            )
            self.wait_for_change(interval_seconds)

    @staticmethod
    def _execute_enabled() -> bool:
        """Robot order delivery on (default). QF_WORKER_EXECUTE=off stops it."""
        raw = (os.environ.get("QF_WORKER_EXECUTE") or "on").strip().lower()
        return raw not in {"0", "false", "no", "off"}

    @staticmethod
    def _paused() -> bool:
        """Kill switch: worker_state.txt = "paused" (or env) idles the worker.

        Delivered through self-update, so it can be flipped from the repo
        without touching the PC. The worker keeps checking for updates while
        paused, so setting the file to "running" resumes it.
        """
        if (os.environ.get("QF_WORKER_PAUSED") or "").strip().lower() in {
            "1",
            "true",
            "yes",
        }:
            return True
        root = Path(__file__).resolve().parents[2]
        state = root / "deploy" / "mt5_worker_agent" / "worker_state.txt"
        try:
            return state.read_text(encoding="utf-8").strip().lower() == "paused"
        except OSError:
            return False

    def _close_slot_terminals(self) -> None:
        from services.mt5_worker_agent.mt5_session import kill_slot_terminals

        for slot_id in list(self.states):
            try:
                kill_slot_terminals(Path(self.terminal_exe_for(slot_id)))
            except Exception:
                logger.exception("pause_close_terminal_failed slot=%s", slot_id)

    @staticmethod
    def _self_update_enabled() -> bool:
        return (os.environ.get("QF_WORKER_SELF_UPDATE") or "1").strip().lower() not in {
            "0",
            "false",
            "no",
        }

    @staticmethod
    def _apply_self_update() -> bool:
        from services.mt5_worker_agent.self_update import check_and_apply

        root = Path(__file__).resolve().parents[2]
        return check_and_apply(root)

    @staticmethod
    def _log_provision_outcome(outcome: dict[str, Any]) -> None:
        """Say why a slot is not ready (error codes only, never credentials)."""
        if not outcome.get("ok") and outcome.get("error"):
            logger.warning("slot_provision_blocked error=%s", outcome.get("error"))
            return
        for slot_id, res in dict(outcome.get("slots") or {}).items():
            if isinstance(res, dict) and not res.get("ok"):
                logger.warning(
                    "slot_provision_blocked slot=%s error=%s",
                    slot_id,
                    str(res.get("error") or "unknown")[:200],
                )

    def _reset_slot(self, slot_id: str, st: SlotRuntimeState) -> None:
        """Rebuild a slot whose terminal never answers the Python API.

        The old directory is renamed (kept for diagnosis, only one copy), and a
        clean portable copy is prepared. At most once per ``_RESET_COOLDOWN_SEC``.
        """
        import shutil
        import time as _time

        from services.mt5_worker_agent.mt5_session import kill_slot_terminals

        now = _time.time()
        if now - st.last_reset_at < _RESET_COOLDOWN_SEC:
            return
        st.last_reset_at = now
        st.init_failures = 0
        try:
            exe = Path(self.terminal_exe_for(slot_id))
            kill_slot_terminals(exe)
            root = exe.parent
            for old in root.parent.glob(f"{root.name}.bad_*"):
                shutil.rmtree(old, ignore_errors=True)
            root.rename(root.with_name(f"{root.name}.bad_{int(now)}"))
            prepare_portable_slot(slot_id)
            logger.warning("slot_reset slot=%s reason=repeated_ipc_failure", slot_id)
        except Exception:
            logger.exception("slot_reset_failed slot=%s", slot_id)

    def terminal_exe_for(self, slot_id: str) -> str:
        return str(slot_terminal_exe(slot_id))
