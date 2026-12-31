import json
from uuid import uuid4

import pytest

from app.application.services import admin_management as am, user_contact

ACTOR = am.Actor(user_id=uuid4(), email="owner@example.invalid")


def _db(target_role="trader"):
    calls: list = []
    uid = uuid4()

    def fetch(sql, *args):
        if "FROM public.users WHERE id" in sql:
            return [
                {
                    "id": uid,
                    "email": "c@x.io",
                    "display_name": "",
                    "role": target_role,
                    "status": "active",
                }
            ]
        return []

    def tx(stmts):
        calls.extend(stmts)

    return uid, (fetch, None, tx), calls


def test_grant_plan_writes_licence_and_audit():
    uid, db, calls = _db()
    out = am.grant_plan(
        uid, tier="professional", days=30, reason="partner", actor=ACTOR, db=db
    )
    assert out["granted"] and out["tier"] == "professional"
    sqls = " ".join(s for s, _ in calls)
    assert "expired" in sqls and "INSERT INTO public.licenses" in sqls
    assert "audit_logs" in sqls
    # The transaction helper rejects a statement that changes no row, so a
    # bare UPDATE (0 rows for a customer with no plan) must not run alone.
    assert not any(sql.lstrip().upper().startswith("UPDATE") for sql, _ in calls)
    insert = next(p for s, p in calls if "INSERT INTO public.licenses" in s)
    assert insert[1] == "professional" and insert[2] == 30
    # Database constraints: licence status and audit action must be allowed.
    assert "superseded" not in sqls
    audit = next(p for s, p in calls if "audit_logs" in s)
    assert audit[0] in AUDIT_ACTIONS
    licence_statuses = {"pending", "active", "expired", "revoked", "suspended"}
    assert all(
        f"'{word}'" not in sqls
        for word in ("superseded", "cancelled", "ended")
        if word not in licence_statuses
    )


AUDIT_ACTIONS = {
    "create",
    "read",
    "update",
    "delete",
    "login",
    "logout",
    "activate",
    "deactivate",
    "suspend",
    "revoke",
    "submit",
    "cancel",
    "export",
    "system",
}


def test_revoke_plan_audit_action_allowed():
    uid, db, calls = _db()
    am.revoke_plan(uid, reason="ended", actor=ACTOR, db=db)
    audit = next(p for s, p in calls if "audit_logs" in s)
    assert audit[0] in AUDIT_ACTIONS


def test_grant_plan_rejects_bad_input_and_operators():
    uid, db, _ = _db()
    with pytest.raises(am.AdminActionError):
        am.grant_plan(uid, tier="gold", days=30, reason="x y z", actor=ACTOR, db=db)
    with pytest.raises(am.AdminActionError):
        am.grant_plan(uid, tier="starter", days=0, reason="x y z", actor=ACTOR, db=db)
    uid2, db2, _ = _db("admin")
    with pytest.raises(am.AdminActionError):
        am.grant_plan(
            uid2, tier="starter", days=None, reason="ok ok", actor=ACTOR, db=db2
        )


def test_revoke_plan():
    uid, db, calls = _db()
    assert am.revoke_plan(uid, reason="ended", actor=ACTOR, db=db)["revoked"]
    assert any("revoked" in s for s, _ in calls)


def test_contact_clean():
    v = user_contact.clean(
        {"phone": "+250 788 000 000", "country_code": "rw", "city": "  Kigali "}
    )
    assert v["country_code"] == "RW" and v["city"] == "Kigali" and v["region"] is None
    with pytest.raises(user_contact.ContactError):
        user_contact.clean({"country_code": "Rwanda"})
    with pytest.raises(user_contact.ContactError):
        user_contact.clean({"phone": "call me"})


def test_trading_accounts_from_snapshot():
    snap = {
        "account": {"server": "XMGlobal-MT5 2", "currency": "USD"},
        "positions": [
            {
                "ticket": 1,
                "symbol": "GOLD",
                "side": "sell",
                "volume": "0.01",
                "profit": "11.07",
            }
        ],
        "history_deals": [
            {
                "ticket": 2,
                "time": "2026-12-30T16:00:00+00:00",
                "deal_type": "entry_in",
                "profit": "0",
            },
            {
                "ticket": 3,
                "time": "2026-12-30T17:00:00+00:00",
                "deal_type": "entry_out",
                "profit": "5.5",
                "commission": "-0.1",
            },
        ],
    }

    def fetch(sql, *args):
        return [
            {
                "login": 169740464,
                "balance": "120",
                "equity": "137.59",
                "margin": "7",
                "free_margin": "130",
                "margin_level": "1946",
                "profit": "17.59",
                "leverage": 1000,
                "position_count": 1,
                "snapshot": json.dumps(snap),
                "synced_at": None,
            }
        ]

    acc = am._trading_accounts(fetch, uuid4())[0]
    assert acc["login_masked"] == "•••464" and acc["balance"] == 120.0
    assert acc["positions"][0]["profit"] == 11.07
    assert acc["deals"][0]["ticket"] == 3 and acc["realized_profit"] == 5.4
