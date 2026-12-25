from datetime import UTC, datetime, timedelta

import pytest

from app.application.services import community_social as cs


@pytest.fixture(autouse=True)
def _reset():
    cs.reset_for_tests()
    yield
    cs.reset_for_tests()


NOW = datetime(2026, 12, 25, 12, tzinfo=UTC)


def _acc(source="ea", synced=NOW - timedelta(hours=1)):
    return {
        "id": "a1",
        "balance": 1020.0,
        "source": source,
        "last_sync_at": synced.isoformat(),
        "trade_mode": "demo",
    }


def test_snapshot_uses_percent_and_r_not_money():
    trade = {
        "symbol": "XAUUSD",
        "side": "buy",
        "open_price": 2400.0,
        "close_price": 2410.0,
        "sl": 2395.0,
        "net": 20.0,
    }
    snap = cs.snapshot(trade, _acc(), now=NOW)
    assert snap["result_pct"] == 2.0
    assert snap["r_multiple"] == 2.0
    assert snap["outcome"] == "win"
    assert snap["verified"] is True
    assert "net" not in snap and "profit" not in snap


def test_snapshot_not_verified_for_manual_or_stale_accounts():
    trade = {
        "side": "sell",
        "open_price": 2400.0,
        "close_price": 2405.0,
        "sl": 2410.0,
        "net": -5.0,
    }
    assert cs.snapshot(trade, _acc(source="manual"), now=NOW)["verified"] is False
    stale = _acc(synced=NOW - timedelta(days=3))
    snap = cs.snapshot(trade, stale, now=NOW)
    assert snap["verified"] is False
    assert snap["r_multiple"] == -0.5
    assert snap["outcome"] == "loss"


def test_follow_like_and_enrich():
    cs.follow("u1", "u2")
    cs.follow("u1", "u1")
    cs.like("p1", "u1")
    cs.like("p1", "u3")
    assert cs.following("u1") == ["u2"]
    assert cs.follower_counts(["u2"]) == {"u2": 1}
    feed = {"posts": [{"post_id": "p1", "author_id": "u2", "comments": []}]}
    out = cs.enrich_feed(feed, "u1")
    post = out["posts"][0]
    assert post["likes"] == {"count": 2, "mine": True}
    assert post["following_author"] is True
    assert out["following"] == ["u2"]
    cs.unlike("p1", "u1")
    cs.unfollow("u1", "u2")
    assert cs.likes_for(["p1"], "u1")["p1"] == {"count": 1, "mine": False}
    assert cs.following("u1") == []
