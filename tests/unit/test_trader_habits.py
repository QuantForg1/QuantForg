from __future__ import annotations

import asyncio
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest

from app.application.services import (
    qf_connect as qc,
    telegram_coach as tc,
    trader_habits as th,
    trader_reports as tr,
)

PLAN = dict(th.DEFAULT_PLAN)


def t(
    open_at: datetime, minutes: int, net: float, sl: float | None = 3990.0, i: int = 0
) -> dict[str, Any]:
    return {
        "ticket": str(i),
        "symbol": "XAUUSD",
        "side": "buy",
        "volume": 0.1,
        "open_time": open_at.isoformat(),
        "close_time": (open_at + timedelta(minutes=minutes)).isoformat(),
        "net": net,
        "profit": net,
        "commission": 0,
        "swap": 0,
        "sl": sl,
        "open_price": 4000,
        "close_price": 4001,
    }


@pytest.fixture(autouse=True)
def _reset(monkeypatch: pytest.MonkeyPatch) -> None:
    qc.reset_for_tests()
    th.reset_for_tests()
    tr.reset_for_tests()


def test_clean_day_scores_100() -> None:
    d = datetime(2026, 12, 21, 8, tzinfo=UTC)
    s = th.score_day(
        d.date(), [t(d, 30, 20), t(d + timedelta(hours=2), 30, -8)], PLAN, 1000
    )
    assert s.score == 100 and s.broken == []


def test_rules_and_penalties() -> None:
    d = datetime(2026, 12, 21, 8, tzinfo=UTC)
    trades = [
        t(d, 10, -20, i=1),  # risk: 1% of 1000 * 1.25 = 12.5
        t(
            d + timedelta(minutes=15), 10, -15, i=2
        ),  # opened 5 min after a loss -> revenge
        t(d + timedelta(hours=3), 10, 5, sl=0, i=3),  # no stop loss
        t(d + timedelta(hours=4), 10, 5, i=4),  # 4th trade -> too many
    ]
    s = th.score_day(d.date(), trades, PLAN, 1000)
    assert set(s.broken) == {"risk", "revenge", "no_sl", "too_many"}
    assert s.score == 100 - 25 - 15 - 20 - 20
    big = th.score_day(d.date(), [t(d, 10, -40)], PLAN, 1000)  # 4% day loss > 3% stop
    assert "daily_stop" in big.broken


def test_profit_does_not_buy_score() -> None:
    d = datetime(2026, 12, 21, 8, tzinfo=UTC)
    s = th.score_day(
        d.date(), [t(d + timedelta(hours=i), 10, 50, i=i) for i in range(5)], PLAN, 1000
    )
    assert "too_many" in s.broken and s.score == 80


def test_streaks_skip_non_trading_days_and_badges() -> None:
    days = [
        th.DayScore(date(2026, 12, d), 1, 1, 1, sc, [])
        for d, sc in [(1, 100), (2, 90), (4, 85), (5, 60), (8, 100), (9, 100), (10, 95)]
    ]
    assert th.streaks(days) == (3, 3)
    badges = th.earned_badges(plan_saved=True, linked=True, days=days, total_trades=60)
    assert {
        "plan_set",
        "linked",
        "first_clean",
        "streak_3",
        "trades_50",
        "week_90",
    } <= set(badges)
    assert "streak_7" not in badges


def test_plan_validation_and_overview() -> None:
    with pytest.raises(th.PlanError):
        th.save_plan("u1", {"max_risk_pct": 50})
    th.save_plan("u1", {"max_risk_pct": 0.5, "max_trades_per_day": 2})
    created = qc.create_account("u1", "demo")
    qc.sync(
        created["key"],
        {"account": {"balance": 1000, "equity": 1000, "trade_mode": "demo"}},
    )
    # Midday UTC so "one hour ago" stays on the same local day in any default zone.
    now = datetime.now(UTC).replace(hour=10, minute=0, second=0, microsecond=0)
    qc.upsert_trades(
        "u1", created["account"]["id"], [t(now - timedelta(hours=1), 20, 10, i=1)]
    )
    o = th.overview("u1", now=now)
    assert o["plan_saved"] and o["plan"]["max_trades_per_day"] == 2 and o["linked"]
    assert o["today"]["score"] == 100 and o["streak"] == 1
    assert next(b for b in o["badges"] if b["id"] == "plan_set")["earned"]


