"""Identity checks: whose result it is, what counts, and how often to try."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

import pytest

from app.application.services import identity_verification as iv
from app.presentation.routers import identity as router

pytestmark = [pytest.mark.unit]

USER, SESSION = uuid4(), uuid4()


def _row(**over: Any) -> dict[str, Any]:
    return {
        "session_id": SESSION,
        "user_id": USER,
        "status": "in_progress",
        "live": False,
        "country": "",
        "document_type": "",
        "reasons": [],
        "created_at": datetime.now(UTC),
        "checked_at": None,
        "decided_at": None,
        **over,
    }


class Didit:
    def __init__(self, **answer: Any) -> None:
        self.opened: list[dict[str, Any]] = []
        self.answer = {
            "session_id": str(SESSION),
            "vendor_data": str(USER),
            "environment": "live",
            "status": "Approved",
            "id_verifications": [
                {"age": 30, "issuing_state": "RWA", "document_type": "Identity Card"}
            ],
            **answer,
        }

    def open_session(self, **kwargs: Any) -> dict[str, Any]:
        self.opened.append(kwargs)
        return {"session_id": str(SESSION), "url": "https://verify.didit.me/s/x"}

    def decision(self, session_id: str) -> dict[str, Any]:
        assert UUID(session_id)
        return self.answer


class Store:
    """Stands in for the table: one row and the number of refused checks."""

    def __init__(self, row: dict[str, Any] | None = None, declined: int = 0) -> None:
        self.row, self.declined, self.saved = row, declined, 0

    def __call__(self, sql: str, *args: Any) -> list[dict[str, Any]]:
        if "count(*) AS n" in sql:
            return [{"n": self.declined}]
        if sql.startswith("UPDATE"):
            assert self.row is not None
            self.saved += 1
            self.row = {
                **self.row,
                "status": args[1],
                "live": args[2],
                "country": args[3],
                "document_type": args[4],
                "reasons": args[5],
            }
        if sql.startswith("INSERT"):
            self.row = _row(status="not_started")
        return [self.row] if self.row else []


@pytest.mark.parametrize(
    ("answer", "state"),
    [
        ({}, "approved"),
        ({"environment": "sandbox"}, "test_passed"),
        ({"environment": None}, "test_passed"),
        ({"sandbox_scenario": "approved"}, "test_passed"),
        ({"id_verifications": [{"age": 17}]}, "declined"),
        ({"status": "In Review"}, "in_review"),
        ({"status": "Declined"}, "declined"),
        ({"status": "Awaiting User"}, "in_progress"),
        ({"status": "Kyc Expired"}, "expired"),
        ({"status": "Something New"}, "in_progress"),
    ],
)
def test_only_a_live_approval_of_an_adult_counts(
    answer: dict[str, Any], state: str
) -> None:
    out = iv.overview(USER, provider=Didit(**answer), fetch=Store(_row()))
    assert out["state"] == state and out["verified"] is (state == "approved")
    assert out["under_age"] is (answer.get("id_verifications") == [{"age": 17}])


def test_another_persons_result_is_never_taken() -> None:
    for other in ({"vendor_data": str(uuid4())}, {"session_id": str(uuid4())}):
        store = Store(_row())
        assert iv.overview(USER, provider=Didit(**other), fetch=store)["state"] == (
            "in_progress"
        )
        assert store.saved == 0


def test_nothing_personal_is_kept() -> None:
    person = {
        "age": 30,
        "issuing_state": "RWA",
        "document_type": "Identity Card",
        "full_name": "Jane Doe",
        "document_number": "1199080012345678",
        "date_of_birth": "1996-01-01",
        "warnings": [{"risk": "POOR_IMAGE", "long_description": "Jane Doe"}],
    }
    seen: list[Any] = []
    store = Store(_row())

    def fetch(sql: str, *args: Any) -> list[dict[str, Any]]:
        seen.extend(args)
        return store(sql, *args)

    didit = Didit(status="Declined", id_verifications=[person])
    iv.overview(USER, provider=didit, fetch=fetch)
    assert "Jane" not in str(seen) and "1199" not in str(seen)
    assert "1996" not in str(seen) and ["POOR_IMAGE"] in seen


def _start(store: Store, didit: Didit | None, consent: bool = True) -> Any:
    return iv.start(
        USER,
        consent=consent,
        provider=didit,
        return_url="https://site.test/verification",
        fetch=store,
    )


def test_start_opens_the_page_for_this_user() -> None:
    didit, store = Didit(), Store()
    assert _start(store, didit) == {"url": "https://verify.didit.me/s/x"}
    assert didit.opened[0]["user_id"] == str(USER)
    assert store.row and store.row["status"] == "not_started"


@pytest.mark.parametrize(
    ("store", "didit", "consent", "code"),
    [
        (Store(), None, True, "NOT_READY"),
        (Store(), Didit(), False, "CONSENT"),
        (Store(_row(status="approved", live=True)), Didit(), True, "ALREADY_VERIFIED"),
        (Store(_row()), Didit(status="In Review"), True, "IN_REVIEW"),
        (Store(_row(status="declined", live=True), 3), Didit(), True, "TOO_MANY"),
    ],
)
def test_start_is_refused(
    store: Store, didit: Didit | None, consent: bool, code: str
) -> None:
    with pytest.raises(iv.IdentityError) as err:
        _start(store, didit, consent)
    assert err.value.code == code
    assert didit is None or not didit.opened


def test_notification_is_only_a_hint() -> None:
    store = Store(_row())
    lie = {"session_id": str(SESSION), "status": "Approved"}
    iv.handle_notification(lie, provider=Didit(status="Declined"), fetch=store)
    assert store.row and store.row["status"] == "declined"
    for bad in ({}, {"session_id": "x' OR 1"}):
        iv.handle_notification(bad, provider=Didit(), fetch=lambda *_a: pytest.fail())


def test_routes_need_a_login_and_the_desk_needs_an_admin() -> None:
    for route in router.router.routes:
        names = {d.call.__qualname__ for d in route.dependant.dependencies}  # type: ignore[attr-defined]
        path = route.path  # type: ignore[attr-defined]
        if path.endswith("/desk"):
            assert any(n.startswith("require_roles") for n in names)
        elif not path.endswith("/webhook"):
            assert "get_current_user" in names, path


def test_webhook_signature() -> None:
    import hashlib
    import hmac
    import json
    import time

    from app.domain.identity.didit import signed_by_didit

    now = str(int(time.time()))
    # Spaces, key order and 95.0 differ from the canonical form Didit signs.
    raw = '{"status": "Approved", "score": 95.0, "name": "Keza é", "a": [1.5]}'.encode()
    canonical = '{"a":[1.5],"name":"Keza é","score":95,"status":"Approved"}'.encode()

    def sign(body: bytes, key: bytes = b"s3cret") -> str:
        return hmac.new(key, body, hashlib.sha256).hexdigest()

    def check(raw_body: bytes = raw, **headers: str) -> bool:
        sent = {k.replace("_", "-"): v for k, v in headers.items()}
        return signed_by_didit(raw_body, {"x-timestamp": now, **sent}, "s3cret")

    good = sign(canonical)
    assert check(x_signature_v2=good)
    assert check(x_signature=sign(raw))
    assert check(x_signature_v2="old", x_signature_v2_previous=good)
    assert not check()
    assert not check(x_signature_v2=sign(canonical, b"other"))
    assert not check(json.dumps({"status": "Declined"}).encode(), x_signature_v2=good)
    assert not check(x_signature_v2=good, x_timestamp=str(int(now) - 900))
    assert not check(b"not json", x_signature=sign(b"not json"))


def test_open_checks_are_looked_up_without_a_webhook() -> None:
    store = Store(_row())
    iv.check_open(provider=Didit(), fetch=store)
    assert store.row and store.row["status"] == "approved"


def test_wallet_money_requests_need_a_verified_person(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import asyncio
    from types import SimpleNamespace

    from fastapi import HTTPException

    from app.presentation.routers import broker_wallet as wallet

    person: Any = SimpleNamespace(id=USER)

    def ask(store: Store) -> Any:
        monkeypatch.setattr(iv, "_db", lambda _f: store)
        return asyncio.run(wallet.verified_user(person))

    refused = (
        Store(),
        Store(_row()),
        Store(_row(status="declined")),
        Store(_row(status="approved", live=False)),
    )
    for store in refused:
        with pytest.raises(HTTPException) as err:
            ask(store)
        assert err.value.status_code == 403
        assert err.value.detail["code"] == "VERIFY_FIRST"  # type: ignore[index]
    assert ask(Store(_row(status="approved", live=True))) is person
