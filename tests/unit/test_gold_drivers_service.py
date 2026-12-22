"""Gold drivers: CFTC positioning, US yields, dollar."""

from __future__ import annotations

from types import SimpleNamespace

from app.application.services import gold_drivers_service as gd

COT_ROW = {
    "report_date_as_yyyy_mm_dd": "2026-12-16T00:00:00.000",
    "open_interest_all": "365321",
    "m_money_positions_long_all": "131231",
    "m_money_positions_short_all": "24321",
    "change_in_m_money_long_all": "-771",
    "change_in_m_money_short_all": "-52",
    "swap_positions_long_all": "21714",
    "swap__positions_short_all": "211937",
}

REAL_CSV = (
    'Date,"5 YR","7 YR","10 YR","20 YR","30 YR"\n'
    "12/21/2026,2.73,2.79,2.87,3.11,3.26\n"
    "12/18/2026,2.69,2.76,2.84,3.08,3.22\n"
    "12/17/2026,2.70,2.77,2.85,3.09,3.23\n"
    "12/16/2026,2.71,2.78,2.86,3.10,3.24\n"
    "12/15/2026,2.72,2.79,2.88,3.12,3.25\n"
    "12/14/2026,2.74,2.80,2.95,3.13,3.27\n"
)


def test_cot_summary_and_rank():
    older = [
        {
            **COT_ROW,
            "m_money_positions_long_all": str(60000 + 3000 * i),
            "m_money_positions_short_all": "24321",
        }
        for i in range(20)
    ]
    out = gd.summarize_cot([COT_ROW, *older])
    assert out["managed_money_net"] == 106910
    assert out["managed_money_net_change_week"] == -719
    assert out["swap_dealers_net"] == 21714 - 211937
    assert out["managed_money_net_rank_52w_pct"] == 100
    assert out["positioning"].startswith("crowded long")
    assert out["report_date"] == "2026-12-16"


def test_yields_latest_and_changes():
    out = gd.summarize_yields(REAL_CSV, "10 YR")
    assert out["value"] == 2.87 and out["date"] == "12/21/2026"
    assert out["change_1d"] == 0.03 and out["change_5d"] == -0.08
    assert gd.summarize_yields(REAL_CSV, "10 Yr")["available"] is False


def test_usd_gauge_inverts_eurusd():
    out = gd.summarize_usd([1.10, 1.10, 1.10, 1.10, 1.10, 1.12, 1.089])
    assert out["usd_change_pct_1d"] > 0  # EURUSD fell -> dollar up
    assert gd.summarize_usd([1.1])["available"] is False


def test_service_snapshot_and_read():
    def fake_get(url, params):
        if "cftc" in url:
            return SimpleNamespace(json=lambda: [COT_ROW], text="")
        return SimpleNamespace(
            json=lambda: None,
            text=(
                REAL_CSV.replace("10 YR", "10 Yr")
                if params and params.get("type") == "daily_treasury_yield_curve"
                else REAL_CSV
            ),
        )

    svc = gd.GoldDriversService(
        http_get=fake_get, twelve_closes=lambda: [1.10] * 5 + [1.12, 1.10]
    )
    snap = svc.snapshot()
    assert snap["cot"]["available"] and snap["us_real_yield_10y"]["value"] == 2.87
    assert snap["us_nominal_yield_10y"]["available"]
    assert any("real yield fell" in line for line in snap["read"])
    assert any("Hedge funds cut 719" in line for line in snap["read"])


def test_failed_source_is_unavailable_not_raised():
    def boom(url, params):
        raise RuntimeError("down")

    snap = gd.GoldDriversService(http_get=boom, twelve_closes=lambda: []).snapshot()
    assert snap["cot"] == {"available": False}
    assert snap["usd"]["available"] is False
