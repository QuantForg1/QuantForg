# ruff: noqa: E501  -- long SQL strings read better unbroken.
"""Install and update the built-in QuantForg Academy courses.

Built-in courses live in code (``app.application.academy``). Each course has
a ``version``; when it changes, the course, its modules and its lessons are
updated in place. Lessons are matched by their stable ``key``, so a learner's
progress survives content updates. Lessons removed from the code are deleted.

The first Academy (seven short courses) is retired once: those courses are
deleted the first time this runs. Set ``QF_ACADEMY_SEED=0`` to turn all of
this off.
"""

from __future__ import annotations

import json
import os
from decimal import Decimal
from typing import Any
from uuid import uuid4

from core.logging import get_logger

logger = get_logger(__name__)

RETIRED_SLUGS = (
    "risk-management-basics",
    "trading-gold-xauusd",
    "trading-psychology-discipline",
    "prop-firm-challenge",
    "avoid-forex-scams",
    "using-the-quantforg-robot",
    "ibanze-rya-forex-ikinyarwanda",
)


def seed_enabled() -> bool:
    return os.environ.get("QF_ACADEMY_SEED", "1").strip().lower() not in {
        "0",
        "false",
        "off",
        "no",
    }


def course_statements(
    course: dict[str, Any],
    existing: dict[str, Any] | None,
    lesson_ids: dict[str, str],
    module_ids: dict[str, str],
) -> list[tuple[str, tuple[object, ...]]]:
    """SQL to make the database match one built-in course.

    ``existing`` is the course row (id) or None; ``lesson_ids``/``module_ids``
    map existing keys to row ids so they are updated, not recreated.
    """
    course_id = existing["id"] if existing else str(uuid4())
    meta = (
        course["title"],
        course["summary"],
        course["level"],
        course.get("subtitle", ""),
        course.get("path", "foundation"),
        int(course.get("position", 100)),
        Decimal(str(course["hours"])) if course.get("hours") is not None else None,
        course.get("audience", ""),
        json.dumps(course.get("outcomes", [])),
        json.dumps(course.get("prerequisites", [])),
        course.get("theme", "teal"),
        int(course["version"]),
    )
    stmts: list[tuple[str, tuple[object, ...]]] = []
    if existing:
        stmts.append(
            (
                "UPDATE public.courses SET title=$2, summary=$3, level=$4, subtitle=$5, "
                "path=$6, position=$7, hours=$8, audience=$9, outcomes=$10::jsonb, "
                "prerequisites=$11::jsonb, theme=$12, builtin_version=$13, "
                "status='published', updated_at=now() WHERE id=$1::uuid",
                (course_id, *meta),
            )
        )
    else:
        stmts.append(
            (
                "INSERT INTO public.courses (id, slug, title, summary, level, subtitle, "
                "path, position, hours, audience, outcomes, prerequisites, theme, "
                "builtin_version, status) VALUES ($1::uuid, $2, $3, $4, $5, $6, $7, $8, "
                "$9, $10, $11::jsonb, $12::jsonb, $13, $14, 'published')",
                (course_id, course["slug"], *meta),
            )
        )

    modules = list(course["modules"])
    if course.get("exam"):
        modules.append(
            {
                "key": "final-exam",
                "title": "Final exam",
                "summary": "Pass to earn your certificate.",
                "lessons": [{**course["exam"], "kind": "exam"}],
            }
        )
    keep_lessons: list[str] = []
    keep_modules: list[str] = []
    position = 0
    for m_pos, module in enumerate(modules):
        mid = module_ids.get(module["key"]) or str(uuid4())
        keep_modules.append(module["key"])
        stmts.append(
            (
                "INSERT INTO public.course_modules (id, course_id, mkey, position, title, "
                "summary) VALUES ($1::uuid, $2::uuid, $3, $4, $5, $6) "
                "ON CONFLICT (course_id, mkey) DO UPDATE SET position=EXCLUDED.position, "
                "title=EXCLUDED.title, summary=EXCLUDED.summary",
                (
                    mid,
                    course_id,
                    module["key"],
                    m_pos,
                    module["title"],
                    module.get("summary", ""),
                ),
            )
        )
        for lesson in module["lessons"]:
            position += 1
            keep_lessons.append(lesson["key"])
            values = (
                lesson["title"],
                int(lesson.get("duration_min", 10)),
                json.dumps(lesson.get("quiz", [])),
                mid,
                lesson.get("kind", "lesson"),
                json.dumps(lesson.get("blocks", [])),
                json.dumps(lesson.get("objectives", [])),
                position,
            )
            lid = lesson_ids.get(lesson["key"])
            if lid:
                stmts.append(
                    (
                        "UPDATE public.course_lessons SET title=$2, duration_min=$3, "
                        "quiz=$4::jsonb, module_id=$5::uuid, kind=$6, blocks=$7::jsonb, "
                        "objectives=$8::jsonb, position=$9, body='', updated_at=now() "
                        "WHERE id=$1::uuid",
                        (lid, *values),
                    )
                )
            else:
                stmts.append(
                    (
                        "INSERT INTO public.course_lessons (course_id, lkey, title, "
                        "duration_min, quiz, module_id, kind, blocks, objectives, "
                        "position, body) VALUES ($1::uuid, $2, $3, $4, $5::jsonb, "
                        "$6::uuid, $7, $8::jsonb, $9::jsonb, $10, '')",
                        (course_id, lesson["key"], *values),
                    )
                )
    stmts.append(
        (
            "DELETE FROM public.course_lessons WHERE course_id=$1::uuid "
            "AND lkey IS NOT NULL AND NOT (lkey = ANY($2::text[]))",
            (course_id, keep_lessons),
        )
    )
    stmts.append(
        (
            "DELETE FROM public.course_modules WHERE course_id=$1::uuid "
            "AND NOT (mkey = ANY($2::text[]))",
            (course_id, keep_modules),
        )
    )
    return stmts


