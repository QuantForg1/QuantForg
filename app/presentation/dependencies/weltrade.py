"""Weltrade integration dependencies."""

from __future__ import annotations

import contextlib
from typing import Annotated

from fastapi import Depends

from app.application.services.weltrade_integration import WeltradeIntegrationService
from app.infrastructure.brokers.mt5.adapter import MT5Adapter
from core.di.container import get_container


def get_weltrade_service() -> WeltradeIntegrationService:
    """Resolve Weltrade orchestration from the process DI container.

    Matches Gateway Manager / MT5 deps — never ``request.app.state.container``.
    """
    container = get_container()
    existing = getattr(container, "weltrade_integration", None)
    if existing is not None:
        # Keep UoW wired even if a prior instance was created without it.
        if getattr(existing, "uow_factory", None) is None:
            existing.uow_factory = getattr(container, "mt5_uow_factory", None)
        if getattr(existing, "broker_uow_factory", None) is None:
            existing.broker_uow_factory = getattr(container, "broker_uow_factory", None)
        return existing  # type: ignore[no-any-return]

    adapter = getattr(container, "mt5_adapter", None)
    if not isinstance(adapter, MT5Adapter):
        from app.presentation.dependencies.mt5 import ServiceStartingError

        raise ServiceStartingError(
            "MT5 adapter is not available for Weltrade integration"
        )

    svc = WeltradeIntegrationService(
        adapter=adapter,
        uow_factory=getattr(container, "mt5_uow_factory", None),
        broker_uow_factory=getattr(container, "broker_uow_factory", None),
    )
    with contextlib.suppress(Exception):
        container.weltrade_integration = svc
    return svc


WeltradeSvc = Annotated[WeltradeIntegrationService, Depends(get_weltrade_service)]
