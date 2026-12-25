from __future__ import annotations

import hashlib
import hmac
import json
import time
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any
from urllib.parse import urlencode
from uuid import uuid4

import pytest

from app.application.services import (
    affiliates as af,
    competitions as cp,
    demo_trial as dt,
    prop_companion as pc,
    qf_connect as qc,
    telegram_webapp as tw,
)
from app.application.services.entitlements import check_trading_entitlement

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def _reset(monkeypatch: pytest.MonkeyPatch) -> None:
    for mod in (qc, pc, dt, cp, af):
        mod.reset_for_tests()
    monkeypatch.setattr(pc, "_deliver", lambda *_a: None)
    monkeypatch.setenv("QF_DEMO_TRIAL", "on")
    monkeypatch.setenv("QF_COMPETITIONS", "on")
    monkeypatch.setattr(dt, "enabled", lambda: True)
    monkeypatch.setattr(cp, "enabled", lambda: True)


# ------------------------------------------------------------- demo trial


def _fetch_unlicensed(_sql: str, *_a: Any) -> list[dict[str, Any]]:
    return [
        {
            "role": "trader",
            "licensed": False,
            "trial": False,
            "user_status": "active",
            "trading_removed": False,
        }
    ]


def test_demo_trial_once_and_only_for_demo() -> None:
    uid = uuid4()
    assert dt.status(str(uid))["state"] == "available"
    st = dt.start(str(uid))
    assert st["state"] == "active" and st["days_left"] == 30
    with pytest.raises(dt.TrialError):
        dt.start(str(uid))
    # Trial allows the robot only where MT5 verified a demo account.
    assert check_trading_entitlement(
        user_id=uid, fetch=_fetch_unlicensed, environment="demo"
    ).allowed
    assert check_trading_entitlement(
        user_id=uid, fetch=_fetch_unlicensed, environment="contest"
    ).allowed
    assert not check_trading_entitlement(
        user_id=uid, fetch=_fetch_unlicensed, environment="live"
    ).allowed
    assert not check_trading_entitlement(user_id=uid, fetch=_fetch_unlicensed).allowed
    # Expired trial no longer counts.
    assert (
        dt.status(str(uid), now=datetime.now(UTC) + timedelta(days=31))["state"]
        == "ended"
    )


def test_demo_trial_switch_off(monkeypatch: pytest.MonkeyPatch) -> None:
    uid = uuid4()
    dt.start(str(uid))
    monkeypatch.setattr(dt, "enabled", lambda: False)
    assert not check_trading_entitlement(
        user_id=uid, fetch=_fetch_unlicensed, environment="demo"
    ).allowed
    with pytest.raises(dt.TrialError):
        dt.start(str(uuid4()))


# ----------------------------------------------------------- competitions


def _linked(
    user: str, mode: str = "demo", equity: float = 10000.0, now: datetime = NOW
) -> tuple[str, str]:
    created = qc.create_account(user, f"{user} demo")
    key = created["key"]
    qc.sync(
        key,
        {
            "account": {
                "balance": equity,
                "equity": equity,
                "trade_mode": mode,
                "profit": 0,
            }
        },
        now=now,
    )
    # make it "online" relative to the test clock
    qc._ACCOUNTS[created["account"]["id"]]["last_sync_at"] = now
    return created["account"]["id"], key


def _trade(i: int, net: float, when: datetime) -> dict[str, Any]:
    return {
        "ticket": str(i),
        "symbol": "XAUUSD",
        "side": "buy",
        "volume": 0.1,
        "open_time": (when - timedelta(minutes=30)).isoformat(),
        "open_price": 4000,
        "close_time": when.isoformat(),
        "close_price": 4001,
        "commission": 0,
        "swap": 0,
        "profit": net,
    }


