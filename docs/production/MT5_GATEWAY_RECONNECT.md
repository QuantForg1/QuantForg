# MT5 gateway — reconnection checklist (trend strategy)

The core engine does not need to change to reconnect. Everything below is on
the trading PC or is an owner action.

## On the trading PC (Windows, MT5 installed and logged in)
1. PowerShell as Administrator in the repo folder:
   `powershell -ExecutionPolicy Bypass -File deploy\mt5_gateway\setup_trading_pc.ps1`
   (no sleep on AC power, no auto-reboot while logged in, git pull, gateway
   + watchdog + Cloudflare tunnel tasks, health check).
2. Confirm `https://gateway.quantforg.com/health/live` answers and shows the
   MT5 session connected.
3. In MT5: Algo Trading button on, XAUUSD in Market Watch.

## Checks from the Admin Portal (Control page)
- Trend strategy card: last cycle no longer `GATEWAY_UNREACHABLE`; account
  equity is read (H1 vs M15 choice follows equity).
- Robot settings card: timeframes, hours, trailing stop, protections.

## Order path (already in place, unchanged)
signal (closed bar) -> news / spread / chase / hours guards -> loss-streak
pause -> drawdown, equity-curve and loss-streak scaling (min-lot floor) ->
per-trade and open-book risk budget -> journal claim (one order per signal,
survives restarts) -> OMS risk gate -> gateway -> MT5.

## Owner-only (never automatic)
- Live Trading resume in the Admin Portal (or `LIVE_AUTO_RESUME_ENABLED`).
- Real-money orders start only after both the gateway is connected and the
  owner resumes Live Trading.

## After reconnection (in this order)
1. Admin → Control → "Risk limits": equity peak shows a value and time
   (first equity becomes the starting peak).
2. Trend card: last cycle reason is no longer `GATEWAY_UNREACHABLE` /
   `EQUITY_PEAK_UNAVAILABLE`.
3. Export 90 days of ticks: `python deploy\mt5_gateway\export_ticks.py
   --days 90` and run `scripts/research/tick_replay.py` on the file.
4. Owner decides on resuming Live Trading. Nothing resumes automatically.
