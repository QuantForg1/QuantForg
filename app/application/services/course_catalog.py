"""Course rules that do not touch the database."""

from __future__ import annotations

import re
from urllib.parse import urlparse

LEVELS = ("beginner", "intermediate", "advanced", "professional")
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
        raise CourseError(
            "Level must be beginner, intermediate, advanced or professional"
        )
    return level


def check_publishable(lesson_count: int) -> None:
    if lesson_count < 1:
        raise CourseError("Add at least one lesson before publishing")


def percent_complete(done: int, total: int) -> int:
    if total <= 0:
        return 0
    return min(100, round(done * 100 / total))


MAX_QUESTIONS = 10
PASS_RATIO = 0.7
EXAM_PASS_RATIO = 0.8


def parse_quiz(text: str | None) -> list[dict[str, object]]:
    """Parse the studio quiz text.

    Blocks are separated by a blank line. The first line is the question; each
    following line is an option; the correct option starts with ``*``.
    """
    raw = (text or "").strip()
    if not raw:
        return []
    quiz: list[dict[str, object]] = []
    for block in re.split(r"\n\s*\n", raw):
        lines = [ln.strip() for ln in block.strip().splitlines() if ln.strip()]
        if len(lines) < 3:
            raise CourseError(
                "Each question needs a question line and at least 2 options"
            )
        options: list[str] = []
        answer = -1
        for line in lines[1:]:
            correct = line.startswith("*")
            option = line.lstrip("*").strip()
            if not option:
                raise CourseError("An option is empty")
            if correct:
                if answer != -1:
                    raise CourseError(
                        "Mark only one correct option per question with *"
                    )
                answer = len(options)
            options.append(option[:200])
        if answer == -1:
            raise CourseError("Mark the correct option with * in each question")
        if len(options) > 6:
            raise CourseError("A question can have at most 6 options")
        quiz.append({"q": lines[0][:300], "options": options, "answer": answer})
    if len(quiz) > MAX_QUESTIONS:
        raise CourseError(f"A quiz can have at most {MAX_QUESTIONS} questions")
    return quiz


def public_quiz(quiz: list[dict[str, object]] | None) -> list[dict[str, object]]:
    """The quiz as learners see it: no answers."""
    return [{"q": q["q"], "options": q["options"]} for q in (quiz or [])]


def grade_quiz(
    quiz: list[dict[str, object]], answers: list[int], *, pass_ratio: float = PASS_RATIO
) -> tuple[int, int, bool]:
    total = len(quiz)
    if total == 0:
        return 0, 0, True
    correct = sum(
        1 for i, q in enumerate(quiz) if i < len(answers) and answers[i] == q["answer"]
    )
    needed = max(1, -(-int(total * pass_ratio * 100) // 100))
    return correct, total, correct >= needed


def review_quiz(
    quiz: list[dict[str, object]], answers: list[int], *, passed: bool
) -> list[dict[str, object]]:
    """Per-question feedback. The right answer is shown only after a pass, so a
    failed attempt teaches through the explanation without giving the key away."""
    out: list[dict[str, object]] = []
    for i, q in enumerate(quiz):
        right = i < len(answers) and answers[i] == q["answer"]
        item: dict[str, object] = {"correct": right}
        if q.get("explain") and (right or passed):
            item["explain"] = q["explain"]
        if passed:
            item["answer"] = q["answer"]
        out.append(item)
    return out


_CERT_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def new_certificate_code() -> str:
    """Unguessable, readable certificate code like QF-7K2M-9XQA-4TBR."""
    import secrets

    raw = "".join(secrets.choice(_CERT_ALPHABET) for _ in range(12))
    return f"QF-{raw[:4]}-{raw[4:8]}-{raw[8:]}"


def valid_certificate_code(code: str) -> bool:
    c = code.upper()
    if len(c) != 17 or not c.startswith("QF-") or c[7] != "-" or c[12] != "-":
        return False
    body = c[3:7] + c[8:12] + c[13:]
    return all(ch in _CERT_ALPHABET for ch in body)
