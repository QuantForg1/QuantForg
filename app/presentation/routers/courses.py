"""Courses API: catalog, quizzes, progress, certificate and studio."""

from __future__ import annotations

import functools
import secrets
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import RedirectResponse, Response
from pydantic import BaseModel, Field

from app.application.dto.auth import AuthUserDTO
from app.application.services.community_board import StoreUnavailable
from app.application.services.course_catalog import (
    EXAM_PASS_RATIO,
    PASS_RATIO,
    CourseError,
    check_level,
    check_publishable,
    clean_cover_url,
    clean_video_url,
    grade_quiz,
    new_certificate_code,
    parse_quiz,
    percent_complete,
    public_quiz,
    review_quiz,
    slugify,
    valid_certificate_code,
)
from app.application.services.public_cache import PUBLIC_COURSES
from app.domain.enums.user import UserRole
from app.infrastructure.media.cloudinary import upload_image
from app.infrastructure.persistence.course_store import PostgresCourseStore
from app.presentation.dependencies.auth import CurrentUser, require_roles
from core.di.container import get_container

router = APIRouter(prefix="/courses", tags=["courses"])

Studio = Annotated[AuthUserDTO, Depends(require_roles(UserRole.OWNER, UserRole.ADMIN))]


class CourseIn(BaseModel):
    title: str = Field(min_length=3, max_length=140)
    summary: str = Field(default="", max_length=600)
    level: str = "beginner"
    cover_url: str | None = None


class CourseEdit(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=140)
    summary: str | None = Field(default=None, max_length=600)
    level: str | None = None
    cover_url: str | None = None
    status: str | None = Field(default=None, pattern="^(draft|published)$")


class LessonIn(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    body: str = Field(default="", max_length=20000)
    video_url: str | None = None
    duration_min: int = Field(default=5, ge=1, le=600)
    quiz: str = Field(default="", max_length=6000)


class QuizAnswers(BaseModel):
    answers: list[int] = Field(max_length=40)


class LessonEdit(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=160)
    body: str | None = Field(default=None, max_length=20000)
    video_url: str | None = None
    duration_min: int | None = Field(default=None, ge=1, le=600)
    position: int | None = Field(default=None, ge=0, le=10000)


def _store() -> PostgresCourseStore:
    return PostgresCourseStore(get_container().database)


def _invalidates(fn: Any) -> Any:
    """Clear the public course cache after a successful studio write."""

    @functools.wraps(fn)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        result = await fn(*args, **kwargs)
        PUBLIC_COURSES.clear()
        return result

    return wrapper


def _unavailable() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Courses are not available yet",
    )


def _bad(exc: CourseError) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
    )


def _uuid(value: str) -> str:
    try:
        return str(UUID(value))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Not found") from exc


# ---- Studio (owner/admin). Declared first so "/studio" never reads as a slug. ----


@router.get("/studio/all")
async def studio_list(_: Studio) -> dict[str, Any]:
    try:
        return {"courses": await _store().list_courses(published_only=False)}
    except StoreUnavailable as exc:
        raise _unavailable() from exc


@router.get("/studio/{course_id}")
async def studio_read(course_id: str, _: Studio) -> dict[str, Any]:
    store = _store()
    try:
        course = await store.course_by_id(_uuid(course_id))
        if course is None:
            raise HTTPException(status_code=404, detail="Course not found")
        return {"course": course, "lessons": await store.lessons(course["id"])}
    except StoreUnavailable as exc:
        raise _unavailable() from exc


@router.post("/studio", status_code=status.HTTP_201_CREATED)
@_invalidates
async def studio_create(body: CourseIn, user: Studio) -> dict[str, Any]:
    store = _store()
    try:
        level = check_level(body.level)
        cover = clean_cover_url(body.cover_url)
        base = slugify(body.title)
        slug, n = base, 2
        while await store.slug_taken(slug):
            slug = f"{base}-{n}"
            n += 1
        course_id = await store.create_course(
            slug=slug,
            title=body.title.strip(),
            summary=body.summary.strip(),
            level=level,
            cover_url=cover,
            user_id=str(user.id),
        )
        return {"id": course_id, "slug": slug}
    except CourseError as exc:
        raise _bad(exc) from exc
    except StoreUnavailable as exc:
        raise _unavailable() from exc


