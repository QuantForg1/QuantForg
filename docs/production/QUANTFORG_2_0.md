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

## Optional settings (off by default, 2026-12-22)

| Variable | Effect | Study result |
| --- | --- | --- |
| `QF_TREND_EXTRA_TIMEFRAMES=M15` (or `H1`, `M5`, comma-separated) | Extra signal timeframes besides the primary one, same position cap and risk budget; an extra H1 only when affordable | H1 + M15 together: +6% total R, higher drawdown |
| `...=M5` | M5 entries; need a strong H1 trend (>= 1 x ATR) and agreeing H1 and M15 regimes | 7 weeks of data: PF 0.98 -> 1.10 with the filters; not enough data to call an edge |
| `QF_TREND_TRAIL_ATR=3` | H1 stop trails price - 3 x ATR(H1) once +1R is reached (never moves back) | Higher R per trade, lower total profit (136R -> 93-122R) |

Partial close (50% at 1R or 2R) was also tested and lowered total profit on
M15 and H1 (114-133R vs 237R on M15), so it is not offered.

## H1 on smaller accounts (2026-12-22)

With H1 among the timeframes, an account that cannot afford one minimum lot at
a 2 x ATR stop uses the widest stop that fits the 1% budget: 1.5 x ATR (from
~$2,700) or 1.0 x ATR (from ~$1,800). Study (2 years, BE at 1R, 2R target):
2.0 x PF 1.73 / 136R / DD 17.4%; 1.5 x PF 1.54 / 127R / DD 23.5%; 1.0 x PF
1.38 / 107R / DD 18.7%. Timeframes are tried H1 first, then M15, then M5.

## Loss protection (2026-12-22, live)

- 3 closed losses in a row -> no new entries for 12 hours (count restarts
  after the pause).
- Strategy's cumulative R below its 30-trade moving average -> risk per trade
  halved (stacks with the -10% drawdown throttle).
- Study at 2% risk (M15 live rules, 2 years): 237R / max DD 46.9% ->
  278R / max DD 28.1%; better in 4 of 5 half-years.

## Out-of-sample validation (2026-12-22, `scripts/research/quantforg_harness_v2.py`)

Design year 2024-11-26..2025-11-26, untouched test year 2025-11-26..2026-11-26,
M15 bars, spread per bar + $0.10 slippage each side (no commission/swap).
R-unit view (1% fractional sizing). Mean R per trade with bootstrap 95% CI.

| Configuration | Test trades | Test PF | Test R/trade (95% CI) | Test total | Test max DD |
| --- | --- | --- | --- | --- | --- |
| A 2R breakout (baseline) | 750 | 1.25 | +0.147 (0.047..0.247) | 110R | 26.2% |
| B pullback alone | 1,001 | 1.03 | +0.017 (-0.067..0.103) | 17R | 49.8% |
| C breakout-retest alone | 564 | 1.14 | +0.084 (-0.033..0.192) | 47R | 29.4% |
| D range alone (sideways only) | 85 | 0.94 | -0.033 | -3R | 13.0% |
| A + B | 1,248 | 1.16 | +0.096 | 119R | 38.6% |
| A + C | 855 | 1.23 | +0.140 | 119R | 30.6% |
| A + B + C | 1,274 | 1.19 | +0.112 | 142R | 36.1% |
| Adaptive (regimes learned on design year) | 863 | 1.21 | +0.127 | 109R | 25.9% |

None of B, C, D adds reliable value out of sample: they are not used live.
Reproduction of the reported table: A full period 1,474 trades, 39.4% win,
PF 1.28, 237.5R (matches). Stress (full period): spread x2 PF 1.23 / 196R;
1-bar delay PF 1.21 / 187R; both PF 1.15 / 133R.

$1,000 account, real 0.01-lot minimum (1 oz), test year, 2% risk:
no protections $3,034 end / DD 38.8%; pause3/12h + MA30 without floor only 64
trades (robot starves: halved budget < one min lot); with the min-lot floor
$2,838 / 34.4%; reduce-after-2-losses + floor $3,135 / 29.5% (best).
At $1,000, 0.5% risk funds one 0.01 lot only when the stop is under ~$5
(48 trades in 2 years); 0.25% never.

## Completion phase (2026-12-22, PR after #515)