def test_competition_join_rules_and_ranking() -> None:
    a1, _k1 = _linked("u1")
    a2, k2 = _linked("u2")
    live, _ = _linked("u3", mode="real")
    with pytest.raises(cp.CompetitionError):
        cp.join("u3", live, "Live guy", now=NOW)
    with pytest.raises(cp.CompetitionError):
        cp.join("u1", a1, "x", now=NOW)
    cp.join("u1", a1, "GoldHunter", now=NOW)
    with pytest.raises(cp.CompetitionError):
        cp.join("u1", a1, "Again", now=NOW)
    with pytest.raises(cp.CompetitionError):
        cp.join("u2", a2, "goldhunter", now=NOW)  # name taken
    cp.join("u2", a2, "Steady", now=NOW)
    # Late entries are refused in the last week.
    a4, _ = _linked("u4", now=datetime(2026, 12, 26, tzinfo=UTC))
    with pytest.raises(cp.CompetitionError):
        cp.join("u4", a4, "Latecomer", now=datetime(2026, 12, 26, tzinfo=UTC))

    t = NOW + timedelta(hours=2)
    qc.upsert_trades(
        "u1", a1, [_trade(i, 100, t + timedelta(minutes=i)) for i in range(6)]
    )  # +600 = +6%
    qc.upsert_trades(
        "u2", a2, [_trade(i, 50, t + timedelta(minutes=i)) for i in range(5)]
    )  # +250 = +2.5%
    # A big deposit on u2's demo account does not change the score.
    qc.sync(
        k2,
        {
            "account": {
                "balance": 60250,
                "equity": 60250,
                "trade_mode": "demo",
                "profit": 0,
            }
        },
        now=t + timedelta(hours=1),
    )
    board = cp.leaderboard("2026-12", now=t + timedelta(hours=2))
    assert board["live"] is True and board["entries"] == 2
    assert [(r["rank"], r["display_name"], r["return_pct"]) for r in board["rows"]] == [
        (1, "GoldHunter", 6.0),
        (2, "Steady", 2.5),
    ]
    assert "user_id" not in board["rows"][0]


def test_competition_drawdown_disqualifies_and_needs_trades() -> None:
    a1, _ = _linked("u1")
    cp.join("u1", a1, "Gambler", now=NOW)
    t = NOW + timedelta(hours=1)
    qc.upsert_trades(
        "u1", a1, [_trade(1, 1000, t), _trade(2, -4000, t + timedelta(minutes=1))]
    )
    row = cp.leaderboard("2026-12", now=t + timedelta(hours=1))["rows"][0]
    assert row["status"] == "disqualified_drawdown" and row["rank"] is None
    a2, _ = _linked("u2")
    cp.join("u2", a2, "Patient", now=NOW)
    rows = {
        r["display_name"]: r
        for r in cp.leaderboard("2026-12", now=t + timedelta(hours=1))["rows"]
    }
    assert rows["Patient"]["status"] == "needs_trades"


def test_competition_finalizes_after_month_end() -> None:
    a1, _ = _linked("u1")
    cp.join("u1", a1, "Winner", now=NOW)
    qc.upsert_trades(
        "u1",
        a1,
        [_trade(i, 100, NOW + timedelta(hours=1, minutes=i)) for i in range(5)],
    )
    after = datetime(2027, 1, 2, tzinfo=UTC)
    board = cp.leaderboard("2026-12", now=after)
    assert board["live"] is False and board["rows"][0]["rank"] == 1
    # Later trades do not change a frozen month.
    qc.upsert_trades(
        "u1", a1, [_trade(99, -5000, datetime(2026, 12, 31, 23, 0, tzinfo=UTC))]
    )
    assert cp.leaderboard("2026-12", now=after)["rows"][0]["return_pct"] == 5.0


# ------------------------------------------------------------- affiliates