@router.patch("/studio/{course_id}")
@_invalidates
async def studio_update(course_id: str, body: CourseEdit, _: Studio) -> dict[str, Any]:
    store = _store()
    cid = _uuid(course_id)
    try:
        course = await store.course_by_id(cid)
        if course is None:
            raise HTTPException(status_code=404, detail="Course not found")
        fields: dict[str, Any] = {}
        if body.title is not None:
            fields["title"] = body.title.strip()
        if body.summary is not None:
            fields["summary"] = body.summary.strip()
        if body.level is not None:
            fields["level"] = check_level(body.level)
        if "cover_url" in body.model_fields_set:
            fields["cover_url"] = clean_cover_url(body.cover_url)
        if body.status is not None:
            if body.status == "published":
                check_publishable(course["lesson_count"])
            fields["status"] = body.status
        await store.update_course(cid, fields)
        return {"ok": True}
    except CourseError as exc:
        raise _bad(exc) from exc
    except StoreUnavailable as exc:
        raise _unavailable() from exc


@router.delete("/studio/{course_id}")
@_invalidates
async def studio_delete(course_id: str, _: Studio) -> dict[str, Any]:
    try:
        await _store().delete_course(_uuid(course_id))
        return {"ok": True}
    except StoreUnavailable as exc:
        raise _unavailable() from exc


@router.post("/studio/{course_id}/lessons", status_code=status.HTTP_201_CREATED)
@_invalidates
async def studio_add_lesson(
    course_id: str, body: LessonIn, _: Studio
) -> dict[str, Any]:
    store = _store()
    cid = _uuid(course_id)
    try:
        if await store.course_by_id(cid) is None:
            raise HTTPException(status_code=404, detail="Course not found")
        lesson_id = await store.add_lesson(
            cid,
            title=body.title.strip(),
            body=body.body,
            video_url=clean_video_url(body.video_url),
            duration_min=body.duration_min,
            quiz=parse_quiz(body.quiz),
        )
        return {"id": lesson_id}
    except CourseError as exc:
        raise _bad(exc) from exc
    except StoreUnavailable as exc:
        raise _unavailable() from exc


@router.patch("/studio/lessons/{lesson_id}")
@_invalidates
async def studio_update_lesson(
    lesson_id: str, body: LessonEdit, _: Studio
) -> dict[str, Any]:
    fields: dict[str, Any] = {}
    try:
        for key in ("title", "body", "duration_min", "position"):
            value = getattr(body, key)
            if value is not None:
                fields[key] = value.strip() if key == "title" else value
        if "video_url" in body.model_fields_set:
            fields["video_url"] = clean_video_url(body.video_url)
        await _store().update_lesson(_uuid(lesson_id), fields)
        return {"ok": True}
    except CourseError as exc:
        raise _bad(exc) from exc
    except StoreUnavailable as exc:
        raise _unavailable() from exc


@router.delete("/studio/lessons/{lesson_id}")
@_invalidates
async def studio_delete_lesson(lesson_id: str, _: Studio) -> dict[str, Any]:
    try:
        await _store().delete_lesson(_uuid(lesson_id))
        return {"ok": True}
    except StoreUnavailable as exc:
        raise _unavailable() from exc


# ---- Public catalog ----


# ---- Lesson photos (owner uploads real, licensed photos into slots) ----

_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
_MAX_IMAGE = 3 * 1024 * 1024


@router.get("/certificates/{code}")
async def verify_certificate(code: str) -> dict[str, Any]:
    """Public verification of a certificate by its code."""
    if not valid_certificate_code(code):
        raise HTTPException(status_code=404, detail="Certificate not found")
    try:
        cert = await _store().certificate_by_code(code.upper())
    except StoreUnavailable as exc:
        raise _unavailable() from exc
    if cert is None:
        raise HTTPException(status_code=404, detail="Certificate not found")
    return cert


@router.get("/media/{media_id}")
async def media(media_id: str) -> Response:
    try:
        found = await _store().media(_uuid(media_id))
    except StoreUnavailable as exc:
        raise _unavailable() from exc
    if found is None:
        raise HTTPException(status_code=404, detail="Not found")
    mime, data, url = found
    if url:
        return RedirectResponse(
            url, status_code=307, headers={"Cache-Control": "public, max-age=86400"}
        )
    if data is None:
        raise HTTPException(status_code=404, detail="Not found")
    return Response(
        content=data,
        media_type=mime,
        headers={"Cache-Control": "public, max-age=604800, immutable"},
    )


@router.get("/studio/{course_id}/photo-slots")
async def studio_photo_slots(course_id: str, _: Studio) -> dict[str, Any]:
    """Every photo the lessons ask for (from the lesson's photo blocks), with
    the brief and whether a photo has been uploaded."""
    store = _store()
    cid = _uuid(course_id)
    try:
        lessons = await store.lessons(cid)
        media_rows = await store.lesson_media(cid)
    except StoreUnavailable as exc:
        raise _unavailable() from exc
    filled = {(m["lesson_id"], m["slot"]): m for m in media_rows}
    slots = [
        {
            "lesson_id": None,
            "lesson_title": "Course cover",
            "slot": "cover",
            "brief": "Wide course cover photo, 1600x900 or larger.",
            "media": filled.get((None, "cover")),
        }
    ]
    for lesson in lessons:
        for block in lesson.get("blocks") or []:
            if isinstance(block, dict) and block.get("type") == "photo":
                slot = str(block.get("slot") or "")
                slots.append(
                    {
                        "lesson_id": lesson["id"],
                        "lesson_title": lesson["title"],
                        "slot": slot,
                        "brief": block.get("brief") or "",
                        "media": filled.get((lesson["id"], slot)),
                    }
                )
    return {"slots": slots}