def _apply(statements: list[tuple[str, tuple[object, ...]]]) -> None:
    """Run statements in one transaction. Unlike ``execute_transaction``,
    a statement that touches no rows (an empty DELETE) is fine."""
    from app.infrastructure.persistence import direct_postgres as dp

    async def _go() -> None:
        pool = await dp._ensure_pool()
        async with pool.acquire() as conn, conn.transaction():
            for query, args in statements:
                await conn.execute(query, *args)

    dp._run(_go(), timeout=60)


def seed_academy() -> int:
    """Install or update built-in courses. Returns the number changed."""
    if os.environ.get("PYTEST_CURRENT_TEST") or not seed_enabled():
        return 0
    from app.application.academy import COURSES
    from app.infrastructure.persistence.direct_postgres import (
        direct_postgres_available,
        execute,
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

    if "retired:v1" not in done:
        _apply(
            [
                (
                    "DELETE FROM public.courses WHERE slug = ANY($1::text[])",
                    (list(RETIRED_SLUGS),),
                ),
                (
                    "INSERT INTO public.academy_seed_log (slug) VALUES ('retired:v1') "
                    "ON CONFLICT DO NOTHING",
                    (),
                ),
            ]
        )
        logger.info("academy_v1_retired", courses=len(RETIRED_SLUGS))

    changed = 0
    for course in COURSES:
        rows = fetch(
            "SELECT id::text AS id, builtin_version FROM public.courses WHERE slug=$1",
            course["slug"],
        )
        existing = rows[0] if rows else None
        if existing and existing.get("builtin_version") == course["version"]:
            continue
        lesson_ids: dict[str, str] = {}
        module_ids: dict[str, str] = {}
        if existing:
            lesson_ids = {
                str(r["lkey"]): str(r["id"])
                for r in fetch(
                    "SELECT id::text AS id, lkey FROM public.course_lessons "
                    "WHERE course_id=$1::uuid AND lkey IS NOT NULL",
                    existing["id"],
                )
            }
            module_ids = {
                str(r["mkey"]): str(r["id"])
                for r in fetch(
                    "SELECT id::text AS id, mkey FROM public.course_modules "
                    "WHERE course_id=$1::uuid",
                    existing["id"],
                )
            }
        try:
            _apply(course_statements(course, existing, lesson_ids, module_ids))
        except Exception:
            logger.warning("academy_course_seed_failed", slug=course["slug"])
            continue
        changed += 1
    if changed:
        logger.info("academy_seeded", courses=changed)
    return changed
