"""Seed the built-in QuantForg Academy courses once.

A course is inserted only when its slug does not exist yet, so edits made
later in the Course Studio (and courses the owner deletes on purpose, see
``QF_ACADEMY_SEED``) are never overwritten. Runs at startup in the background.
"""

from __future__ import annotations

import json
import os
from uuid import uuid4

from core.logging import get_logger

logger = get_logger(__name__)


def seed_enabled() -> bool:
    return os.environ.get("QF_ACADEMY_SEED", "1").strip().lower() not in {
        "0",
        "false",
        "off",
        "no",
    }


def seed_academy() -> int:
    """Insert missing Academy courses. Returns the number of courses added."""
    if os.environ.get("PYTEST_CURRENT_TEST") or not seed_enabled():
        return 0
    from app.application.services.academy_content import COURSES
    from app.application.services.course_catalog import parse_quiz
    from app.infrastructure.persistence.direct_postgres import (
        direct_postgres_available,
        execute,
        execute_transaction,
        fetch,
    )

    if not direct_postgres_available():
        return 0
    execute(
        "CREATE TABLE IF NOT EXISTS public.academy_seed_log ("
        "slug TEXT PRIMARY KEY, seeded_at TIMESTAMPTZ NOT NULL DEFAULT NOW())"
    )
    execute("ALTER TABLE public.academy_seed_log ENABLE ROW LEVEL SECURITY")
    done = {str(r["slug"]) for r in fetch("SELECT slug FROM public.academy_seed_log")}
    existing = {str(r["slug"]) for r in fetch("SELECT slug FROM public.courses")}
    added = 0
    for course in COURSES:
        slug = course["slug"]
        if slug in done:
            continue  # seeded before: a deleted course stays deleted
        if slug in existing:
            execute(
                "INSERT INTO public.academy_seed_log (slug) VALUES ($1) "
                "ON CONFLICT DO NOTHING",
                slug,
            )
            continue
        course_id = str(uuid4())
        statements: list[tuple[str, tuple[object, ...]]] = [
            (
                "INSERT INTO public.courses (id, slug, title, summary, level, status) "
                "VALUES ($1::uuid, $2, $3, $4, $5, 'published')",
                (course_id, slug, course["title"], course["summary"], course["level"]),
            )
        ]
        statements += [
            (
                "INSERT INTO public.course_lessons "
                "(course_id, position, title, body, duration_min, quiz) "
                "VALUES ($1::uuid, $2, $3, $4, $5, $6::jsonb)",
                (
                    course_id,
                    pos,
                    lesson["title"],
                    lesson["body"].strip(),
                    int(lesson.get("duration_min") or 5),
                    json.dumps(parse_quiz(lesson.get("quiz") or "")),
                ),
            )
            for pos, lesson in enumerate(course["lessons"])
        ]
        statements.append(
            ("INSERT INTO public.academy_seed_log (slug) VALUES ($1)", (slug,))
        )
        try:
            execute_transaction(statements)
        except Exception:
            logger.warning("academy_seed_course_failed", slug=slug)
            continue
        added += 1
    if added:
        logger.info("academy_seeded", courses=added)
    return added