### Min-lot policy (changed from #514)
Default is now **reject**: when a protection reduces risk and one 0.01 lot
costs more than the reduced budget, the trade is skipped
(`MIN_LOT_ABOVE_RISK_BUDGET`). `QF_TREND_MIN_LOT_FLOOR=on` (Admin Portal) is
an explicit alternative policy: one 0.01 lot only if it fits the full
configured maximum risk per trade. Nothing ever exceeds the configured
maximum. Consequence (harness, test year, $1,000, 2% + pause + MA30): with
the floor off the account can stall (64 trades/year); that is the honest
broker-minimum limit of a $1,000 account, not a bug to hide.

### Broker minimum lot vs $1,000
One 0.01 lot (1 oz) of the 2R core risks a median **$14.34** (2xATR stop +
spread + slippage; 1,474 trades). A trade can only be taken when
equity x risk% >= that amount: 0.5% needs about $2,900, 1% about $1,450,
2% about $720. At $1,000: 0.25% and 0.5% are effectively impossible
(Monte Carlo: 16 of 740 trades taken at 0.5%); 1% takes about 43% of signals.

### M1 micro-scalping audit (`scripts/research/m1_micro_audit.py`)
Production `m1_micro.detect_setup` + cost gate run on every closed M1 bar,
5 Oct - 26 Nov 2026 (52 days, the only M1 data available), M15 EMA50/200 bias,
next-bar entry, stop first when both touch, $0.05 slippage each side.
- 3,798 trades (511 per week), win 45.3%, PF 0.70, **-0.168R per trade**
  (95% CI -0.198..-0.138), -637R. Every setup and every session negative.
- Without any spread or slippage: PF 1.02, +0.008R: no gross edge; the
  median cost is 17% of the median stop, so costs decide the result.
- Stricter cost gate (target >= 4x cost): still PF 0.79.
- Same period, 2R core: 160 trades, PF 1.29, +0.172R, +27.5R.
- Duplicate control is weak (signal id = side + close price).
Verdict: not profitable, too frequent, and it would compete with the core
for the shared position cap. Live submit stays OFF (it already defaults off);
no M1 change is promoted. Re-test only with real tick data.

### Monte Carlo (`scripts/research/monte_carlo_risk.py`, module
`trend_following/monte_carlo.py`)
2R core trade list (1,474 trades, avg +0.161R), block bootstrap (20-trade
blocks), 2,000 one-year paths of 740 trades, seed 7, real 0.01-lot minimum
per trade, daily stop as listed. Raw risk only: the loss-streak pause and
equity-curve rules are not in these paths (they lowered drawdown in the
historical replay). Bar data, no ticks, no commission/swap.

| Start | Risk / daily | Trades taken | Median end | 5% worst end | Median max DD | 95% max DD | P(DD>30%) | P(-50%) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| $1,000 | 0.5% / 3% | 16 | $1,004 | $976 | 2.3% | 4.2% | 0% | 0% |
| $1,000 | 1% / 3% | 318 | $1,562 | $928 | 19.1% | 31.6% | 7% | 0% |
| $1,000 | 1.5% / 4% | 555 | $3,547 | $866 | 33.0% | 50.8% | 65% | 0.6% |
| $1,000 | **2% / 6% (current)** | 663 | $6,441 | $965 | **44.6%** | **64.9%** | **97%** | **3.8%** |
| $1,000 | 3% / 6% | 687 | $21,010 | $1,440 | 59.6% | 79.2% | 100% | 11% |
| $5,000 | 0.5% / 3% | 699 | $8,400 | $5,728 | 13.3% | 22.0% | 0.4% | 0% |
| $5,000 | 1% / 3% | 730 | $15,075 | $6,578 | 26.2% | 41.7% | 33% | 0.2% |
| $1,000 | 1%, edge -0.10R | 251 | $1,188 | $771 | 22.0% | 36.0% | 16% | 0% |
| $1,000 | 2%, edge -0.10R | 558 | $1,620 | $443 | 53.9% | 74.2% | 100% | 17% |
| $1,000 | 2%, edge gone | 475 | $792 | $347 | 60.0% | 76.9% | 100% | 36% |

95th-percentile longest losing streak: 19-25 trades. 95th-percentile time
under water: 430-720 trades (most of a year).

**Recommendation (capital preservation first): 1% risk per trade, 3% daily
stop.** At $1,000 this skips signals whose single 0.01 lot does not fit
(about 57%); from about $1,500 equity it takes nearly all of them. The
current 2% has a 97% chance of a drawdown above 30% within a year and a 3.8%
chance of halving the account, rising to 17% if the edge shrinks by 0.10R.
Changing the owner's 2% is the owner's decision; nothing was changed.

