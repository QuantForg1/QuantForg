"""Course rules that do not touch the database."""

from __future__ import annotations

import re
from urllib.parse import urlparse

LEVELS = ("beginner", "intermediate", "advanced")
STATUSES = ("draft", "published")


class CourseError(ValueError):
    """A course or lesson change that is not allowed."""


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug[:80].strip("-") or "course"


def clean_video_url(value: str | None) -> str | None:
    """Only https links are kept, so a lesson cannot embed script or local files."""
    raw = (value or "").strip()
    if not raw:
        return None
    parsed = urlparse(raw)
    if parsed.scheme != "https" or not parsed.netloc:
        raise CourseError("Video link must start with https://")
    return raw[:500]


def clean_cover_url(value: str | None) -> str | None:
    return clean_video_url(value)


def check_level(level: str) -> str:
    if level not in LEVELS:
        raise CourseError("Level must be beginner, intermediate or advanced")
    return level


def check_publishable(lesson_count: int) -> None:
    if lesson_count < 1:
        raise CourseError("Add at least one lesson before publishing")


def percent_complete(done: int, total: int) -> int:
    if total <= 0:
        return 0
    return min(100, round(done * 100 / total))