@router.post("/studio/{course_id}/media", status_code=status.HTTP_201_CREATED)
@_invalidates
async def studio_upload_media(
    course_id: str,
    _: Studio,
    file: Annotated[UploadFile, File()],
    slot: Annotated[str, Form(max_length=60)],
    lesson_id: Annotated[str | None, Form()] = None,
    alt: Annotated[str, Form(max_length=300)] = "",
    caption: Annotated[str, Form(max_length=300)] = "",
    credit: Annotated[str, Form(max_length=200)] = "",
) -> dict[str, Any]:
    mime = (file.content_type or "").lower()
    if mime not in _IMAGE_TYPES:
        raise HTTPException(status_code=422, detail="Use a JPEG, PNG or WebP image")
    data = await file.read(_MAX_IMAGE + 1)
    if len(data) > _MAX_IMAGE:
        raise HTTPException(status_code=413, detail="Images must be 3 MB or smaller")
    if not alt.strip():
        raise HTTPException(status_code=422, detail="Describe the photo (alt text)")
    cid = _uuid(course_id)
    lid = _uuid(lesson_id) if lesson_id else None
    # Prefer Cloudinary when CLOUDINARY_URL is set; otherwise keep bytes in the DB.
    hosted = await upload_image(
        data,
        mime=mime,
        public_id=(
            f"{cid}/{lid or 'course'}-"
            f"{slugify(slot)[:40] or 'photo'}-{secrets.token_hex(3)}"
        ),
    )
    try:
        media_id = await _store().save_media(
            course_id=cid,
            lesson_id=lid,
            slot=slot.strip(),
            mime=mime,
            data=None if hosted else data,
            url=hosted,
            alt=alt.strip(),
            caption=caption.strip(),
            credit=credit.strip(),
        )
    except StoreUnavailable as exc:
        raise _unavailable() from exc
    return {"id": media_id, "src": f"/api/v1/courses/media/{media_id}"}


@router.delete("/studio/media/{media_id}")
@_invalidates
async def studio_delete_media(media_id: str, _: Studio) -> dict[str, Any]:
    try:
        await _store().delete_media(_uuid(media_id))
    except StoreUnavailable as exc:
        raise _unavailable() from exc
    return {"deleted": True}


@router.get("")
async def catalog() -> dict[str, Any]:
    async def load() -> dict[str, Any]:
        return {"courses": await _store().list_courses(published_only=True)}

    try:
        result: dict[str, Any] = await PUBLIC_COURSES.get_or_load("catalog", load)
        return result
    except StoreUnavailable:
        return {"courses": [], "available": False}


@router.get("/me/progress")
async def my_progress(user: CurrentUser) -> dict[str, Any]:
    """Progress on every published course, for the Academy dashboard."""
    store = _store()
    try:
        out: dict[str, Any] = {}
        for course in await store.list_courses(published_only=True):
            total = int(course.get("lesson_count") or 0)
            if total < 1:
                continue
            done = await store.completed(str(user.id), course["id"])
            out[course["slug"]] = {
                "completed": len(done),
                "total": total,
                "percent": percent_complete(len(done), total),
            }
        return {"progress": out}
    except StoreUnavailable:
        return {"progress": {}, "available": False}


async def _load_detail(slug: str) -> dict[str, Any] | None:
    store = _store()
    course = await store.course_by_slug(slug, published_only=True)
    if course is None or course["lesson_count"] < 1:
        return None
    lessons = await store.lessons(course["id"])
    for item in lessons:
        item["quiz"] = public_quiz(item.get("quiz"))
    modules = await store.modules(course["id"])
    media = await store.lesson_media(course["id"])
    return {"course": course, "modules": modules, "lessons": lessons, "media": media}


@router.get("/{slug}")
async def detail(slug: str) -> dict[str, Any]:
    try:
        data: dict[str, Any] | None = await PUBLIC_COURSES.get_or_load(
            f"detail:{slug}", lambda: _load_detail(slug)
        )
    except StoreUnavailable as exc:
        raise _unavailable() from exc
    if data is None:
        raise HTTPException(status_code=404, detail="Course not found")
    return data


# ---- Per-user progress (server side) ----


