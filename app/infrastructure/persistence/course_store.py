# ruff: noqa: E501, S608  -- SQL text is built only from constants and allow-listed column names; values are always bound parameters.
"""Postgres course store. Missing tables stay unavailable."""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

from app.application.services.community_board import StoreUnavailable

_COURSE_COLS = (
    "c.id, c.slug, c.title, c.summary, c.level, c.cover_url, c.status, c.updated_at, "
    "(SELECT count(*) FROM public.course_lessons l WHERE l.course_id = c.id), "
    "(SELECT coalesce(sum(l.duration_min), 0) FROM public.course_lessons l "
    "WHERE l.course_id = c.id)"
)


def _unavailable(exc: ProgrammingError) -> None:
    if "does not exist" in str(exc).lower():
        raise StoreUnavailable from exc
    raise exc


def _time(value: Any) -> str:
    iso = getattr(value, "isoformat", None)
    return iso() if callable(iso) else ("" if value is None else str(value))


def _course(row: Any) -> dict[str, Any]:
    return {
        "id": str(row[0]),
        "slug": row[1],
        "title": row[2],
        "summary": row[3],
        "level": row[4],
        "cover_url": row[5],
        "status": row[6],
        "updated_at": _time(row[7]),
        "lesson_count": int(row[8]),
        "total_minutes": int(row[9]),
    }


def _lesson(row: Any) -> dict[str, Any]:
    return {
        "id": str(row[0]),
        "position": int(row[1]),
        "title": row[2],
        "body": row[3],
        "video_url": row[4],
        "duration_min": int(row[5]),
        "quiz": row[6] if isinstance(row[6], list) else [],
    }


