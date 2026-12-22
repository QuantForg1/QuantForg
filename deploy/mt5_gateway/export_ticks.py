"""Export XAUUSD ticks from the MT5 terminal on the trading PC (read-only).

Run on the Windows PC where MT5 is logged in:
    python deploy\\mt5_gateway\\export_ticks.py --days 90 --out ticks_xauusd.csv
Writes time (UTC ISO), bid, ask. Places no orders and changes nothing.
Then upload the CSV for scripts/research/tick_replay.py.
"""

from __future__ import annotations

import argparse
import csv
from datetime import UTC, datetime, timedelta


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbol", default="XAUUSD")
    ap.add_argument("--days", type=int, default=90)
    ap.add_argument("--out", default="ticks_xauusd.csv")
    args = ap.parse_args()
    import MetaTrader5 as mt5  # type: ignore[import-not-found]

    if not mt5.initialize():
        raise SystemExit(f"MT5 initialize failed: {mt5.last_error()}")
    end = datetime.now(UTC)
    start = end - timedelta(days=args.days)
    rows = 0
    with open(args.out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["time", "bid", "ask"])
        day = start
        while day < end:  # one day at a time keeps memory small
            nxt = min(day + timedelta(days=1), end)
            ticks = mt5.copy_ticks_range(args.symbol, day, nxt, mt5.COPY_TICKS_INFO)
            for t in ticks if ticks is not None else []:
                ts = datetime.fromtimestamp(t["time_msc"] / 1000, tz=UTC).isoformat()
                w.writerow([ts, t["bid"], t["ask"]])
                rows += 1
            day = nxt
    mt5.shutdown()
    print(f"wrote {rows} ticks to {args.out}")


if __name__ == "__main__":
    main()
