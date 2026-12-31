# Trade management and profitability study (31 December 2026)

Scripts: `scripts/research/trade_management_2026_12_31/`. Data: HistData XAUUSD
1-minute bid bars, 2019-01 to 13 Nov 2026, aligned to the broker clock (checked
against the 08:30 New York release minute each year). Costs: $0.51 spread (XM
GOLD, measured on 30-31 Dec 2026) and $0.10 slippage per side. No commission or
swap. Exits are walked minute by minute; when a minute touches both stop and
target the stop is assumed. The real `TrendLiveExecutor.manage()` replayed on
the same prices gave the same result as the simulator on 120 of 120 trades
(classic plan) and 117 of 120 (structure plan).

## Result by timeframe, fixed 2R exit, max two positions, total R

| | 2019-22 | 2023-24 | 2025 | 2026 (to 13 Nov) |
| --- | --- | --- | --- | --- |
| H1 | -7 | +1 | +39 | +46 |
| M15 | -164 | -121 | +84 | +55 |
| M5 | -989 | -431 | +33 | +47 |

The edge exists in 2025-26 only. In 2019-24 H1 was flat and M15 and M5 lost,
even with the spread set to zero. The earlier 2-year study covered only the good period.

## Exits, 2025-26, same entries

| Exit | H1 | M15 | M5 | Whole robot (3 TF) | H1 + M15 |
| --- | --- | --- | --- | --- | --- |
| Current (breakeven 1R, lock 1.5R) | 90R | 79R | 3R | 61R, PF 1.06, DD 39R | 127R, PF 1.35, DD 19R |
| Fixed 2R | 85R | 138R | 79R | 111R, PF 1.11, DD 40R | 156R, PF 1.36, DD 23R |
| Structure trail, 4R, breakeven 2R | 117R | 162R | 80R | 140R, PF 1.17, DD 46R | 176R, PF 1.56, DD 24R |
| Fixed 4R | 148R | 204R | 215R | 177R, PF 1.21, DD 48R | 176R, PF 1.49, DD 30R |

- Early breakeven (0.5R-1R) costs M15 and M5 expectancy in 2025 (paired z about
  -3). It cuts losing streaks and is roughly neutral on H1.
- Partial close at 1R lowers expectancy on every timeframe; at 0.01 lot it is
  impossible anyway (broker minimum).
- ATR trails of 2-3 ATR with a 2R target lower M15 and M5.
- Chandelier (22, 3 ATR) and the opposite-channel reversal exit: no gain.
- Neighbouring structure settings (target 3-5R, buffer 0-0.5 ATR, start
  0.5-1.5R) give similar results, so the choice is not a single lucky point.
- A different rule for strong and weak trends was tested. The gain changes sign
  between timeframes, so no regime switch is used. The structure trail adapts
  by itself: its distance follows swings and ATR.
- None of these exits makes 2019-24 profitable.

## Entries

No spread, session, volatility, H1/H4 strength or daily-trend filter separated
good from bad trades in all periods, so none was added. Pullback, breakout
retest and range entries failed out of sample on 22 Dec 2026
(`QUANTFORG_2_0.md`) and stay off.

## Small account ($147, always 0.01 lot, gateway caps 15% / 20%)

70 start dates in 2025-26, six months each:

| | Median end | Lost half at some point |
| --- | --- | --- |
| H1+M15+M5, current exit | $31 | 80% |
| H1+M15+M5, structure | $38 | 73% |
| H1+M15, current exit | $86 | 46% |
| H1+M15, structure | $675 | 33% |

At $500: 11-24%. At $1,500: 0-3%.

## What was built

- `trend_following/exits.py`: true breakeven (commission, charged swap,
  slippage), confirmed swings, structure stop, broker distance check.
- `TrendLiveExecutor.manage()`: broker-confirmed stop moves, retry with pauses,
  owner alert after three failures, restore of a missing stop, trades with a
  lost reply taken back, one trade's error no longer stops the cycle, and
  management continues from memory during a database outage.
- `trend_position_state.py`: tables `trend_position_state`,
  `trend_position_events`, `trend_no_trade_reasons` (RLS on, no client access).
- `QF_TREND_STRUCTURE_EXIT` (Admin, default **off**) selects the structure plan
  for NEW trades. An open trade keeps the plan it was opened with. Customer
  accounts keep the 2R target because the robot does not trail their stops.
- Admin -> Control: "Trade management" card.

No risk limit, position size, trading hour, timeframe or saved setting changed.
