"""Identity verification of customers.

The customer shows a document and their face on Didit's own page. We keep the
result only. It is read from Didit's API each time: what the browser brings back
and what a notification says are never trusted, they only make us look again.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol
from uuid import UUID

from core.logging import get_logger

logger = get_logger(__name__)

Fetch = Callable[..., list[dict[str, Any]]]

RECHECK_SECONDS = 2
# Each finished check costs money, and endless tries help only a forger.
MAX_FINISHED = 3
WINDOW_DAYS = 30
MIN_AGE = 18
UNDER_AGE = "UNDER_18"

STATUSES = {
    "Not Started": "not_started",
    "In Progress": "in_progress",
    "Awaiting User": "in_progress",
    "Resubmitted": "in_progress",
    "In Review": "in_review",
    "Approved": "approved",
    "Declined": "declined",
    "Expired": "expired",
    "Abandoned": "expired",
    "Kyc Expired": "expired",
}
OPEN = ("not_started", "in_progress", "in_review")

_MESSAGES: dict[str, tuple[int, str]] = {
    "NOT_READY": (503, "Identity verification is not open yet."),
    "CONSENT": (422, "Please agree before you start."),
    "ALREADY_VERIFIED": (409, "Your identity is already verified."),
    "IN_REVIEW": (409, "Your documents are being reviewed. There is nothing to do."),
    "TOO_MANY": (429, "You have used all your tries for now. Please contact support."),
    "PROVIDER": (502, "We could not start the check. Please try again in a minute."),
}


class IdentityError(Exception):
    def __init__(self, code: str) -> None:
        self.code = code
        self.status, self.message = _MESSAGES.get(
            code, (503, "Verification is not available right now. Try again shortly.")
        )
        super().__init__(code)


class Provider(Protocol):
    def open_session(self, *, user_id: str, return_url: str) -> dict[str, Any]: ...

    def decision(self, session_id: str) -> dict[str, Any]: ...


def _db(fetch: Fetch | None) -> Fetch:
    if fetch is not None:
        return fetch
    from app.infrastructure.persistence.direct_postgres import fetch as direct

    return direct


def _call(fetch: Fetch | None, sql: str, *args: Any) -> list[dict[str, Any]]:
    try:
        return _db(fetch)(sql, *args)
    except Exception as exc:
        logger.warning("identity_store_failed", error_type=type(exc).__name__)
        raise IdentityError("UNAVAILABLE") from exc


def _state(row: dict[str, Any] | None) -> str:
    """What the customer sees. A sandbox pass is a test, never a verification."""
    if row is None:
        return "none"
    if row["status"] == "approved" and not row["live"]:
        return "test_passed"
    return str(row["status"])


def _iso(value: Any) -> str | None:
    return value.isoformat() if value else None


def _latest(fetch: Fetch | None, user_id: UUID) -> dict[str, Any] | None:
    # A verified result stays in front of later, unfinished tries.
    rows = _call(
        fetch,
        "SELECT * FROM public.identity_verifications WHERE user_id = $1::uuid "
        "ORDER BY (status = 'approved' AND live) DESC, created_at DESC LIMIT 1",
        str(user_id),
    )
    return rows[0] if rows else None


def is_verified(user_id: UUID, *, fetch: Fetch | None = None) -> bool:
    """The saved result. Money requests ask this, whatever the page showed."""
    return _state(_latest(fetch, user_id)) == "approved"


def _finished(fetch: Fetch | None, user_id: UUID) -> int:
    rows = _call(
        fetch,
        "SELECT count(*) AS n FROM public.identity_verifications "
        "WHERE user_id = $1::uuid AND live AND status = 'declined' "
        "AND created_at > now() - make_interval(days => $2::int)",
        str(user_id),
        WINDOW_DAYS,
    )
    return int(rows[0]["n"]) if rows else 0


def _list(value: Any) -> list[dict[str, Any]]:
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


def refresh(
    row: dict[str, Any], provider: Provider, fetch: Fetch | None = None
) -> dict[str, Any]:
    """Read the result from Didit and record it."""
    session_id = str(row["session_id"])
    try:
        answer = provider.decision(session_id)
    except RuntimeError:
        return row  # the next look tries again
    if str(answer.get("session_id") or "") != session_id or str(
        answer.get("vendor_data") or ""
    ) != str(row["user_id"]):
        logger.error("identity_session_mismatch", session_id=session_id)
        return row
    status = STATUSES.get(str(answer.get("status") or ""))
    if status is None:
        logger.warning("identity_unknown_status", session_id=session_id)
        return row
    checks = _list(answer.get("id_verifications"))
    document = checks[0] if checks else {}
    reasons = [
        str(w.get("risk"))[:60]
        for group in answer.values()
        for check in _list(group)
        for w in _list(check.get("warnings"))
        if w.get("risk")
    ]
    age = document.get("age")
    if status == "approved" and isinstance(age, int) and age < MIN_AGE:
        status, reasons = "declined", [UNDER_AGE]
    saved = _call(
        fetch,
        "UPDATE public.identity_verifications SET status = $2, live = $3::boolean, "
        "country = $4, document_type = $5, reasons = $6::text[], checked_at = now(), "
        "decided_at = CASE WHEN $2 IN ('approved', 'declined') "
        "THEN coalesce(decided_at, now()) END "
        "WHERE session_id = $1::uuid RETURNING *",
        session_id,
        status,
        answer.get("environment") == "live" and not answer.get("sandbox_scenario"),
        str(document.get("issuing_state") or "")[:3],
        str(document.get("document_type") or "")[:40],
        list(dict.fromkeys(reasons))[:8] if status != "approved" else [],
    )
    if saved and saved[0]["status"] != row["status"]:
        logger.info("identity_status", session_id=session_id, status=status)
    return saved[0] if saved else row


def _due(row: dict[str, Any], seconds: int) -> bool:
    checked = row.get("checked_at")
    return not checked or bool(
        datetime.now(UTC) - checked >= timedelta(seconds=seconds)
    )


def overview(
    user_id: UUID, *, provider: Provider | None, fetch: Fetch | None = None
) -> dict[str, Any]:
    row = _latest(fetch, user_id)
    if row and provider and row["status"] in OPEN and _due(row, RECHECK_SECONDS):
        row = refresh(row, provider, fetch)
    state = _state(row)
    tries = max(0, MAX_FINISHED - _finished(fetch, user_id))
    return {
        "ready": provider is not None,
        "state": state,
        "verified": state == "approved",
        "under_age": bool(row and UNDER_AGE in (row.get("reasons") or [])),
        "tries_left": tries,
        "country": (row or {}).get("country") or "",
        "document_type": (row or {}).get("document_type") or "",
        "decided_at": _iso((row or {}).get("decided_at")),
    }


def start(
    user_id: UUID,
    *,
    consent: bool,
    provider: Provider | None,
    return_url: str,
    fetch: Fetch | None = None,
) -> dict[str, Any]:
    if provider is None:
        raise IdentityError("NOT_READY")
    if not consent:
        raise IdentityError("CONSENT")
    row = _latest(fetch, user_id)
    if row and row["status"] in OPEN:
        row = refresh(row, provider, fetch)
    state = _state(row)
    if state == "approved":
        raise IdentityError("ALREADY_VERIFIED")
    if state == "in_review":
        raise IdentityError("IN_REVIEW")
    if _finished(fetch, user_id) >= MAX_FINISHED:
        raise IdentityError("TOO_MANY")
    try:
        # Didit gives the same session back while it is unfinished.
        session = provider.open_session(user_id=str(user_id), return_url=return_url)
        session_id = str(UUID(str(session.get("session_id") or "")))
        url = str(session.get("url") or "")
        if not url.startswith("https://"):
            raise RuntimeError("no link")
    except (RuntimeError, ValueError) as exc:
        logger.warning("identity_start_failed", error=str(exc)[:120])
        raise IdentityError("PROVIDER") from exc
    _call(
        fetch,
        "INSERT INTO public.identity_verifications (session_id, user_id) "
        "VALUES ($1::uuid, $2::uuid) ON CONFLICT (session_id) DO NOTHING RETURNING *",
        session_id,
        str(user_id),
    )
    return {"url": url}


def handle_notification(
    payload: dict[str, Any], *, provider: Provider, fetch: Fetch | None = None
) -> None:
    """Only a hint; also reopens a finished result, e.g. after a manual review."""
    try:
        session_id = str(UUID(str(payload.get("session_id") or "")))
    except ValueError:
        return
    rows = _call(
        fetch,
        "SELECT * FROM public.identity_verifications WHERE session_id = $1::uuid",
        session_id,
    )
    if rows and _due(rows[0], 2):
        refresh(rows[0], provider, fetch)


def check_open(*, provider: Provider, fetch: Fetch | None = None) -> None:
    """Results whose notification never came, and customers who left the page."""
    rows = _call(
        fetch,
        "SELECT * FROM public.identity_verifications "
        "WHERE status IN ('not_started', 'in_progress', 'in_review') "
        "AND created_at > now() - interval '30 days' "
        "AND (checked_at IS NULL OR checked_at < now() - interval '2 minutes') "
        "ORDER BY checked_at NULLS FIRST LIMIT 5",
    )
    for row in rows:
        refresh(row, provider, fetch)


def desk(*, provider: Provider | None, fetch: Fetch | None = None) -> dict[str, Any]:
    rows = _call(
        fetch,
        "SELECT v.*, u.email FROM public.identity_verifications v "
        "LEFT JOIN public.users u ON u.id = v.user_id "
        "ORDER BY (v.status = 'in_review') DESC, v.created_at DESC LIMIT 200",
    )
    counts = _call(
        fetch,
        "SELECT count(DISTINCT user_id) FILTER (WHERE status = 'approved' AND live) "
        "AS verified, count(*) FILTER (WHERE status = 'in_review') AS in_review, "
        "count(*) FILTER (WHERE status = 'declined' AND live) AS declined "
        "FROM public.identity_verifications",
    )
    return {
        "ready": provider is not None,
        "counts": {k: int(v or 0) for k, v in counts[0].items()} if counts else {},
        "rows": [
            {
                "session_id": str(r["session_id"]),
                "email": r.get("email") or "",
                "state": _state(r),
                "country": r["country"],
                "document_type": r["document_type"],
                "reasons": list(r["reasons"] or []),
                "created_at": _iso(r["created_at"]),
                "decided_at": _iso(r["decided_at"]),
            }
            for r in rows
        ],
    }
