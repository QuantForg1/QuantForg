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
