from __future__ import annotations

import pytest

from app.application.services import avatar_store as av


@pytest.fixture(autouse=True)
def _reset() -> None:
    av.reset_for_tests()


def test_save_load_remove() -> None:
    v = av.save("u1", b"RIFF0000WEBPdata", "image/webp")
    row = av.load("u1")
    assert (
        row is not None and row["content_type"] == "image/webp" and row["version"] == v
    )
    assert av.public_path("u1", v) == f"/api/v1/profile/avatar/u1?v={v}"
    av.remove("u1")
    assert av.load("u1") is None


def test_rejects_large() -> None:
    with pytest.raises(ValueError):
        av.save("u1", b"x" * (av.MAX_BYTES + 1), "image/jpeg")
