/** Plain words for the robot's reason codes (Admin). */
const REASONS: Record<string, string> = {
  GATEWAY_UNREACHABLE: "Gateway / MT5 not reachable — check the gateway on the trading server",
  H1_TREND_DISAGREES: "M15 breakout against the H1 trend — skipped",
  H4_TREND_DISAGREES: "M15 breakout against the H4 trend — skipped",
  H4_HISTORY_SHORT: "Not enough H4 history to confirm the trend — skipped",
  CHANNEL_VOTE_FAILED: "Weak breakout (only one of the 20/40/55-bar levels) — skipped",
  OUTSIDE_TRADING_HOURS: "Outside the configured trading hours — waiting",
  M5_NOT_CONFIRMED: "M5 breakout not confirmed by a strong H1 trend and M15 — skipped",
  LOSS_STREAK_COOLDOWN: "Pause after 3 losses in a row (12 hours) — protecting capital",
  NO_SIGNAL: "Watching the market — no trend breakout on the last closed bar",
  SIGNAL_ALREADY_HANDLED: "Last signal already handled",
  SPREAD_ABOVE_MAX: "Spread above the limit — waiting",
  HIGH_IMPACT_NEWS: "High-impact news window — no new entries",
  STRATEGY_SUSPENDED_BY_ADMIN: "Suspended by the owner in Robot settings — no new entries",
  EQUITY_PEAK_UNAVAILABLE: "Equity peak unknown (database) — no new entries until it is readable",
  SPREAD_ABOVE_NORMAL: "Spread is more than twice its normal level — waiting",
  SEGMENT_UNDERPERFORMING: "This session or trend strength is losing in live results — skipped",
  STRATEGY_HEALTH_PAUSE: "Suspended by Strategy Health — probation after the cooling-off period",
  MIN_LOT_ABOVE_RISK_BUDGET_FLOOR_OFF: "Minimum lot above the reduced budget — skipped",
  MIN_LOT_ABOVE_RISK_BUDGET: "Minimum lot would risk more than the budget — skipped",
  NET_RR_BELOW_FLOOR: "Reward/risk after costs below the floor — skipped",
  BREAKOUT_ALREADY_EXTENDED: "Breakout already ran too far — skipped",
  RUNTIME_POLICY_UNAVAILABLE: "Risk policy not available — no entries",
  EQUITY_UNAVAILABLE: "Account equity unavailable",
  QUOTE_UNAVAILABLE: "No live quote",
  GUARD_MAX_RISK: "Refused by the gateway: one trade would risk more than its limit",
  GUARD_AGGREGATE_RISK: "Refused by the gateway: open trades together would risk more than its limit",
  submitted: "Trade opened",
};

export function describeReason(reason: unknown): string {
  const code = String(reason ?? "");
  if (!code) return "—";
  if (code.startsWith("MAX_POSITIONS")) return "Maximum open positions reached";
  if (code.startsWith("INSUFFICIENT_")) return "Not enough bars yet";
  return REASONS[code] ?? REASONS[code.split(":")[0]] ?? code;
}

const STATES: Record<string, string> = {
  OPENED: "Opened",
  INITIAL_PROTECTION_CONFIRMED: "Stop confirmed by the broker",
  MONITORING: "Watching",
  BREAK_EVEN_ELIGIBLE: "Moving to break-even",
  BREAK_EVEN_ACTIVE: "Break-even active",
  TRAILING_ACTIVE: "Trailing stop active",
  EXIT_PENDING: "Closing",
  CLOSED: "Closed",
  MANAGEMENT_ERROR: "Needs attention",
};

export function describeState(state: unknown): string {
  return STATES[String(state ?? "")] ?? String(state ?? "—");
}
