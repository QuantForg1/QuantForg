# ruff: noqa: E501
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from app.application.services import (
    mt5_statement as ms,
    prop_companion as pc,
    qf_connect as qc,
)

NOW = datetime(2026, 12, 4, 12, 0, tzinfo=UTC)

MT5_HTML = """<html><body><table>
<tr><th colspan="3">Account:</th><th colspan="10"><b>51234567 (USD, MetaQuotes-Demo, demo, Hedge)</b></th></tr>
<tr><th colspan="13"><div><b>Positions</b></div></th></tr>
<tr><td>Time</td><td>Position</td><td>Symbol</td><td>Type</td><td>Volume</td><td>Price</td><td>S / L</td><td>T / P</td><td>Time</td><td>Price</td><td>Commission</td><td>Swap</td><td>Profit</td></tr>
<tr><td>2026.12.01 09:15:01</td><td>1001</td><td>XAUUSD</td><td>buy</td><td class="hidden" colspan="8"></td><td>0.10</td><td>4 000.00</td><td>3 990.00</td><td>4 020.00</td><td>2026.12.01 11:02:33</td><td>4 015.50</td><td>-0.70</td><td>0.00</td><td>155.00</td></tr>
<tr><td>2026.12.02 14:00:00</td><td>1002</td><td>EURUSD</td><td>sell</td><td>1.00</td><td>1.10500</td><td></td><td></td><td>2026.12.02 16:30:00</td><td>1.10700</td><td>-7.00</td><td>-1.20</td><td>-200.00</td></tr>
<tr><td>2026.12.03 10:00:00</td><td>1003</td><td>XAUUSD</td><td>balance</td><td>1</td><td>1</td><td></td><td></td><td>2026.12.03 10:00:00</td><td>1</td><td>0</td><td>0</td><td>100</td></tr>
<tr><th colspan="13"><div><b>Orders</b></div></th></tr>
<tr><td>2026.12.01 09:15:01</td><td>1001</td><td>XAUUSD</td><td>buy</td><td>0.10</td><td>4000</td><td></td><td></td><td>2026.12.01 09:15:01</td><td>filled</td><td></td></tr>
</table></body></html>"""


@pytest.fixture(autouse=True)
def _reset(monkeypatch: pytest.MonkeyPatch) -> None:
    qc.reset_for_tests()
    pc.reset_for_tests()
    monkeypatch.setattr(pc, "_deliver", lambda *_a: None)


def test_parse_mt5_html_utf16_positions_only() -> None:
    res = ms.parse_statement(MT5_HTML.encode("utf-16"), "ReportHistory-51234567.html")
    assert res.fmt == "mt5-html"
    assert [t.ticket for t in res.trades] == ["1001", "1002"]
    gold, eur = res.trades
    assert gold.side == "buy" and gold.volume == 0.10 and gold.open_price == 4000.0
    assert gold.sl == 3990.0 and gold.tp == 4020.0 and gold.close_price == 4015.5
    assert gold.profit == 155.0 and gold.commission == -0.70 and gold.net == 154.3
    assert eur.sl is None and eur.profit == -200.0 and eur.swap == -1.2
    assert res.skipped == 1  # the "balance" row
    assert res.currency == "USD"


def test_parse_csv_and_errors() -> None:
    csv_text = (
        "Ticket,Symbol,Type,Lots,Open Time,Open Price,Close Time,Close Price,Profit\n"
        "7,XAUUSD,Buy,0.02,2026-12-01 10:00,4000,2026-12-01 12:00,4010,20\n"
        "8,XAUUSD,???,0.02,2026-12-01 10:00,4000,2026-12-01 12:00,4010,20\n"
    )
    res = ms.parse_statement(csv_text.encode(), "trades.csv")
    assert len(res.trades) == 1 and res.skipped == 1 and res.trades[0].side == "buy"
    with pytest.raises(ms.StatementError):
        ms.parse_statement(b"a,b\n1,2\n", "x.csv")
    with pytest.raises(ms.StatementError):
        ms.parse_statement(b"", "x.csv")


