"""A restarted agent logs in again: every waiting state must reach READY."""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.domain.multi_account.worker_lifecycle import WorkerLifecycleState as S
from app.domain.multi_account.worker_runtime import WorkerRuntime
from app.domain.multi_account.worker_supervisor import WorkerSupervisor

pytestmark = [pytest.mark.unit]


def _verify(state: S, *, trade_allowed: bool = True) -> WorkerRuntime:
    worker = replace(
        WorkerRuntime.create(
            user_id=uuid4(), broker_account_id=uuid4(), host_id=uuid4(), worker_code="w"
        ),
        lifecycle=state,
    )
    store = SimpleNamespace(require_owner=lambda **_k: worker, save=lambda w: w)
    return WorkerSupervisor(store).advance_start_auth_verify(  # type: ignore[arg-type]
        worker_id=worker.worker_id,
        user_id=worker.user_id,
        login="7",
        server="Demo-Srv",
        trade_allowed=trade_allowed,
        runtime_session_id="s",
    )


@pytest.mark.parametrize(
    "state",
    [
        S.PENDING,
        S.PROVISIONING,
        S.STARTING,
        S.AUTHENTICATING,
        S.VERIFYING,
        S.READY,
        S.DISCONNECTED,
        S.RECONNECTING,
        S.ERROR,
    ],
)
def test_a_verified_login_makes_the_slot_ready(state: S) -> None:
    done = _verify(state)
    assert done.lifecycle is S.READY and done.account_login_verified == "7"


def test_no_trade_permission_is_never_ready() -> None:
    assert _verify(S.READY, trade_allowed=False).lifecycle is S.ERROR


@pytest.mark.parametrize("state", [S.REVOKED, S.STOPPED, S.STOPPING])
def test_a_closed_slot_stays_closed(state: S) -> None:
    with pytest.raises(Exception, match="Illegal worker lifecycle"):
        _verify(state)