### Strategy Health v2 (`trend_following/health.py`, executor, Admin)
Rolling (50) and all-time: win rate, PF, expectancy with 95% CI, average
win/loss, max drawdown, current and maximum losing streak; by timeframe,
session (Asia 0-6, London 7-11, New York 12-16, Late 17-23 UTC) and H1
regime; average spread at entry and slippage (new journal columns `regime`,
`spread_at_entry`, `fill_price`, `slippage`, added with `ADD COLUMN IF NOT
EXISTS`). Lifecycle, derived from closed trades so it survives restarts:
INSUFFICIENT_DATA (< 20 trades, no automatic action) -> ACTIVE -> WATCH
(PF < 1.2: risk x0.5) -> PAUSE (PF < 1 or DD > 15%: no entries) ->
PROBATION after `QF_TREND_HEALTH_COOLDOWN_DAYS` (default 5) with one trade at
a time at half risk, re-evaluated after each result. This fixes a deadlock:
the old PAUSE could never lift because no new trades could close. Status
changes send a Telegram operator alert. All scaling multiplies into the same
risk budget the OMS enforces.

### Restart and failure safety (audit)
- Daily loss: recomputed from broker deal history on every order; if the
  history cannot be read, new entries are blocked (`DEAL_HISTORY_UNAVAILABLE`).
- Duplicate orders: journal claim on `signal_key` (primary key) before submit.
- Health, loss-streak pause, equity curve: derived from the Postgres journal.
- Peak equity (fixed 2026-12-22, see below): Postgres `account_equity_peak`.

### Real-tick testing
No tick data is available (uploads hold M1-H1 bars only). Needed: XAUUSD
tick export (bid/ask/time) for at least 3 months from the live broker, e.g.
MT5 `CopyTicksRange` once the gateway is back. The harness accepts per-bar
spread today; a tick replay is the next step after reconnection.

## Owner-approved risk configuration (2026-12-22 16:57)
Railway: `QF_DEFAULT_RISK_PCT=1.0`, `QF_DEFAULT_DAILY_LOSS_PCT=3.0` (no saved
per-user profile exists, so these apply). Loss-streak pause after 3 losses
(12 h), min-lot floor OFF (reject when one 0.01 lot exceeds the budget),
live execution PAUSED, gateway disconnected. Every trend order goes
through `guarded_submit` (OMS risk engine + owner daily budget); the robot's
own sizing never forces a lot above the budget.

### Persistent equity peak
- One row in `public.account_equity_peak` (RLS on, anon/authenticated
  revoked), updated by a single atomic upsert:
  `peak = GREATEST(stored, observed)`, `peak_at` moves only when the peak
  rises. Concurrent workers can only raise it; restarts and redeploys read it
  back.
- Short database outage: the last Postgres value read by this process (if
  less than 30 minutes old) is used, never lower than the stored one.
- Unknown peak (no database and no fresh cache): the trend robot opens no
  new trades (`EQUITY_PEAK_UNAVAILABLE`); it does not silently drop the
  drawdown throttle. Open positions are not touched.
- The OMS risk tracker merges its local file with the Postgres peak, taking
  the higher value.
- First run: the table is empty until the gateway reports equity; the first
  observed equity becomes the starting peak.

### Daily loss (verified, unchanged)
`committed loss = realised loss of today's closed deals + floating loss
(balance - equity)`, against 3% of the day-start equity reconstructed from
broker deal history (deposits raise the base, never erase a loss), UTC day
with the MT5 server-clock offset verified. Recomputed on every order from
MT5, so a restart cannot reset it. Unreadable history or unknown server
clock -> new entries blocked; closes are always allowed.

## Gateway-independent completion (2026-12-22 17:30)
- Admin: "Risk limits (active)" card (risk per trade, daily stop, open-risk
  cap, positions, drawdown throttle, loss-streak pause, min-lot policy,
  equity peak and its time, plain explanations) and a manual
  `QF_TREND_ENTRIES_SUSPENDED` switch (no new trend entries; open trades
  keep their broker stop/target).
- `supabase/migrations/20261222170000_trend_journal_settings_equity_peak.sql`
  records the tables applied to production (idempotent).
