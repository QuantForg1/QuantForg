"""A customer's own contact details (phone, country, address).

Entered by the customer on their profile; read by the customer and by
owner/admin in the admin portal. Never shown publicly.
"""

from __future__ import annotations

import re
from typing import Any
from uuid import UUID

FIELDS = (
    "phone",
    "country_code",
    "region",
    "city",
    "address_line1",
    "address_line2",
    "postal_code",
)
_MAX = {"phone": 32, "country_code": 2, "postal_code": 16}
_PHONE = re.compile(r"^\+?[0-9 ()\-]{6,32}$")


class ContactError(ValueError):
    pass


def _db() -> tuple[Any, Any]:
    from app.infrastructure.persistence.direct_postgres import (
        direct_postgres_available,
        execute,
        fetch,
    )

    if not direct_postgres_available():
        raise RuntimeError("store_unavailable")
    return fetch, execute


def clean(values: dict[str, Any]) -> dict[str, str | None]:
    out: dict[str, str | None] = {}
    for f in FIELDS:
        raw = values.get(f)
        text = " ".join(str(raw).split()) if raw is not None else ""
        if f == "country_code" and len(text) > 2:
            raise ContactError("Country must be a 2-letter code, e.g. RW.")
        text = text[: _MAX.get(f, 160)]
        out[f] = text or None
    if out["country_code"]:
        code = out["country_code"].upper()
        if not re.fullmatch(r"[A-Z]{2}", code):
            raise ContactError("Country must be a 2-letter code, e.g. RW.")
        out["country_code"] = code
    if out["phone"] and not _PHONE.fullmatch(out["phone"]):
        raise ContactError("Phone may contain digits, spaces, +, ( ) and - only.")
    return out


def get(user_id: UUID | str, *, fetch: Any | None = None) -> dict[str, Any]:
    if fetch is None:
        fetch = _db()[0]
    rows = fetch(
        "SELECT phone, country_code, region, city, address_line1, address_line2, "
        "postal_code, updated_at FROM public.user_contact_details "
        "WHERE user_id = $1::uuid",
        str(user_id),
    )
    if not rows:
        return dict.fromkeys(FIELDS) | {"updated_at": None}
    r: dict[str, Any] = dict(rows[0])
    upd: Any = r.get("updated_at")
    r["updated_at"] = upd.isoformat() if upd is not None else None
    return r


def save(user_id: UUID | str, values: dict[str, Any]) -> dict[str, Any]:
    fetch, execute = _db()
    v = clean(values)
    execute(
        """
        INSERT INTO public.user_contact_details
            (user_id, phone, country_code, region, city, address_line1,
             address_line2, postal_code, updated_at)
        VALUES ($1::uuid, $2, $3, $4, $5, $6, $7, $8, now())
        ON CONFLICT (user_id) DO UPDATE SET
            phone = EXCLUDED.phone, country_code = EXCLUDED.country_code,
            region = EXCLUDED.region, city = EXCLUDED.city,
            address_line1 = EXCLUDED.address_line1,
            address_line2 = EXCLUDED.address_line2,
            postal_code = EXCLUDED.postal_code, updated_at = now()
        """,
        str(user_id),
        *(v[f] for f in FIELDS),
    )
    return get(user_id, fetch=fetch)
