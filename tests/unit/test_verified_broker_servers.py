from __future__ import annotations

import pytest

from app.application.services import verified_broker_servers as vbs
from app.domain.broker_connectivity import mt5_server_catalogue as cat

pytestmark = [pytest.mark.unit]


def test_canonical_server_name_fixes_case_and_spaces() -> None:
    assert cat.canonical_server_name("exness", "exness-mt5real10") == "Exness-MT5Real10"
    assert cat.canonical_server_name("xm", "XMGlobal-MT5   20") == "XMGlobal-MT5 20"
    assert cat.canonical_server_name("deriv", "  NewServer-Live9 ") == "NewServer-Live9"


def test_proven_servers_become_verified(monkeypatch: pytest.MonkeyPatch) -> None:
    rows = {
        "tickmill": [
            {
                "name": "Tickmill-Live2",
                "environment": "live",
                "logins": 3,
                "verified_at": "2026-12-30T00:00:00+00:00",
            }
        ]
    }
    monkeypatch.setattr(vbs, "_all", lambda: rows)
    servers = cat.verified_servers_for_broker("tickmill")
    assert any(s["name"] == "Tickmill-Live2" and s["confirmed"] for s in servers)
    row = next(r for r in cat.broker_registry_rows() if r["slug"] == "tickmill")
    assert row["connection_status"] == "live_verified" and row["connectable"] is True


def test_server_key() -> None:
    assert vbs.server_key("XMGlobal-MT5 20") == vbs.server_key("xmglobal-mt520")
