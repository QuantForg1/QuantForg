from __future__ import annotations

from app.application.services.academy_content import COURSES
from app.application.services.course_catalog import check_level, parse_quiz, slugify


def test_academy_courses_are_valid() -> None:
    slugs = [c["slug"] for c in COURSES]
    assert len(slugs) == len(set(slugs)) >= 6
    for c in COURSES:
        assert slugify(c["slug"]) == c["slug"]
        check_level(c["level"])
        assert 3 <= len(c["title"]) <= 140 and len(c["summary"]) <= 600
        assert len(c["lessons"]) >= 3
        for lesson in c["lessons"]:
            assert 2 <= len(lesson["title"]) <= 160
            assert 200 <= len(lesson["body"]) <= 20000
            quiz = parse_quiz(lesson["quiz"])
            assert quiz, lesson["title"]
            for q in quiz:
                assert 0 <= q["answer"] < len(q["options"])
            # Education only: no promises of profit.
            low = lesson["body"].lower()
            assert "guaranteed profit" not in low and "risk-free" not in low