- Tick pipeline: `deploy/mt5_gateway/export_ticks.py` (read-only MT5 tick
  export on the trading PC) and `scripts/research/tick_replay.py` (production
  signals, fills at real bid/ask tick by tick). Smoke-tested only on
  synthetic ticks rebuilt from M1 bars (54 trades, PF 1.25); that is a
  pipeline check, not a tick result. Real-tick results need the export.

## Robot additions (2026-12-23)
- Spread-aware entries (`QF_TREND_SPREAD_AWARE`, on): wait while spread > 2x
  the median of our last 50 entries (needs 20+ samples).
- Adaptive segments (`QF_TREND_ADAPTIVE_SEGMENTS`, on): skip a session or H1
  trend strength whose live results are clearly negative (30+ trades and the
  whole 95% interval of mean R below zero). Backtests do not decide this.
- News tag per trade (`news_window`: NEAR_NEWS / CLEAR / UNKNOWN) and a
  "by news" segment in Strategy Health.
- Monthly walk-forward report (`trend_research_reports`): breakout 10-40 x
  stop 1.5-2.5 ATR chosen on the past, scored on the next quarter vs the live
  N20 / 2xATR. Report only. First check on the 2-year H1 file: KEEP (live
  settings +6.9R and +5.9R on the two test quarters vs +0.8R and -4.2R for
  the past-best choice).
- Billing: production checkout was already open (`/billing/provider`
  checkout_open=true) but the home and pricing pages showed a hard-coded
  "checkout closed" note; they now read the live status.

## Customers, AI and platform (2026-12-23)
All customer-facing sends are OFF until the owner switches them on in
Admin > Control > Robot settings.

| Feature | Where | Switch |
| --- | --- | --- |
| Telegram trade alerts (link once with /start code) | Notifications page | `QF_CUSTOMER_TRADE_ALERTS` (off) |
| Weekly email (Mondays 06:00 UTC, one-click unsubscribe) | email | `QF_WEEKLY_EMAIL` (off) |
| Morning brief (weekdays 06:30 UTC) | Dashboard card | Telegram copy: `QF_MORNING_BRIEF_TELEGRAM` (off) |
| Risk simulator (Monte Carlo on the 2R trade list, real 0.01 lot) | Pricing, Robot & risk | always on |
| Robot trade reasons (from the journal, no language model) | Journal | always on |
| AI journal coach (5+ closed trades) | Journal | always on |
| Gold price alerts (30 s checks, in-app + Telegram) | Signals | always on |
| Installable app (manifest, offline page, no API caching) | phone home screen | always on |
| Independent verification link (Myfxbook/FXBlue/MQL5 https only) | Track record | `QF_VERIFIED_TRACK_URL` |
| Public status page | /status | always on |
| UI smoke in CI (41 routes x desktop/phone, offline mock API) | GitHub Actions | always |

Not done here, needs the owner: Web push notifications (needs VAPID keys),
a third-party verification account (Myfxbook/FXBlue), a staging environment
(extra Railway cost), database backups beyond Supabase's plan defaults.

