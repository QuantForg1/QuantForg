"""An account is filed under the broker that owns its MT5 server."""

from __future__ import annotations

from typing import Any
from uuid import UUID, uuid4

import pytest

from app.application.services.broker_secret_store import BrokerSecretStore
from app.infrastructure.persistence.memory_broker import MemoryBrokerUnitOfWorkFactory

SECRET = "unit-test-encryption-key-32chars!"
XM = "XMGlobal-MT5 2"


async def _save(store: BrokerSecretStore, user: UUID, **kw: Any) -> None:
    args: dict[str, Any] = {
        "user_id": user,
        "login": 169000001,
        "server": XM,
        "environment": "demo",
    }
    assert await store.save_selection(**{**args, **kw})


@pytest.mark.asyncio
async def test_unnamed_broker_is_read_from_the_server() -> None:
    store = BrokerSecretStore(MemoryBrokerUnitOfWorkFactory(), secret_key=SECRET)
    user = uuid4()
    await _save(store, user)
    view = await store.public_selection(user_id=user)
    assert view is not None
    assert view["broker"] == "xm"


@pytest.mark.asyncio
async def test_weltrade_and_unknown_servers_stay_as_given() -> None:
    store = BrokerSecretStore(MemoryBrokerUnitOfWorkFactory(), secret_key=SECRET)
    for server in ("Weltrade-Real", "SomeNewBroker-Live"):
        user = uuid4()
        await _save(store, user, server=server)
        view = await store.public_selection(user_id=user)
        assert view is not None
        assert view["broker"] == "weltrade"


@pytest.mark.asyncio
async def test_password_loads_for_any_broker() -> None:
    store = BrokerSecretStore(MemoryBrokerUnitOfWorkFactory(), secret_key=SECRET)
    user = uuid4()
    await _save(store, user, password="Pw-1-example")
    loaded = await store.load_password(user_id=user)
    assert loaded == (169000001, XM, "demo", "Pw-1-example")


@pytest.mark.asyncio
async def test_misfiled_account_moves_in_place_and_keeps_its_password() -> None:
    factory = MemoryBrokerUnitOfWorkFactory()
    store = BrokerSecretStore(factory, secret_key=SECRET)
    user = uuid4()
    await _save(store, user, password="Pw-1-example")
    async with factory() as uow:
        wrong = await store._ensure_broker(uow)  # Weltrade
        account = (await uow.accounts.list_for_user(user))[0]
        before = account.id
        account.broker_id = wrong.id
        await uow.accounts.update(account)
        await uow.commit()

    await _save(store, user)  # reconnect without typing the password again

    async with factory() as uow:
        rows = await uow.accounts.list_for_user(user)
        assert [r.id for r in rows] == [before]
        broker = await uow.brokers.get_by_id(rows[0].broker_id)
        assert broker is not None
        assert str(broker.slug) == "xm"
    loaded = await store.load_password(user_id=user)
    assert loaded is not None
    assert loaded[3] == "Pw-1-example"


@pytest.mark.asyncio
async def test_customer_worker_account_never_loads_for_the_platform_terminal() -> None:
    store = BrokerSecretStore(MemoryBrokerUnitOfWorkFactory(), secret_key=SECRET)
    for server in (XM, "Weltrade-Real"):
        user = uuid4()
        await _save(
            store,
            user,
            server=server,
            password="Pw-1-example",
            pending_terminal=True,
        )
        assert await store.load_password(user_id=user) is None
