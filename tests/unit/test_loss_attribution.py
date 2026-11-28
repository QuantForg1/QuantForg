from __future__ import annotations

from app.application.services.loss_attribution import MIN_SAMPLE, attribute


def _row(pnl: str, spread: str = "0.30", hour: int = 9) -> dict:
    return {
        "status": "CLOSED",
        "side": "BUY",
        "pnl": pnl,
        "r_multiple": "1" if float(pnl) > 0 else "-1",
        "spread": spread,
        "entry_price": "2000",
        "stop_loss": "1998",
        "opened_at": f"2026-11-02T{hour:02d}:00:00+00:00",
        "closed_at": f"2026-11-02T{hour:02d}:05:00+00:00",
    }


def test_small_buckets_are_insufficient_and_large_ones_are_judged() -> None:
    rows = [_row("-1.0", "0.40") for _ in range(MIN_SAMPLE)] + [_row("1.0", "0.10")]
    out = attribute(rows)
    wide = out["by"]["spread"][">0.35"]
    assert wide["verdict"] == "negative" and wide["win_rate_pct"] == 0.0
    assert out["by"]["spread"]["<=0.20"]["verdict"] == "insufficient"
    assert out["by"]["hold"]["2-10 min"]["trades"] == MIN_SAMPLE + 1
    assert out["by"]["session"]["London 07-12"]["trades"] == MIN_SAMPLE + 1


def test_journal_excursion_tracking_buy_and_sell() -> None:
    from datetime import UTC, datetime
    from decimal import Decimal

    from app.application.services.operator_alerts import JournalEntry

    def entry(side: str) -> JournalEntry:
        return JournalEntry(
            ticket=1,
            symbol="XAUUSD",
            side=side,
            volume=Decimal("0.01"),
            entry_price=Decimal("2000"),
            stop_loss=Decimal("1998"),
            take_profit=Decimal("2004"),
            spread=None,
            planned_risk_usd=None,
            equity_at_open=None,
            opened_at=datetime.now(UTC),
        )

    buy = entry("BUY")
    assert buy.update_excursion(Decimal("2001.2")) is True
    buy.update_excursion(Decimal("1999.0"))
    assert (buy.mfe, buy.mae) == (Decimal("1.2"), Decimal("1.0"))
    sell = entry("SELL")
    sell.update_excursion(Decimal("1998.5"))
    sell.update_excursion(Decimal("2000.3"))
    assert (sell.mfe, sell.mae) == (Decimal("1.5"), Decimal("0.3"))
    assert buy.to_row()["mfe"] == "1.2"


def test_compare_periods_waits_for_enough_trades() -> None:
    from datetime import UTC, datetime

    from app.application.services.loss_attribution import compare_periods

    old = [_row("-1.0") for _ in range(MIN_SAMPLE)]
    new = [{**_row("1.0"), "opened_at": "2026-12-01T09:00:00+00:00"}]
    out = compare_periods(old + new, datetime(2026, 11, 28, tzinfo=UTC))
    assert out["before"]["verdict"] == "negative"
    assert out["after"]["verdict"] == "insufficient"