class FakeAI:
    model = "fake"

    def __init__(self) -> None:
        self.calls = 0

    async def create_response(self, **kw: Any) -> dict[str, Any]:
        self.calls += 1
        assert "Kinyarwanda" in kw["instructions"]
        return {"output_text": "Wakoze neza.\nIkosa: ...\nEjo: ..."}


def test_reports_once_per_period_and_prefs(monkeypatch: pytest.MonkeyPatch) -> None:
    sent: list[str] = []
    monkeypatch.setattr(tr, "deliver", lambda _uid, r: sent.append(r["kind"]))
    monkeypatch.setattr(
        "app.infrastructure.ai.openai_responses.extract_output_text",
        lambda p: p["output_text"],
    )
    created = qc.create_account("u1", "demo")
    qc.sync(
        created["key"],
        {
            "account": {
                "balance": 1000,
                "equity": 1000,
                "trade_mode": "demo",
                "currency": "USD",
            }
        },
    )
    now = datetime(2026, 12, 20, 19, 30, tzinfo=UTC)  # Sunday 21:30 in Kigali
    qc.upsert_trades(
        "u1",
        created["account"]["id"],
        [
            t(now - timedelta(hours=3), 20, 12, i=1),
            t(now - timedelta(hours=2), 20, -5, i=2),
        ],
    )
    with pytest.raises(ValueError):
        tr.save_prefs("u1", {"language": "xx"})
    tr.save_prefs("u1", {"language": "rw"})
    ai = FakeAI()
    r = asyncio.run(tr.generate("u1", "daily", now=now, client=ai))
    assert (
        r is not None
        and r["stats"]["trades"] == 2
        and r["stats"]["net"] == 7
        and r["coach"].startswith("Wakoze")
    )
    assert "Discipline score: 100/100" in tr.facts_text(r)
    assert (
        asyncio.run(tr.generate("u1", "daily", now=now, client=ai)) is None
    )  # already sent
    assert ai.calls == 1 and sent == ["daily"]
    assert len(tr.list_reports("u1")) == 1


def test_due_kinds() -> None:
    p = dict(tr.DEFAULT_PREFS)
    sunday_21 = datetime(2026, 12, 20, 21, 5)
    assert tr.due_kinds(p, sunday_21) == ["daily", "weekly"]
    assert tr.due_kinds(p, sunday_21.replace(hour=20)) == []
    assert tr.due_kinds(dict(p, daily=False), sunday_21 - timedelta(days=1)) == []


def test_telegram_coach_routing(monkeypatch: pytest.MonkeyPatch) -> None:
    out: list[tuple[int, str]] = []
    spawned: list[str] = []
    monkeypatch.setattr(tc, "_send", lambda cid, txt: out.append((cid, txt)))
    monkeypatch.setattr(
        tc, "_spawn", lambda coro: (spawned.append(coro.__name__), coro.close())
    )
    monkeypatch.setattr(
        "app.application.services.telegram_webapp.linked_user",
        lambda cid: "u1" if cid == 5 else None,
    )
    group = {"chat": {"id": -100, "type": "supergroup"}, "text": "hi"}
    assert tc.handle_private_message(group) is False
    assert tc.handle_private_message(
        {"chat": {"id": 9, "type": "private"}, "text": "hello"}
    )
    assert out[-1] == (9, tc.NOT_LINKED)
    tc.handle_private_message({"chat": {"id": 5, "type": "private"}, "text": "/help"})
    assert out[-1][1] == tc.HELP
    tc.handle_private_message(
        {"chat": {"id": 5, "type": "private"}, "text": "Zahabu irajya he uyu munsi?"}
    )
    tc.handle_private_message(
        {"chat": {"id": 5, "type": "private"}, "voice": {"file_id": "x", "duration": 5}}
    )
    tc.handle_private_message({"chat": {"id": 5, "type": "private"}, "text": "/score"})
    tc.handle_private_message({"chat": {"id": 5, "type": "private"}, "text": "/week"})
    assert spawned == ["_answer", "_answer", "_score", "_report"]