def test_affiliate_destination_validation_and_balances() -> None:
    with pytest.raises(af.AffiliateError):
        af.join("a1", "usdt_trc20", "not-an-address")
    with pytest.raises(af.AffiliateError):
        af.join("a1", "bank", "x")
    d = af.join("a1", "usdt_trc20", "T" + "A" * 33)
    assert d["joined"] and d["balances"]["available"] == 0
    assert af.commission_for(Decimal("99"), Decimal("20")) == Decimal("19.80")
    now = datetime.now(UTC)
    for i, (amt, age) in enumerate(
        [(Decimal("199"), 20), (Decimal("99"), 3), (Decimal("399"), 30)]
    ):
        af._MEM["commissions"][str(i)] = {
            "id": str(i),
            "affiliate_user_id": "a1",
            "commission_usd": af.commission_for(amt, Decimal("20")),
            "amount_usd": amt,
            "rate_pct": Decimal("20"),
            "status": "earned",
            "available_at": now - timedelta(days=age - af.HOLD_DAYS),
            "created_at": now - timedelta(days=age),
        }
    b = af.balances("a1")
    assert b["available"] == Decimal("39.80") + Decimal("79.80") and b[
        "pending"
    ] == Decimal("19.80")
    d = af.request_payout("a1")
    assert d["balances"]["available"] == 0 and d["balances"]["requested"] == 119.6
    with pytest.raises(af.AffiliateError):
        af.request_payout("a1")
    pid = d["payouts"][0]["id"]
    af.admin_set_payout(pid, "paid", "tx 0xabc")
    with pytest.raises(af.AffiliateError):
        af.admin_set_payout(pid, "paid")
    b2 = af.balances("a1")
    assert b2["paid"] == Decimal("119.60") and b2["available"] == 0


def test_affiliate_minimum_payout() -> None:
    af.join("a2", "payoneer", "me@example.com")
    with pytest.raises(af.AffiliateError):
        af.request_payout("a2")


class _Result:
    def __init__(self, row: dict[str, Any] | None = None, rowcount: int = 1) -> None:
        self._row = row
        self.rowcount = rowcount

    def mappings(self) -> _Result:
        return self

    def first(self) -> dict[str, Any] | None:
        return self._row


class _Nested:
    async def __aenter__(self) -> None:
        return None

    async def __aexit__(self, *_a: Any) -> bool:
        return False


class FakeSession:
    def __init__(self, referrer: str | None) -> None:
        self.referrer = referrer
        self.inserts: list[dict[str, Any]] = []

    def begin_nested(self) -> _Nested:
        return _Nested()

    async def execute(self, stmt: Any, params: dict[str, Any]) -> _Result:
        sql = str(stmt)
        if sql.startswith("SELECT"):
            return _Result(
                {"referrer_user_id": self.referrer} if self.referrer else None
            )
        if any(i["order_id"] == params["order_id"] for i in self.inserts):
            return _Result(rowcount=0)
        self.inserts.append(params)
        return _Result()