@router.get("/{slug}/progress")
async def progress(slug: str, user: CurrentUser) -> dict[str, Any]:
    store = _store()
    try:
        course = await store.course_by_slug(slug, published_only=True)
        if course is None:
            raise HTTPException(status_code=404, detail="Course not found")
        done = await store.completed(str(user.id), course["id"])
        return {
            "completed_lesson_ids": done,
            "percent": percent_complete(len(done), course["lesson_count"]),
        }
    except StoreUnavailable as exc:
        raise _unavailable() from exc


@router.post("/{slug}/lessons/{lesson_id}/complete")
async def complete(slug: str, lesson_id: str, user: CurrentUser) -> dict[str, Any]:
    store = _store()
    lid = _uuid(lesson_id)
    try:
        course = await store.course_by_slug(slug, published_only=True)
        if course is None:
            raise HTTPException(status_code=404, detail="Course not found")
        lesson = next(
            (x for x in await store.lessons(course["id"]) if x["id"] == lid), None
        )
        if lesson is None:
            raise HTTPException(status_code=404, detail="Lesson not found")
        if lesson.get("quiz"):
            raise HTTPException(
                status_code=409, detail="Pass the lesson quiz to complete it"
            )
        await store.mark_complete(str(user.id), course["id"], lid)
        done = await store.completed(str(user.id), course["id"])
        return {
            "completed_lesson_ids": done,
            "percent": percent_complete(len(done), course["lesson_count"]),
        }
    except StoreUnavailable as exc:
        raise _unavailable() from exc


@router.post("/{slug}/lessons/{lesson_id}/quiz")
async def submit_quiz(
    slug: str, lesson_id: str, body: QuizAnswers, user: CurrentUser
) -> dict[str, Any]:
    store = _store()
    lid = _uuid(lesson_id)
    try:
        course = await store.course_by_slug(slug, published_only=True)
        if course is None:
            raise HTTPException(status_code=404, detail="Course not found")
        lesson = next(
            (x for x in await store.lessons(course["id"]) if x["id"] == lid), None
        )
        if lesson is None or not lesson.get("quiz"):
            raise HTTPException(status_code=404, detail="Quiz not found")
        ratio = EXAM_PASS_RATIO if lesson.get("kind") == "exam" else PASS_RATIO
        correct, total, passed = grade_quiz(
            lesson["quiz"], body.answers, pass_ratio=ratio
        )
        if passed:
            await store.mark_complete(str(user.id), course["id"], lid)
        done = await store.completed(str(user.id), course["id"])
        return {
            "passed": passed,
            "correct": correct,
            "total": total,
            "pass_mark": round(ratio * 100),
            "review": review_quiz(lesson["quiz"], body.answers, passed=passed),
            "completed_lesson_ids": done,
            "percent": percent_complete(len(done), course["lesson_count"]),
        }
    except StoreUnavailable as exc:
        raise _unavailable() from exc


def _email_certificate(user: Any, course: dict[str, Any], cert: dict[str, Any]) -> None:
    """Email the certificate once (idempotent by certificate code)."""
    try:
        from app.application.services.email.sender import send_background

        email = str(getattr(user, "email", "") or "")
        if "@" not in email:
            return
        send_background(
            "learning_certificate",
            email,
            {
                "name": str(getattr(user, "display_name", "") or ""),
                "course": course.get("title"),
                "code": cert.get("code"),
                "issued_at": cert.get("issued_at"),
                "certificate_url": f"https://www.quantforg.com/certificates/{cert.get('code')}",
            },
            user_id=str(user.id),
            idempotency_key=f"certificate:{cert.get('code')}",
        )
    except Exception:  # noqa: S110 - email must never block the certificate
        pass


@router.get("/{slug}/certificate")
async def certificate(slug: str, user: CurrentUser) -> dict[str, Any]:
    store = _store()
    try:
        course = await store.course_by_slug(slug, published_only=True)
        if course is None:
            raise HTTPException(status_code=404, detail="Course not found")
        done = await store.completed(str(user.id), course["id"])
        if course["lesson_count"] < 1 or len(done) < course["lesson_count"]:
            raise HTTPException(
                status_code=409, detail="Finish every lesson to get the certificate"
            )
        cert = await store.issue_certificate(
            str(user.id),
            course["id"],
            (user.display_name or "QuantForg learner").strip()[:120],
            new_certificate_code(),
        )
        _email_certificate(user, course, cert)
        return {
            "name": cert["name"],
            "course_title": course["title"],
            "course_slug": course["slug"],
            "level": course["level"],
            "lesson_count": course["lesson_count"],
            "completed_at": await store.last_completed_at(str(user.id), course["id"]),
            "code": cert["code"],
            "issued_at": cert["issued_at"],
        }
    except StoreUnavailable as exc:
        raise _unavailable() from exc
