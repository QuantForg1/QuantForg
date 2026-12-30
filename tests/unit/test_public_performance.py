from __future__ import annotations

from unittest.mock import patch

from app.application.services import public_performance as pp


def _row(pnl: str, r: str, when: str = "2099-01-01T10:00:00+00:00") -> dict:
    return {
        "symbol": "XAUUSD",
        "side": "BUY",
        "status": "CLOSED",
        "pnl": pnl,
        "r_multiple": r,
        "opened_at": when,
    }


def test_includes_wins_and_losses_and_hides_identifiers() -> None:
    rows = [_row("2.0", "1.5"), _row("-1.0", "-1"), _row("-1.0", "-1")]
    with patch.object(pp, "fetch_closed_rows", return_value=rows):
        out = pp.build_public_performance()
    assert out["available"] is True
    s = out["all_time"]
    assert (s["trades"], s["wins"], s["losses"]) == (3, 1, 2)
    assert s["win_rate_pct"] == 33.3
    assert s["profit_factor"] == 1.0
    assert all(
        set(t) == {"opened_at", "side", "result_r", "outcome"} for t in out["recent"]
    )


def test_unavailable_when_db_down() -> None:
    with patch.object(pp, "fetch_closed_rows", return_value=None):
        assert pp.build_public_performance() == {"available": False}


def test_equity_curve_is_cumulative_r_in_time_order() -> None:
    rows = [
        _row("1.0", "2.0", "2026-01-02T10:00:00+00:00"),
        _row("-1.0", "-1.0", "2026-01-01T10:00:00+00:00"),
    ]
    with patch.object(pp, "fetch_closed_rows", return_value=rows):
        out = pp.build_public_performance()
    assert [p["cum_r"] for p in out["equity_curve_r"]] == [-1.0, 1.0]
    assert out["rules"] is None or out["rules"]["martingale_or_grid"] is False


def test_gold_symbol_is_counted_and_labelled_demo() -> None:
    rows = [{**_row("19.08", "2.0"), "symbol": "GOLD", "account_mode": "demo"}]
    with patch.object(pp, "fetch_closed_rows", return_value=rows):
        out = pp.build_public_performance()
    assert out["account"] == "demo"
    assert out["all_time"]["trades"] == 1
    assert out["records"]["demo"]["all_time"]["net_pnl_usd"] == 19.08
    assert out["records"]["real"]["all_time"]["trades"] == 0


def test_demo_results_are_never_mixed_into_real_results() -> None:
    rows = [
        {**_row("50", "3.0"), "account_mode": "demo"},
        {**_row("-1", "-1"), "account_mode": "real"},
        _row("9", "2"),  # account type never recorded
    ]
    with patch.object(pp, "fetch_closed_rows", return_value=rows):
        out = pp.build_public_performance()
    assert out["account"] == "real"
    assert (out["all_time"]["trades"], out["all_time"]["losses"]) == (1, 1)
    assert out["records"]["demo"]["all_time"]["trades"] == 2
