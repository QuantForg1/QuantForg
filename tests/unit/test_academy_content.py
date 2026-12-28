from __future__ import annotations

import json

from app.application.academy import COURSES
from app.application.services.academy_seed import RETIRED_SLUGS, course_statements
from app.application.services.course_catalog import (
    EXAM_PASS_RATIO,
    check_level,
    grade_quiz,
    review_quiz,
    slugify,
)

BLOCK_TYPES = {
    "heading",
    "paragraph",
    "list",
    "steps",
    "callout",
    "diagram",
    "chart",
    "photo",
    "table",
    "example",
    "exercise",
    "terms",
    "mistakes",
    "takeaways",
    "sources",
}
# Must match frontend/src/components/academy/diagrams.tsx and charts.tsx.
DIAGRAMS = {
    "fx-turnover",
    "supply-demand",
    "market-tiers",
    "order-flow",
    "long-short",
    "currency-pair",
    "pair-groups",
    "bid-ask",
    "pip-digits",
    "pip-value-table",
    "lot-sizes",
    "leverage-margin",
    "sessions",
    "participants",
    "trend-types",
    "candle-anatomy",
    "order-types",
    "broker-models",
    "cost-stack",
    "margin-ladder",
    "mt5-layout",
    "recovery-gain",
    "sr-flip",
    "fib-levels",
    "ma-cross",
    "rsi-zones",
    "mtf-stack",
    "candle-patterns",
    "chart-patterns",
    "rate-flow",
    "news-surprise",
    "asian-range",
    "regime-map",
    "liquidity-sweep",
    "fair-value-gap",
    "order-block",
    "bos-choch",
    "emotion-cycle",
    "walk-forward",
    "gold-drivers",
    "bot-pipeline",
    "prop-drawdown",
}
CHARTS = {"uptrend", "downtrend", "range", "candles-basic"}
BANNED = ("guaranteed profit", "risk-free", "can't lose", "sure profit")


def _lessons(course):
    for m in course["modules"]:
        yield from m["lessons"]


def test_courses_are_complete_and_valid() -> None:
    slugs = [c["slug"] for c in COURSES]
    assert len(slugs) == len(set(slugs))
    assert not set(slugs) & set(RETIRED_SLUGS)
    for c in COURSES:
        assert slugify(c["slug"]) == c["slug"]
        check_level(c["level"])
        assert isinstance(c["version"], int) and c["version"] >= 1
        assert len(c["summary"]) <= 600 and c["outcomes"] and c["modules"]
        keys = [lesson["key"] for lesson in _lessons(c)]
        assert len(keys) == len(set(keys)), "lesson keys must be unique"
        for lesson in _lessons(c):
            assert 2 <= len(lesson["title"]) <= 160
            assert lesson["objectives"], lesson["key"]
            types = {b["type"] for b in lesson["blocks"]}
            assert types <= BLOCK_TYPES, types - BLOCK_TYPES
            # Every lesson teaches, checks and summarises.
            assert {"takeaways"} <= types, lesson["key"]
            assert types & {"exercise", "example"}, lesson["key"]
            assert len(lesson["quiz"]) >= 4, lesson["key"]
            for b in lesson["blocks"]:
                if b["type"] == "diagram":
                    assert b["name"] in DIAGRAMS, b["name"]
                    assert b["alt"] and b["caption"]
                if b["type"] == "chart":
                    assert b["preset"] in CHARTS
                    assert "illustrative" in b["caption"].lower()
            text = json.dumps(lesson["blocks"]).lower()
            assert not any(w in text for w in BANNED), lesson["key"]
            for item in lesson["quiz"]:
                assert 0 <= item["answer"] < len(item["options"]) <= 6
                assert item["explain"]
        exam = c["exam"]
        assert len(exam["quiz"]) >= 15
        for item in exam["quiz"]:
            assert 0 <= item["answer"] < len(item["options"])


def test_exam_pass_mark_and_review() -> None:
    quiz = COURSES[0]["exam"]["quiz"]
    right = [item["answer"] for item in quiz]
    wrong_four = [(a + 1) % 2 if i < 4 else a for i, a in enumerate(right)]
    assert grade_quiz(quiz, right, pass_ratio=EXAM_PASS_RATIO)[2] is True
    # 16/20 = 80% passes, 15/20 fails.
    assert grade_quiz(quiz, wrong_four, pass_ratio=EXAM_PASS_RATIO)[2] is True
    wrong_five = [(a + 1) % 2 if i < 5 else a for i, a in enumerate(right)]
    assert grade_quiz(quiz, wrong_five, pass_ratio=EXAM_PASS_RATIO)[2] is False
    review = review_quiz(quiz, wrong_five, passed=False)
    assert "answer" not in review[0] and review[0]["correct"] is False
    assert review[10]["correct"] is True and review[10]["explain"]


def test_seed_updates_in_place_and_keeps_lesson_ids() -> None:
    course = COURSES[0]
    fresh = course_statements(course, None, {}, {})
    assert fresh[0][0].startswith("INSERT INTO public.courses")
    first_key = course["modules"][0]["lessons"][0]["key"]
    again = course_statements(
        course,
        {"id": "00000000-0000-0000-0000-000000000001"},
        {first_key: "00000000-0000-0000-0000-0000000000aa"},
        {},
    )
    assert again[0][0].startswith("UPDATE public.courses")
    updates = [s for s in again if s[0].startswith("UPDATE public.course_lessons")]
    assert len(updates) == 1 and updates[0][1][0].endswith("aa")
    # The exam is installed as the last lesson, in its own module.
    inserts = [s for s in again if s[0].startswith("INSERT INTO public.course_lessons")]
    assert inserts[-1][1][1] == "final-exam" and inserts[-1][1][6] == "exam"


def test_deepen_inserts_before_summary_and_rejects_unknown_keys() -> None:
    import pytest

    from app.application.academy.blocks import h, lesson, mistakes, p, q, takeaways
    from app.application.academy.depth import deepen

    base = {
        "slug": "x",
        "version": 1,
        "modules": [
            {
                "key": "m",
                "title": "M",
                "summary": "",
                "lessons": [
                    lesson(
                        "a",
                        "A",
                        5,
                        ["o"],
                        [*p("intro"), mistakes(("m", "f")), takeaways("t")],
                        [q("?", ["a", "b"], 0, "e")],
                    )
                ],
            }
        ],
    }
    out = deepen(base, {"a": [h("More"), *p("extra")]}, version=2)
    types = [b["type"] for b in out["modules"][0]["lessons"][0]["blocks"]]
    assert types == ["paragraph", "heading", "paragraph", "mistakes", "takeaways"]
    assert out["version"] == 2 and base["version"] == 1
    with pytest.raises(KeyError):
        deepen(base, {"nope": [h("x")]}, version=2)


def test_lesson_photos_are_hosted_on_quantforg_cloudinary() -> None:
    srcs = [
        b["src"]
        for c in COURSES
        for m in c["modules"]
        for lesson in m["lessons"]
        for b in lesson["blocks"]
        if b["type"] == "photo" and b.get("src")
    ]
    assert len(srcs) >= 23
    assert all(s.startswith("https://res.cloudinary.com/emzotavx/") for s in srcs)
