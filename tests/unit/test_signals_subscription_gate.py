"""Signals are free for signed-in users; an admin can still remove access."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.presentation.routers import symbol_signals


def _user(role: str) -> SimpleNamespace:
    return SimpleNamespace(id=uuid4(), role=role)


def _run(user):
    return asyncio.run(symbol_signals.require_signals_subscription(user))


@pytest.mark.parametrize("role", ["owner", "admin"])
def test_operators_always_allowed(role, monkeypatch):
    user = _user(role)
    assert _run(user) is user


def test_unpaid_customer_allowed(monkeypatch):
    from app.application.services import admin_management

    monkeypatch.setattr(admin_management, "feature_allowed", lambda *_a, **_k: True)
    user = _user("trader")
    assert _run(user) is user


def test_removed_access_gets_403(monkeypatch):
    from app.application.services import admin_management

    monkeypatch.setattr(admin_management, "feature_allowed", lambda *_a, **_k: False)
    with pytest.raises(HTTPException) as exc:
        _run(_user("trader"))
    assert exc.value.status_code == 403


def test_signal_read_routes_are_gated():
    gated = {
        "/signals",
        "/signals/{symbol}",
        "/signals/intelligence/overview",
        "/signals/intelligence/history",
        "/signals/intelligence/outcomes",
        "/signals/intelligence/probability",
        "/signals/intelligence/heatmap",
        "/signals/intelligence/analytics",
        "/signals/intelligence/chart-markers/{symbol}",
    }
    seen = set()
    for route in symbol_signals.router.routes:
        if getattr(route, "path", None) in gated and "GET" in route.methods:
            calls = {d.call for d in route.dependant.dependencies}
            assert symbol_signals.require_signals_subscription in calls, route.path
            seen.add(route.path)
    assert seen == gated
