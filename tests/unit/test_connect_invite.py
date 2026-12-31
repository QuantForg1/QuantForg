"""The invite goes out only to the people the owner saw, once each."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from app.application.services import connect_invite as ci

PEOPLE = [
    {"id": "1", "email": "a@example.com", "name": "Amina K", "recent": False},
    {"id": "2", "email": "b@example.com", "name": "", "recent": True},
    {"id": "3", "email": "c@example.com", "name": "Eric", "recent": False},
]


@pytest.mark.asyncio
async def test_recently_emailed_people_wait() -> None:
    with patch.object(ci, "_audience", return_value=PEOPLE):
        out = await ci.preview()
    assert (out["ready"], out["waiting"]) == (2, 1)


@pytest.mark.asyncio
async def test_nothing_is_sent_when_the_list_grew() -> None:
    send = AsyncMock()
    with (
        patch.object(ci, "_audience", return_value=PEOPLE),
        patch("app.application.services.email.sender.send", send),
    ):
        out = await ci.send_now(expected=1)
    assert out["changed"] is True
    send.assert_not_awaited()


@pytest.mark.asyncio
async def test_each_person_has_a_once_only_key() -> None:
    send = AsyncMock(return_value=SimpleNamespace(status="sent"))
    with (
        patch.object(ci, "_audience", return_value=PEOPLE),
        patch.object(ci, "PAUSE_SECONDS", 0),
        patch("app.application.services.email.sender.send", send),
    ):
        out = await ci.send_now(expected=2)
        assert out["queued"] == 2
        for task in list(ci._TASKS):
            await task
    keys = [c.kwargs["idempotency_key"] for c in send.await_args_list]
    assert keys == ["connect_invite:1", "connect_invite:3"]
    assert send.await_args_list[0].args[2] == {"name": "Amina"}
