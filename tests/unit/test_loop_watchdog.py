from __future__ import annotations

import asyncio
import time
from typing import Any

from app.infrastructure.observability import loop_watchdog as wd


def _block_loop(seconds: float) -> None:
    time.sleep(seconds)  # deliberately block the calling (loop) thread


def test_watchdog_reports_a_blocked_loop(monkeypatch: Any) -> None:
    seen: list[dict[str, Any]] = []
    monkeypatch.setattr(wd, "_started", False)
    monkeypatch.setattr(
        wd.logger, "warning", lambda event, **kw: seen.append({"event": event, **kw})
    )

    async def scenario() -> None:
        wd.start_loop_watchdog(asyncio.get_running_loop(), threshold_s=1.0)
        await asyncio.sleep(0.1)
        _block_loop(2.6)
        await asyncio.sleep(0.1)

    asyncio.run(scenario())
    assert seen and seen[0]["event"] == "event_loop_blocked"
    assert "test_loop_watchdog" in seen[0]["blocked_at"]
    assert isinstance(seen[0]["blocked_at"], str)


def test_service_starting_maps_to_503():
    from fastapi import Depends, FastAPI
    from fastapi.testclient import TestClient

    from app.presentation.dependencies.mt5 import ServiceStartingError
    from app.presentation.middleware.error_handler import register_exception_handlers

    def dep() -> None:
        raise ServiceStartingError("MT5 adapter is not available")

    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/x")
    def x(_: None = Depends(dep)) -> dict[str, str]:
        return {}

    res = TestClient(app).get("/x")
    assert res.status_code == 503
    assert res.headers["Retry-After"] == "5"
    assert "starting" in res.text
