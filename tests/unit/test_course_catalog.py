import pytest

from app.application.services.course_catalog import (
    CourseError,
    check_level,
    check_publishable,
    clean_video_url,
    percent_complete,
    slugify,
)


def test_slugify():
    assert slugify("Gold Risk 101: Start Here!") == "gold-risk-101-start-here"
    assert slugify("!!!") == "course"


def test_video_url_only_https():
    assert clean_video_url("") is None
    assert clean_video_url("https://youtu.be/x") == "https://youtu.be/x"
    for bad in (
        "http://x.com/a",
        "javascript:alert(1)",
        "file:///etc/passwd",
        "https://",
    ):
        with pytest.raises(CourseError):
            clean_video_url(bad)


def test_level_and_publish_rules():
    assert check_level("advanced") == "advanced"
    with pytest.raises(CourseError):
        check_level("expert")
    with pytest.raises(CourseError):
        check_publishable(0)
    check_publishable(1)


def test_percent_complete():
    assert percent_complete(0, 0) == 0
    assert percent_complete(1, 3) == 33
    assert percent_complete(5, 3) == 100


def test_quiz_parse_grade_and_public_view():
    from app.application.services.course_catalog import (
        grade_quiz,
        parse_quiz,
        public_quiz,
    )

    quiz = parse_quiz(
        "What is XAUUSD?\n*Gold vs US dollar\nSilver\n\n"
        "Risk per trade?\nAll in\n*A small fixed share"
    )
    assert len(quiz) == 2 and quiz[0]["answer"] == 0 and quiz[1]["answer"] == 1
    assert all("answer" not in q for q in public_quiz(quiz))
    assert grade_quiz(quiz, [0, 1]) == (2, 2, True)
    assert grade_quiz(quiz, [1, 1])[2] is False
    assert grade_quiz(quiz, []) == (0, 2, False)
    assert parse_quiz("") == []
    for bad in ("Q?\nA\nB", "Q?\n*A\n*B", "Q?\nonly one"):
        with pytest.raises(CourseError):
            parse_quiz(bad)