def test_import_creates_account_and_dedupes() -> None:
    r1 = qc.import_statement("u1", MT5_HTML.encode("utf-8"), "r.html")
    assert r1["added"] == 2 and r1["duplicates"] == 0
    r2 = qc.import_statement(
        "u1", MT5_HTML.encode("utf-8"), "r.html", account_id=r1["account_id"]
    )
    assert r2["added"] == 0 and r2["duplicates"] == 2
    trades = qc.list_trades("u1", days=10_000)
    assert len(trades) == 2
    s = qc.stats(trades)
    assert s["trades"] == 2 and s["win_rate"] == 50.0
    assert s["net"] == round(154.3 - 208.2, 2)
    assert qc.list_trades("someone-else", days=10_000) == []


def ea_payload(
    balance: float,
    equity: float,
    day_start: float,
    trades: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "ea_version": "1.00",
        "account": {
            "login": "51234567",
            "server": "Broker-Demo",
            "company": "Broker Ltd",
            "currency": "USD",
            "trade_mode": "demo",
            "balance": balance,
            "equity": equity,
            "margin": 10.0,
            "profit": equity - balance,
            "day_start_balance": day_start,
        },
        "positions": [
            {
                "ticket": "9",
                "symbol": "xauusd",
                "side": "buy",
                "volume": 0.1,
                "open_price": 4000,
                "sl": 3990,
                "tp": 4020,
                "profit": -5,
                "open_time": "2026.12.04 11:00:00",
            }
        ],
        "trades": trades or [],
    }


def test_ea_sync_key_auth_state_and_trades() -> None:
    created = qc.create_account("u1", "FTMO 100k")
    key = created["key"]
    assert key.startswith("qfc_")
    with pytest.raises(PermissionError):
        qc.sync("qfc_wrong", ea_payload(1, 1, 1))
    trade = {
        "ticket": "55",
        "symbol": "XAUUSD",
        "side": "sell",
        "volume": 0.5,
        "open_time": "2026.12.04 09:00:00",
        "open_price": 4010,
        "close_time": "2026.12.04 10:00:00",
        "close_price": 4000,
        "sl": 4020,
        "tp": 3990,
        "commission": -3.5,
        "swap": 0,
        "profit": 500,
    }
    out = qc.sync(key, ea_payload(100500, 100495, 100000, [trade]), now=NOW)
    assert out["ok"] and out["added"] == 1
    acc = qc.list_accounts("u1")[0]
    assert (
        acc["trade_mode"] == "demo"
        and acc["equity"] == 100495
        and acc["positions"][0]["symbol"] == "XAUUSD"
    )
    assert acc["online"] is False  # NOW is in the past relative to the real clock
    # Same trade again is not duplicated; snapshot throttled to one per 5 minutes.
    qc.sync(
        key, ea_payload(100500, 100490, 100000, [trade]), now=NOW + timedelta(minutes=1)
    )
    assert len(qc.list_trades("u1", days=10_000)) == 1
    assert len(qc.snapshots(acc["id"], since=NOW - timedelta(days=1))) == 1
    # Rotating the key revokes the old one.
    new_key = qc.rotate_key("u1", acc["id"])
    with pytest.raises(PermissionError):
        qc.sync(key, ea_payload(1, 1, 1))
    assert qc.sync(
        new_key, ea_payload(100500, 100500, 100000), now=NOW + timedelta(minutes=10)
    )["ok"]


def test_ea_sync_requires_balance() -> None:
    key = qc.create_account("u1", "x")["key"]
    bad = ea_payload(1, 1, 1)
    bad["account"].pop("equity")
    with pytest.raises(qc.ConnectError):
        qc.sync(key, bad)


def test_trade_notes_and_delete() -> None:
    r = qc.import_statement("u1", MT5_HTML.encode(), "r.html")
    t = qc.list_trades("u1", days=10_000)[0]
    qc.update_trade(
        "u1", t["id"], note="Chased the move", tags=["FOMO", "fomo", "late entry"]
    )
    t2 = next(x for x in qc.list_trades("u1", days=10_000) if x["id"] == t["id"])
    assert t2["note"] == "Chased the move" and t2["tags"] == ["fomo", "late entry"]
    qc.delete_account("u1", r["account_id"])
    assert qc.list_trades("u1", days=10_000) == [] and qc.list_accounts("u1") == []