class PostgresCourseStore:
    def __init__(self, database: Any) -> None:
        self._database = database

    async def _all(self, sql: str, params: dict[str, Any] | None = None) -> list[Any]:
        try:
            async with self._database.session() as session:
                result = await session.execute(text(sql), params or {})
                return list(result.all())
        except ProgrammingError as exc:
            _unavailable(exc)
            return []

    async def _write(self, sql: str, params: dict[str, Any]) -> None:
        try:
            async with self._database.session() as session:
                await session.execute(text(sql), params)
        except ProgrammingError as exc:
            _unavailable(exc)

    async def list_courses(self, *, published_only: bool) -> list[dict[str, Any]]:
        where = "WHERE c.status = 'published'" if published_only else ""
        rows = await self._all(
            f"SELECT {_COURSE_COLS} FROM public.courses c {where} ORDER BY c.updated_at DESC"
        )
        courses = [_course(r) for r in rows]
        if published_only:
            courses = [c for c in courses if c["lesson_count"] > 0]
        return courses

    async def course_by_slug(
        self, slug: str, *, published_only: bool
    ) -> dict[str, Any] | None:
        extra = " AND c.status = 'published'" if published_only else ""
        rows = await self._all(
            f"SELECT {_COURSE_COLS} FROM public.courses c WHERE c.slug = :slug{extra}",
            {"slug": slug},
        )
        return _course(rows[0]) if rows else None

    async def course_by_id(self, course_id: str) -> dict[str, Any] | None:
        rows = await self._all(
            f"SELECT {_COURSE_COLS} FROM public.courses c WHERE c.id = CAST(:id AS uuid)",
            {"id": course_id},
        )
        return _course(rows[0]) if rows else None

    async def lessons(self, course_id: str) -> list[dict[str, Any]]:
        rows = await self._all(
            "SELECT id, position, title, body, video_url, duration_min, quiz "
            "FROM public.course_lessons WHERE course_id = CAST(:id AS uuid) "
            "ORDER BY position, created_at",
            {"id": course_id},
        )
        return [_lesson(r) for r in rows]

    async def create_course(
        self,
        *,
        slug: str,
        title: str,
        summary: str,
        level: str,
        cover_url: str | None,
        user_id: str,
    ) -> str:
        rows = await self._all(
            "INSERT INTO public.courses (slug, title, summary, level, cover_url, created_by) "
            "VALUES (:slug, :title, :summary, :level, :cover, CAST(:uid AS uuid)) RETURNING id",
            {
                "slug": slug,
                "title": title,
                "summary": summary,
                "level": level,
                "cover": cover_url,
                "uid": user_id,
            },
        )
        return str(rows[0][0])

    async def slug_taken(self, slug: str) -> bool:
        rows = await self._all(
            "SELECT 1 FROM public.courses WHERE slug = :s", {"s": slug}
        )
        return bool(rows)

    async def update_course(self, course_id: str, fields: dict[str, Any]) -> None:
        allowed = {"title", "summary", "level", "cover_url", "status"}
        sets = [f"{k} = :{k}" for k in fields if k in allowed]
        if not sets:
            return
        params = {k: v for k, v in fields.items() if k in allowed}
        params["id"] = course_id
        await self._write(
            f"UPDATE public.courses SET {', '.join(sets)}, updated_at = now() "
            "WHERE id = CAST(:id AS uuid)",
            params,
        )

    async def delete_course(self, course_id: str) -> None:
        await self._write(
            "DELETE FROM public.courses WHERE id = CAST(:id AS uuid)", {"id": course_id}
        )

    async def add_lesson(
        self,
        course_id: str,
        *,
        title: str,
        body: str,
        video_url: str | None,
        duration_min: int,
        quiz: list[dict[str, Any]] | None = None,
    ) -> str:
        rows = await self._all(
            "INSERT INTO public.course_lessons (course_id, position, title, body, video_url, "
            "duration_min, quiz) VALUES (CAST(:cid AS uuid), "
            "(SELECT coalesce(max(position), 0) + 1 FROM public.course_lessons "
            "WHERE course_id = CAST(:cid AS uuid)), :title, :body, :video, :dur, CAST(:quiz AS jsonb)) RETURNING id",
            {
                "cid": course_id,
                "title": title,
                "body": body,
                "video": video_url,
                "dur": duration_min,
                "quiz": json.dumps(quiz or []),
            },
        )
        await self._write(
            "UPDATE public.courses SET updated_at = now() WHERE id = CAST(:id AS uuid)",
            {"id": course_id},
        )
        return str(rows[0][0])

    async def update_lesson(self, lesson_id: str, fields: dict[str, Any]) -> None:
        allowed = {"title", "body", "video_url", "duration_min", "position"}
        sets = [f"{k} = :{k}" for k in fields if k in allowed]
        if not sets:
            return
        params = {k: v for k, v in fields.items() if k in allowed}
        params["id"] = lesson_id
        await self._write(
            f"UPDATE public.course_lessons SET {', '.join(sets)}, updated_at = now() "
            "WHERE id = CAST(:id AS uuid)",
            params,
        )

    async def delete_lesson(self, lesson_id: str) -> None:
        await self._write(
            "DELETE FROM public.course_lessons WHERE id = CAST(:id AS uuid)",
            {"id": lesson_id},
        )

    async def completed(self, user_id: str, course_id: str) -> list[str]:
        rows = await self._all(
            "SELECT lesson_id FROM public.course_progress "
            "WHERE user_id = CAST(:u AS uuid) AND course_id = CAST(:c AS uuid)",
            {"u": user_id, "c": course_id},
        )
        return [str(r[0]) for r in rows]

    async def mark_complete(self, user_id: str, course_id: str, lesson_id: str) -> None:
        await self._write(
            "INSERT INTO public.course_progress (user_id, lesson_id, course_id) "
            "VALUES (CAST(:u AS uuid), CAST(:l AS uuid), CAST(:c AS uuid)) "
            "ON CONFLICT (user_id, lesson_id) DO NOTHING",
            {"u": user_id, "l": lesson_id, "c": course_id},
        )

    async def last_completed_at(self, user_id: str, course_id: str) -> str:
        rows = await self._all(
            "SELECT max(completed_at) FROM public.course_progress "
            "WHERE user_id = CAST(:u AS uuid) AND course_id = CAST(:c AS uuid)",
            {"u": user_id, "c": course_id},
        )
        return _time(rows[0][0]) if rows else ""
