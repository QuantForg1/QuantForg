"""Regression tests for early authentication infrastructure bootstrap."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.presentation.dependencies.auth import _ensure_auth_infrastructure


@pytest.mark.unit
def test_auth_dependencies_lazily_connect_supabase_before_deferred_startup(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = SimpleNamespace(supabase_configured=True)
    database = object()
    container = SimpleNamespace(
        settings=settings,
        database=database,
        supabase=None,
        uow_factory=None,
    )
    supabase = SimpleNamespace(connect=Mock())
    identity_factory = object()
    supabase_client = Mock(return_value=supabase)
    build_factories = Mock(return_value={"uow_factory": identity_factory})

    monkeypatch.setattr(
        "app.infrastructure.supabase.client.SupabaseClient",
        supabase_client,
    )
    monkeypatch.setattr(
        "app.infrastructure.persistence.factory.build_persistence_factories",
        build_factories,
    )

    result = _ensure_auth_infrastructure(container)

    assert result is container
    assert container.supabase is supabase
    assert container.uow_factory is identity_factory
    supabase.connect.assert_called_once_with()
    build_factories.assert_called_once_with(
        settings,
        database,
        supabase=supabase,
    )


@pytest.mark.unit
def test_auth_dependencies_reuse_supabase_initialized_by_startup(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = SimpleNamespace(supabase_configured=True)
    supabase = SimpleNamespace(connect=Mock())
    identity_factory = object()
    container = SimpleNamespace(
        settings=settings,
        database=object(),
        supabase=supabase,
        uow_factory=identity_factory,
    )
    supabase_client = Mock()
    build_factories = Mock()

    monkeypatch.setattr(
        "app.infrastructure.supabase.client.SupabaseClient",
        supabase_client,
    )
    monkeypatch.setattr(
        "app.infrastructure.persistence.factory.build_persistence_factories",
        build_factories,
    )

    result = _ensure_auth_infrastructure(container)

    assert result is container
    assert container.supabase is supabase
    assert container.uow_factory is identity_factory
    supabase_client.assert_not_called()
    build_factories.assert_not_called()
