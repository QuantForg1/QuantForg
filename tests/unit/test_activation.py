from __future__ import annotations

from typing import Any

import pytest

from app.application.services import activation as act, lifecycle_email as le
from app.application.services.email.catalog import render_template

pytestmark = [pytest.mark.unit]


@pytest.fixture(autouse=True)
def _clean() -> Any:
    act.reset_for_tests()
    yield
    act.reset_for_tests()


def test_no_goal_has_no_steps() -> None:
    st = act.status("u1")
    assert st["goal"] is None
    assert st["steps"] == []
    assert st["complete"] is False
    assert {g["key"] for g in st["goals"]} == {"learn", "signals", "robot", "prop"}


def test_goal_builds_checklist_from_real_flags() -> None:
    act.set_goal("u1", "robot")
    act.set_flags_for_tests("u1", broker=True)
    st = act.status("u1")
    assert [s["key"] for s in st["steps"]] == ["broker", "trial", "lesson", "plan"]
    assert st["done"] == 1
    assert st["next"]["key"] == "trial"
    act.set_flags_for_tests("u1", trial=True, lesson=True, plan=True)
    assert act.status("u1")["complete"] is True


def test_unknown_goal_rejected() -> None:
    with pytest.raises(act.ActivationError):
        act.set_goal("u1", "get_rich")


def test_prop_tool_marks_step() -> None:
    act.set_goal("u2", "prop")
    act.mark_prop_tool("u2")
    st = act.status("u2")
    assert st["steps"][0] == {**st["steps"][0], "key": "prop_tool", "done": True}


def test_lifecycle_windows_are_bounded() -> None:
    assert le.stage_for(0.5) is None
    assert le.stage_for(1.2) == "lifecycle_day1"
    assert le.stage_for(4) == "lifecycle_day3"
    assert le.stage_for(6.5) is None
    assert le.stage_for(8) == "lifecycle_day7"
    assert le.stage_for(30) is None


def test_lifecycle_skips_completed_customers_after_day1() -> None:
    assert le.should_send("lifecycle_day1", {"complete": True})
    assert not le.should_send("lifecycle_day3", {"complete": True})
    assert le.should_send("lifecycle_day7", {"complete": False})


def test_lifecycle_templates_render_next_step() -> None:
    act.set_goal("u3", "learn")
    ctx = le.build_context("Amina", act.status("u3"), trial_on=False)
    for key in ("lifecycle_day1", "lifecycle_day3", "lifecycle_day7"):
        r = render_template(key, ctx)
        assert "Finish your first Academy lesson" in r.html
        assert "profit" not in r.subject.lower()
    day7 = render_template("lifecycle_day7", ctx)
    assert "3-day robot trial" not in day7.html


def test_funnel_without_db_is_empty_but_shaped() -> None:
    f = act.funnel(30)
    assert f["stages"][0]["key"] == "signups"
    assert all(s["count"] == 0 for s in f["stages"])


def test_trial_is_three_days() -> None:
    from datetime import UTC, datetime

    from app.application.services import demo_trial as dt

    dt.reset_for_tests()
    now = datetime(2027, 1, 4, 12, tzinfo=UTC)
    st = dt.start("trial-user-3d", now=now)
    assert dt.TRIAL_DAYS == 3
    assert st["days"] == 3
    assert st["days_left"] == 3
    assert st["hours_left"] == 72


def test_trial_email_stages() -> None:
    from datetime import UTC, datetime, timedelta

    start = datetime(2027, 1, 1, 12, tzinfo=UTC)
    end = start + timedelta(days=3)
    assert le.trial_stage(start, end, start + timedelta(hours=1)) is None
    assert (
        le.trial_stage(start, end, end - timedelta(hours=20)) == "account_trial_ending"
    )
    assert le.trial_stage(start, end, end + timedelta(hours=2)) == "account_trial_ended"
    assert le.trial_stage(start, end, end + timedelta(days=5)) is None


def test_trial_templates_render() -> None:
    for key in ("account_trial_started", "account_trial_ending", "account_trial_ended"):
        r = render_template(
            key, {"name": "Amina", "ends_text": "Monday 4 January, 12:00 UTC"}
        )
        assert "demo" in r.html.lower()
        assert "guarantee" not in r.subject.lower()


def test_trial_refused_after_network_limit() -> None:
    from app.application.services import demo_trial as dt

    dt.reset_for_tests()
    dt.start("net-a", ip="41.1.1.1")
    dt.start("net-b", ip="41.1.1.1")
    with pytest.raises(dt.TrialError):
        dt.start("net-c", ip="41.1.1.1")
    dt.start("net-d", ip="41.2.2.2")
    with pytest.raises(dt.TrialError):
        dt.start("net-a", ip="41.9.9.9")  # same customer, ever


def test_demo_account_carries_one_trial_only() -> None:
    from app.application.services import demo_trial as dt

    dt.reset_for_tests()
    assert dt.claim_account("u-1", "Exness-MT5Trial8", "123456")
    assert dt.claim_account("u-1", "exness-mt5trial8", "123456")
    assert not dt.claim_account("u-2", "Exness-MT5Trial8", "123456")
    assert not dt.claim_account("u-2", "", "123456")
    assert dt.ip_hash("1.2.3.4") != "1.2.3.4"


def test_funnel_names_the_first_open_step_and_the_biggest_drop() -> None:
    from app.application.services import activation as act

    assert act.stopped_at({"verified": False}) == "verified"
    assert act.stopped_at({"verified": True}) == "broker"
    assert act.stopped_at({"verified": True, "broker": True}) == "trial"
    assert act.stopped_at({"verified": True, "checkout": True}) == "paid"
    drop = act.biggest_drop({"signups": 44, "verified": 37, "broker": 0})
    assert drop is not None
    assert (drop["from"], drop["to"], drop["lost"]) == (
        "Confirmed email",
        "Connected MT5",
        37,
    )
    assert act.biggest_drop({}) is None


def test_the_welcome_card_is_due_once() -> None:
    from app.application.services import activation as act

    act.reset_for_tests()
    assert act.status("new")["welcome"] is True
    act.mark_welcomed("new")
    act.mark_welcomed("new")
    assert act.status("new")["welcome"] is False
    # Seeing the card is not the same as picking a goal.
    assert act.status("new")["goal"] is None
    assert act.set_goal("new", "learn")["welcome"] is False
    assert act.status("other")["welcome"] is True
