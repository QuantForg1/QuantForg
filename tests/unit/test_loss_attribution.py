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