### Page inventory (item 19)
349 routes; 177 are in the navigation. 148 are not referenced by a literal
link: public pages and auth flows (expected), plus about 110 owner-only
"institutional/*", "quantforg-*", "ai-quant-*" sub-pages that are reached
through their section menus. None were deleted: removing owner tools needs
the owner's list of what is still used. Candidates to merge first:
ai-quant-copilot/*, ai-quant-scientist/*, institutional-simulation/*,
quantforg-certification/*, quantforg-event-mesh/*.

## 2026-12-23 (afternoon)
### Web Push
Server-generated VAPID key pair stored in `web_push_keys` (RLS, no client
access, private key never leaves the backend). RFC 8291 aes128gcm payloads
and RFC 8292 ES256 VAPID signed with `cryptography` only (tested by a
browser-side decryption roundtrip). Notifications page: "Phone notifications"
(iPhone needs Add to Home Screen first). Sends: price alerts (always),
robot trade alerts (`QF_CUSTOMER_TRADE_ALERTS`), morning brief
(`QF_MORNING_BRIEF_TELEGRAM`). Gone subscriptions (404/410) are pruned.

### New robot studies (M15 core, DESIGN < 2025-11-26 <= TEST, R units)
| Variant | DESIGN totR / PF | TEST totR / PF / ddR |
| --- | --- | --- |
| Baseline (live) | 127.1 / 1.31 | 110.3 / 1.25 / 29.7 |
| Close all Friday 20:00 UTC | 125.3 / 1.31 | 81.1 / 1.18 / 37.3 |
| No Friday entries after 16:00 UTC | 135.3 / 1.35 | 77.3 / 1.18 / 39.4 |
| Breakeven at +1R | 103.7 / 1.32 | 46.0 / 1.12 / 27.7 |
| Breakeven at +1.5R | 128.5 / 1.35 | 95.6 / 1.23 / 29.7 |
| Skip extreme volatility (2 of 2,381 signals) | 127.1 / 1.31 | 112.3 / 1.25 / 27.7 |
None beats the live rules out of sample by a meaningful margin: no change.

### Page inventory, with evidence
All 322 app pages were mapped to the API paths they call and probed on
production: every path exists (the 11 "404" probes were POST-only routes or
paths that need an id). No page is dead, so none was deleted. Customers see
8 curated rail items; owner tools are reached from Admin or search (Ctrl+K).

## M15 quality filter (2026-12-30, live default on)

Script: `scripts/research/exp5_exp6_m15_quality.py` (harness v2, M15 bars
2024-11-26..2026-11-26, spread per bar + $0.10 slippage each side, 1% risk,
3% daily stop, R units). DESIGN < 2025-11-26 <= TEST.

| Variant | DESIGN trades / PF / totR / DD | TEST trades / PF / totR / DD |
| --- | --- | --- |
| Baseline (live M15) | 699 / 1.28 / 111R / 27.2% | 726 / 1.26 / 110R / 24.0% |
| V1 H4 EMA50/200 agrees | 545 / 1.37 / 114R / 17.2% | 576 / 1.34 / 113R / 17.6% |
| V2 2 of 20/40/55 channels | 582 / 1.37 / 120R / 28.0% | 560 / 1.38 / 121R / 23.7% |
| V3 ATR14 >= ATR100 | 379 / 1.28 / 61R / 19.1% | 406 / 1.44 / 100R / 18.9% |
| V4 1-day momentum agrees | 645 / 1.29 / 106R / 28.1% | 665 / 1.31 / 120R / 21.7% |
| **V1 + V2 (adopted)** | 462 / 1.47 / 118R / 18.8% | 446 / 1.50 / 123R / 13.1% |
| Baseline, spread x2 + 1-bar delay | 706 / 1.12 / 51R / 29.7% | 726 / 1.18 / 77R / 29.3% |
| V1 + V2, spread x2 + 1-bar delay | 463 / 1.22 / 58R / 20.4% | 432 / 1.40 / 96R / 17.9% |

Honest limits: no single variant met the pre-registered rule (+10% total R and
PF on DESIGN). V1 + V2 was chosen after V1 and V2 TEST results were seen, so
its TEST year is not fully untouched; it is better on both years, under stress,
and with lower drawdown, but the 95% intervals overlap. Bar data, not ticks.
Engine reproduction (`m15_quality_ok`, 2,400 H1 bars): 1,858 of 1,860 signals
match the research. Switch: `QF_TREND_M15_QUALITY` (Admin, default on). H1
entries are unchanged (not studied). Watch Strategy Health after enabling.

## Customer lot sizing and cent accounts (2026-12-30)

Customer orders used a fixed lot (the profile's max lot). The owner guard then
rejected that lot on small accounts and under-sized it on large ones. Now
`app/domain/multi_account/position_sizing.py` sizes each customer order at
execution time from the worker's account snapshot: equity x the effective risk
% (strictest of owner, admin and customer), the stop, spread and slippage, in
the account's own currency via the broker's `tick_value / tick_size`. The max
lot stays the ceiling, counted in standard 100 oz lots so it means the same
exposure on a cent account. A minimum lot above the budget is skipped
(`MIN_LOT_ABOVE_RISK_BUDGET`), never forced. Switch `QF_CUSTOMER_RISK_SIZING`
(default on).

Safety fix: the owner guard measured money with the symbol contract size. On
a cent account (balance in US cents) that understates the loss 100x. It now
uses `tick_value / tick_size` and refuses a cent account that reports no tick
data (`cent_account_tick_value_missing`). The worker snapshot now sends
currency, tick value/size and volume min/step/max (needs the worker update on
the Windows host).

$50 -> $1,000 in 2-3 weeks was studied and rejected: with the live M15 rules'
test-year trades (Monte Carlo, ~28 trades), reaching $1,000 needs ~40% risk
per trade, which gives a 9% chance of $1,000 and a 49% chance of losing 90%+.
