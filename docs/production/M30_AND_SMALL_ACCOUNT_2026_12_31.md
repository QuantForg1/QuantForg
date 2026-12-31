# M30 and the small account (31 December 2026)

Follow-up to `TRADE_MANAGEMENT_2026_12_31.md`; same data, costs and structure exit.
Script: `scripts/research/trade_management_2026_12_31/m30.py`.

## Why few trades open
- H1 + M15 gives about 28 trades a month. Half of the gaps between trades are longer
  than 7.5 hours, a quarter longer than 33 hours.
- One 0.01 lot at the normal 2 ATR stop costs $24-45 on H1 and about $16 on M15
  (Sep-Nov 2026). $147 allows $22 at the gateway's 15% cap, so all 42 H1 signals of the
  last 60 days were too big at that stop. The robot shortens the H1 stop to fit, but it
  used the profile's 20% and picked trades the gateway then refused.

## M30 (H4 trend must agree, same breakout, 24 h time stop), two positions at most

| | Trades | Total R | PF | Max DD |
| --- | --- | --- | --- | --- |
| 2025, H1+M15 | 350 | 110 | 1.65 | 19R |
| 2025, with M30 | 382 | 106 | 1.56 | 21R |
| 2026, H1+M15 | 268 | 67 | 1.45 | 24R |
| 2026, with M30 | 301 | 98 | 1.65 | 20R |
| 2019-24, H1+M15 | 1784 | -214 | 0.79 | 217R |
| 2019-24, with M30 | 2043 | -163 | 0.86 | 177R |

Doubled spread plus one minute delay: 2025 77R -> 73R, 2026 75R -> 101R. Weekly paired
bootstrap: +27R, 5-95% -16R to +69R, 16% chance that M30 makes it worse. M45 is similar,
M20 is worse. A small gain, not a new edge; 2019-24 still loses. Adding M5 raises trades
to 65 a month but total R falls and drawdown doubles.

## Changes
- `M30` can be chosen in `QF_TREND_EXTRA_TIMEFRAMES`.
- Budgets never exceed what the gateway accepts (`QF_TREND_GATEWAY_*`, 15% / 20%).
- A signal this account cannot afford no longer hides one on a smaller timeframe.
  Customers with a larger balance still receive it.
- No risk limit, lot size, spread limit or trading hour changed.