def test_prop_evaluate_static_and_trailing() -> None:
    ch = {
        "size": 100000,
        "target_pct": 10,
        "daily_loss_pct": 5,
        "max_loss_pct": 10,
        "drawdown": "static",
        "min_days": 4,
        "start_date": "2026-12-01",
    }
    acc = {"balance": 102000.0, "equity": 99000.0, "day_start_balance": 102000.0}
    st = pc.evaluate(ch, acc, [])
    assert st["state"] == "active"
    assert (
        st["daily_used"] == 3000
        and st["daily_used_pct"] == 60.0
        and st["daily_room"] == 2000
    )
    assert st["max_floor"] == 90000 and st["max_room"] == 9000
    breach = pc.evaluate(
        ch, {"balance": 100000.0, "equity": 94900.0, "day_start_balance": 100000.0}, []
    )
    assert breach["state"] == "breached_daily"
    passed = pc.evaluate(
        ch,
        {"balance": 110500.0, "equity": 110500.0, "day_start_balance": 110000.0},
        [{"close_time": f"2026-12-0{d}T10:00:00+00:00"} for d in (1, 2, 3, 4)],
    )
    assert passed["state"] == "passed" and passed["trading_days"] == 4
    need = pc.evaluate(
        ch, {"balance": 110500.0, "equity": 110500.0, "day_start_balance": 110000.0}, []
    )
    assert need["state"] == "target_reached_need_days"
    trail = dict(ch, drawdown="trailing")
    st2 = pc.evaluate(
        trail,
        {"balance": 104000.0, "equity": 104000.0, "day_start_balance": 104000.0},
        [],
        peak_balance=104000.0,
    )
    assert st2["max_floor"] == 94000.0
    st3 = pc.evaluate(
        trail,
        {"balance": 130000.0, "equity": 130000.0, "day_start_balance": 130000.0},
        [],
        peak_balance=130000.0,
    )
    assert st3["max_floor"] == 100000.0  # trailing stops at the starting balance


def test_prop_alerts_once_per_threshold(monkeypatch: pytest.MonkeyPatch) -> None:
    sent: list[str] = []
    monkeypatch.setattr(pc, "_deliver", lambda _u, title, _b: sent.append(title))
    key = qc.create_account("u1", "Challenge")["key"]
    acc_id = qc.list_accounts("u1")[0]["id"]
    with pytest.raises(pc.PropError):
        pc.create_challenge(
            "u1",
            {
                "account_id": acc_id,
                "size": 100000,
                "target_pct": 10,
                "daily_loss_pct": 12,
                "max_loss_pct": 10,
                "min_days": 0,
            },
        )
    with pytest.raises(pc.PropError):
        pc.create_challenge(
            "u2",
            {
                "account_id": acc_id,
                "size": 100000,
                "target_pct": 10,
                "daily_loss_pct": 5,
                "max_loss_pct": 10,
                "min_days": 0,
            },
        )
    pc.create_challenge(
        "u1",
        {
            "account_id": acc_id,
            "name": "Phase 1",
            "size": 100000,
            "target_pct": 10,
            "daily_loss_pct": 5,
            "max_loss_pct": 10,
            "min_days": 0,
            "start_date": "2026-12-01",
        },
    )
    qc.sync(key, ea_payload(100000, 97000, 100000), now=NOW)  # 60% of daily
    qc.sync(
        key, ea_payload(100000, 96900, 100000), now=NOW + timedelta(seconds=30)
    )  # still 62%
    qc.sync(
        key, ea_payload(100000, 95900, 100000), now=NOW + timedelta(minutes=1)
    )  # 82%
    assert sent == [
        "Phase 1: Daily loss limit 50% used",
        "Phase 1: Daily loss limit 80% used",
    ]
    status = pc.status_for_user("u1")[0]
    assert status["status"]["daily_used_pct"] == 82.0
