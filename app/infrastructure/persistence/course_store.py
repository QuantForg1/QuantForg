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
    "WHERE l.course_id = c.id), "
    "c.subtitle, c.path, c.position, c.hours, c.audience, c.outcomes, c.prerequisites, "
    "c.theme, (SELECT count(*) FROM public.course_modules m WHERE m.course_id = c.id), "
    "(SELECT m.id::text FROM public.course_media m WHERE m.course_id = c.id "
    "AND m.lesson_id IS NULL AND m.slot = 'cover' LIMIT 1)"
)


def _json_list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except ValueError:
            return []
        return parsed if isinstance(parsed, list) else []
    return []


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
        "subtitle": row[10] or "",
        "path": row[11] or "foundation",
        "position": int(row[12] or 100),
        "hours": float(row[13]) if row[13] is not None else None,
        "audience": row[14] or "",
        "outcomes": _json_list(row[15]),
        "prerequisites": _json_list(row[16]),
        "theme": row[17] or "teal",
        "module_count": int(row[18] or 0),
        "cover_media": f"/api/v1/courses/media/{row[19]}" if row[19] else None,
    }


def _lesson(row: Any) -> dict[str, Any]:
    return {
        "id": str(row[0]),
        "position": int(row[1]),
        "title": row[2],
        "body": row[3],
        "video_url": row[4],
        "duration_min": int(row[5]),
        "quiz": _json_list(row[6]),
        "module_id": str(row[7]) if row[7] else None,
        "key": row[8],
        "kind": row[9] or "lesson",
        "blocks": _json_list(row[10]),
        "objectives": _json_list(row[11]),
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
            f"SELECT {_COURSE_COLS} FROM public.courses c {where} "
            "ORDER BY c.position, c.updated_at DESC"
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
            "SELECT id, position, title, body, video_url, duration_min, quiz, "
            "module_id, lkey, kind, blocks, objectives "
            "FROM public.course_lessons WHERE course_id = CAST(:id AS uuid) "
            "ORDER BY position, created_at",
            {"id": course_id},
        )
        return [_lesson(r) for r in rows]

    async def modules(self, course_id: str) -> list[dict[str, Any]]:
        rows = await self._all(
            "SELECT id, mkey, position, title, summary FROM public.course_modules "
            "WHERE course_id = CAST(:id AS uuid) ORDER BY position",
            {"id": course_id},
        )
        return [
            {
                "id": str(r[0]),
                "key": r[1],
                "position": int(r[2]),
                "title": r[3],
                "summary": r[4],
            }
            for r in rows
        ]

    async def lesson_media(self, course_id: str) -> list[dict[str, Any]]:
        """Photos uploaded for this course: cover and per-lesson slots."""
        rows = await self._all(
            "SELECT id, lesson_id, slot, alt, caption, credit FROM public.course_media "
            "WHERE course_id = CAST(:id AS uuid)",
            {"id": course_id},
        )
        return [
            {
                "id": str(r[0]),
                "lesson_id": str(r[1]) if r[1] else None,
                "slot": r[2],
                "alt": r[3],
                "caption": r[4],
                "credit": r[5],
                "src": f"/api/v1/courses/media/{r[0]}",
            }
            for r in rows
        ]

    async def media(self, media_id: str) -> tuple[str, bytes | None, str | None] | None:
        """(mime, bytes, url). Cloudinary-hosted photos have a url and no bytes."""
        rows = await self._all(
            "SELECT mime, bytes, url FROM public.course_media WHERE id = CAST(:id AS uuid)",
            {"id": media_id},
        )
        if not rows:
            return None
        r = rows[0]
        return (str(r[0]), bytes(r[1]) if r[1] is not None else None, r[2])

    async def save_media(
        self,
        *,
        course_id: str,
        lesson_id: str | None,
        slot: str,
        mime: str,
        data: bytes | None,
        alt: str,
        caption: str,
        credit: str,
        url: str | None = None,
    ) -> str:
        await self._write(
            "DELETE FROM public.course_media WHERE course_id = CAST(:c AS uuid) "
            "AND slot = :slot AND lesson_id IS NOT DISTINCT FROM CAST(:l AS uuid)",
            {"c": course_id, "l": lesson_id, "slot": slot},
        )
        rows = await self._all(
            "INSERT INTO public.course_media "
            "(course_id, lesson_id, slot, mime, bytes, url, alt, caption, credit) VALUES "
            "(CAST(:c AS uuid), CAST(:l AS uuid), :slot, :mime, :data, :url, :alt, :cap, :cr) "
            "RETURNING id",
            {
                "c": course_id,
                "l": lesson_id,
                "slot": slot,
                "mime": mime,
                "data": data,
                "url": url,
                "alt": alt,
                "cap": caption,
                "cr": credit,
            },
        )
        return str(rows[0][0])

    async def delete_media(self, media_id: str) -> None:
        await self._write(
            "DELETE FROM public.course_media WHERE id = CAST(:id AS uuid)",
            {"id": media_id},
        )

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

    async def issue_certificate(
        self, user_id: str, course_id: str, name: str, code: str
    ) -> dict[str, Any]:
        """Return the user's certificate for the course, creating it once."""
        await self._write(
            "INSERT INTO public.course_certificates (code, user_id, course_id, name) "
            "VALUES (:code, CAST(:u AS uuid), CAST(:c AS uuid), :name) "
            "ON CONFLICT (user_id, course_id) DO NOTHING",
            {"code": code, "u": user_id, "c": course_id, "name": name},
        )
        rows = await self._all(
            "SELECT code, name, issued_at FROM public.course_certificates "
            "WHERE user_id = CAST(:u AS uuid) AND course_id = CAST(:c AS uuid)",
            {"u": user_id, "c": course_id},
        )
        r = rows[0]
        return {"code": r[0], "name": r[1], "issued_at": _time(r[2])}

    async def certificate_by_code(self, code: str) -> dict[str, Any] | None:
        rows = await self._all(
            "SELECT cc.code, cc.name, cc.issued_at, c.slug, c.title, c.level, c.hours, "
            "(SELECT count(*) FROM public.course_lessons l WHERE l.course_id = c.id) "
            "FROM public.course_certificates cc JOIN public.courses c ON c.id = cc.course_id "
            "WHERE cc.code = :code",
            {"code": code},
        )
        if not rows:
            return None
        r = rows[0]
        return {
            "code": r[0],
            "name": r[1],
            "issued_at": _time(r[2]),
            "course_slug": r[3],
            "course_title": r[4],
            "level": r[5],
            "hours": float(r[6]) if r[6] is not None else None,
            "lesson_count": int(r[7] or 0),
        }

    async def last_completed_at(self, user_id: str, course_id: str) -> str:
        rows = await self._all(
            "SELECT max(completed_at) FROM public.course_progress "
            "WHERE user_id = CAST(:u AS uuid) AND course_id = CAST(:c AS uuid)",
            {"u": user_id, "c": course_id},
        )
        return _time(rows[0][0]) if rows else ""
