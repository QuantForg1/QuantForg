# QuantForg 2.0 — live trend strategy (owner decision 2026-12-18)

The owner approved replacing the M1 scalping entries with a trend-following
strategy, live, with capital-first risk. Study and plan:
https://claude.ai/artifact/J7y8dBdqVfMnpLED5XcDP4

## Switches (Railway)

| Variable | Value | Effect |
| --- | --- | --- |
| `QF_LIVE_STRATEGY` | `trend` | Starts the trend executor; the legacy scalping orchestrator does not start and cannot submit entries |
| `QF_DEFAULT_RISK_PCT` | `1.0` | Risk per trade (default profile) |
| `QF_DEFAULT_AGGREGATE_RISK_PCT` | `2.0` | Open-book risk |
| `QF_DEFAULT_DAILY_LOSS_PCT` | `3.0` | Daily stop (UTC) |
| `QF_DEFAULT_MAX_POSITIONS` | `2` | Concurrent positions |
| `QF_DEFAULT_MAX_LOT` | `0.03` | Lot ceiling |
| `QF_DEFAULT_MAX_SPREAD` | `0.80` | Spread cap |
| `QF_DRAWDOWN_THROTTLE_PCT` | `10` (default) | Risk halves at -10% from peak |

Live orders still need the owner's Live Trading switch (Admin -> Control) and a
connected gateway. A user's saved risk profile overrides the defaults.

## Rules (pre-registered, `app/domain/institutional_trading/trend_following/engine.py`)

- Trend: EMA(50) vs EMA(200); on H1 they must be >= 1 x ATR apart
  (trend-strength filter, PF 1.60 -> 1.77 in the follow-up study). Entry: a closed bar's close beyond the previous
  20-bar high (long) / low (short).
- M15 entries need the closed-H1 EMA50/200 regime to agree (PF 1.14 -> 1.23,
  R +0.10 -> +0.16, max DD 34.5% -> 26.7% in the study).
- Stop 2 x ATR(14) of the timeframe, target 2R. Net RR after spread >= policy floor.
- Timeframe: H1 when one minimum lot fits the per-trade budget at H1 stops,
  otherwise M15.
- Breakeven: H1 only, stop to entry + spread at +1R. M15: 24h time stop, no
  breakeven (it halved M15 expectancy in the study).
- No entry within 30 min of NFP/CPI/FOMC/rates/GDP/PCE when a calendar feed is
  configured; no chasing a breakout more than 0.5 x stop past the signal close.
- Strategy Health: PAUSE (no new entries) when the last 50 closed trades have
  PF < 1.0 or a drawdown > 15% at 1% risk.

## Backtest (XAUUSD 2024-11 .. 2026-11, bar data, costs included)

| Variant | Trades | PF | R / trade | Max DD |
| --- | --- | --- | --- | --- |
| H1 base | 529 | 1.42 | +0.25 | 23.5% |
| H1 breakeven @1R | 540 | 1.60 | +0.24 | 20.0% |
| M15 base | 1,991 | 1.14 | +0.10 | 34.5% |
| M15 breakeven @1R | 2,082 | 1.08 | +0.06 | 36.9% |
| Legacy M1 proxy | 599 | 0.59 | -0.21 | - |

Skipping 21:00-24:00 UTC did not improve results robustly and is not applied.
Scripts: `scripts/research/xauusd_trend_backtest.py`,
`scripts/research/xauusd_trend_sessions_breakeven.py`. Bar data, not ticks:
live results will differ.

## Monitoring

- Admin -> Control: "Trend strategy (live)" card (status, last cycle reason,
  health, recent trades).
- Telegram (private operator chat, send-only): trade opened/closed, gateway
  offline, daily stop, daily summary — runs in trend mode even when other
  background loops are paused.

`GET /api/v1/ite/reliability/trend-strategy` (operator): health, last cycle
diagnostics and the journal (`public.trend_live_trades`).

## Signals page (trend mode)

`GET /api/v1/signals` returns the trend strategy's current XAUUSD setup
(`app/application/services/trend_signal_feed.py`): same rules as the executor,
bars from Twelve Data so the page works while the trading PC is offline.
About 120 Twelve Data calls a day (one per closed M15 bar and per closed hour).

## Trading PC setup (owner's PC)

Run once as Administrator: `deploy/mt5_gateway/setup_trading_pc.ps1`. It keeps
the PC awake on mains power, blocks automatic Windows Update reboots while
signed in, pulls main and registers the MT5 terminal, gateway, watchdog and
cloudflared tasks/services (via `deploy_production_vps.ps1`).

## Studied and not applied (2026-12-20)

| Variant | Result |
| --- | --- |
| H1 trailing stop 3 x ATR after +1R, no target | R/trade +0.30 -> +0.43 but fewer trades; total 136R -> 122R |
| H1 trailing 3 x ATR + 4R target | total 134R, DD 19.5% (vs 17.5%) |
| M15 trailing 3 x ATR | DD 26.7% -> 33.3%, last half negative |

## Trading hours (2026-12-20)

`QF_TREND_TRADING_HOURS_UTC` (unset = all hours) limits when NEW entries open,
e.g. `7-12` or `0-12,17-21`; open positions are always managed. Study on the
live M15 rules: all hours 1,474 trades, PF 1.23, 237R, DD 26.7%; skipping
12-17 UTC 192R, DD 31.1%; skipping 12-17 and 21-23 UTC 198R, DD 28.4%;
London only (07-12 UTC) PF 1.36, 77R, DD 19.3%. Production keeps all hours.