@pytest.mark.asyncio
async def test_affiliate_commission_hook(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(af, "rate_pct", lambda: Decimal("20"))
    s = FakeSession("aff-1")
    now = datetime.now(UTC)
    assert (
        await af.record_affiliate_commission(
            s, user_id="cust", order_id="o1", amount_usd="99.00", now=now
        )
        == "recorded"
    )
    assert s.inserts[0]["commission"] == Decimal("19.80") and s.inserts[0][
        "avail"
    ] == now + timedelta(days=14)
    assert (
        await af.record_affiliate_commission(
            s, user_id="cust", order_id="o1", amount_usd="99.00", now=now
        )
        == "already_recorded"
    )
    assert (
        await af.record_affiliate_commission(
            FakeSession(None), user_id="c", order_id="o2", amount_usd="99", now=now
        )
        == "no_affiliate"
    )
    assert (
        await af.record_affiliate_commission(
            FakeSession("same"), user_id="same", order_id="o3", amount_usd="99", now=now
        )
        == "self_referral"
    )
    monkeypatch.setattr(af, "rate_pct", lambda: Decimal("0"))
    assert (
        await af.record_affiliate_commission(
            s, user_id="cust", order_id="o4", amount_usd="99", now=now
        )
        == "off"
    )


# ------------------------------------------------------ telegram mini app


def _init_data(token: str, user: dict[str, Any], auth_date: int) -> str:
    fields = {
        "auth_date": str(auth_date),
        "query_id": "AAH",
        "user": json.dumps(user, separators=(",", ":")),
    }
    check = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    fields["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(fields)


def test_miniapp_init_data_and_session() -> None:
    token = "123456:TEST-token"
    now = time.time()
    data = _init_data(token, {"id": 777, "first_name": "Aline"}, int(now) - 60)
    assert tw.verify_init_data(data, token, now=now)["id"] == 777
    with pytest.raises(tw.WebAppAuthError):
        tw.verify_init_data(data, "999:other", now=now)
    with pytest.raises(tw.WebAppAuthError):
        tw.verify_init_data(data.replace("Aline", "Eve"), token, now=now)
    old = _init_data(token, {"id": 777}, int(now) - 2 * 86400)
    with pytest.raises(tw.WebAppAuthError):
        tw.verify_init_data(old, token, now=now)
    sess = tw.sign_session("user-1", 777, token, now=now)
    assert tw.verify_session(sess, token, now=now) == "user-1"
    with pytest.raises(tw.WebAppAuthError):
        tw.verify_session(sess.replace("user-1", "user-2"), token, now=now)
    with pytest.raises(tw.WebAppAuthError):
        tw.verify_session(sess, token, now=now + tw.SESSION_TTL_S + 1)


def test_miniapp_summary_parts() -> None:
    a1, _k1 = _linked("u1")
    qc.upsert_trades("u1", a1, [_trade(1, 120, datetime.now(UTC) - timedelta(days=1))])
    out = tw.summary("u1")
    assert (
        out["journal"]["trades_30d"] == 1
        and out["journal"]["accounts"][0]["trade_mode"] == "demo"
    )
    assert out["trial"]["state"] == "available"
    assert out["prop"] == []


def test_menu_button_posts_web_app(monkeypatch: pytest.MonkeyPatch) -> None:
    sent: dict[str, Any] = {}

    class R:
        status_code = 200

        def json(self) -> dict[str, Any]:
            return {"ok": True}

    def post(url: str, json: dict[str, Any]) -> R:
        sent.update(url=url, body=json)
        return R()

    monkeypatch.setattr(tw, "bot_token", lambda: "1:abc")
    assert tw.set_menu_button(post=post) is True
    assert sent["url"].endswith("/setChatMenuButton")
    assert (
        sent["body"]["menu_button"]["web_app"]["url"] == "https://www.quantforg.com/tg"
    )


def test_educator_tier_rate() -> None:
    af.join("edu", "payoneer", "edu@example.com")
    assert af.dashboard("edu")["tier"] == "affiliate"
    af.admin_set_account("edu", tier="educator", custom_rate_pct=35)
    d = af.dashboard("edu")
    assert d["tier"] == "educator" and d["rate_pct"] == 35.0
    with pytest.raises(af.AffiliateError):
        af.admin_set_account("edu", tier="vip", custom_rate_pct=None)
    with pytest.raises(af.AffiliateError):
        af.admin_set_account("nobody", tier="educator", custom_rate_pct=10)


@pytest.mark.asyncio
async def test_custom_rate_used_in_commission(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(af, "rate_pct", lambda: Decimal("20"))

    class S(FakeSession):
        async def execute(self, stmt: Any, params: dict[str, Any]) -> _Result:
            if str(stmt).startswith("SELECT"):
                return _Result(
                    {"referrer_user_id": "edu", "custom_rate_pct": Decimal("35")}
                )
            return await super().execute(stmt, params)

    s = S("edu")
    now = datetime.now(UTC)
    assert (
        await af.record_affiliate_commission(
            s, user_id="c", order_id="o9", amount_usd="100", now=now
        )
        == "recorded"
    )
    assert s.inserts[0]["commission"] == Decimal("35.00")
