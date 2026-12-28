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
    assert "30-day robot trial" not in day7.html


def test_funnel_without_db_is_empty_but_shaped() -> None:
    f = act.funnel(30)
    assert f["stages"][0]["key"] == "signups"
    assert all(s["count"] == 0 for s in f["stages"])
