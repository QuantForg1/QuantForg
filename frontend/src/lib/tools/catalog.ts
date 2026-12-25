export type ToolEntry = {
  slug: string;
  title: string;
  short: string;
  description: string;
  keywords: string[];
};

/** Free, no-login trader tools. Order = order on the hub page. */
export const TOOLS: ToolEntry[] = [
  {
    slug: "lot-size",
    title: "Lot size calculator",
    short: "How many lots to trade for your risk % and stop loss.",
    description:
      "Free lot size calculator for gold (XAUUSD) and forex. Enter your balance, risk % and stop loss to get the exact position size, rounded to your broker's 0.01 step.",
    keywords: ["lot size calculator", "position size calculator", "XAUUSD lot size", "gold lot size"],
  },
  {
    slug: "pip-value",
    title: "Pip value calculator",
    short: "What one pip (or $1 on gold) is worth for your lot size.",
    description:
      "Free pip value calculator for forex pairs and gold. See what each pip, or each $1 move on XAUUSD, is worth in your account currency.",
    keywords: ["pip value calculator", "gold pip value", "XAUUSD pip value"],
  },
  {
    slug: "margin",
    title: "Margin calculator",
    short: "How much margin a trade needs at your leverage.",
    description:
      "Free margin calculator for gold and forex. Enter lot size, price and leverage to see the margin your broker will hold for the trade.",
    keywords: ["margin calculator", "forex margin calculator", "gold margin calculator"],
  },
  {
    slug: "profit-loss",
    title: "Profit and loss calculator",
    short: "What a trade makes or loses between two prices.",
    description:
      "Free profit and loss calculator for gold and forex. See the result of a buy or sell between an entry and an exit price, in money and pips.",
    keywords: ["profit calculator forex", "gold profit calculator", "pnl calculator"],
  },
  {
    slug: "risk-of-ruin",
    title: "Risk of ruin calculator",
    short: "How likely a losing streak is to wipe out your account.",
    description:
      "Free risk of ruin calculator. Simulate thousands of trade sequences from your win rate, reward-to-risk and risk % to see the chance of a deep drawdown and the losing streak to expect.",
    keywords: ["risk of ruin calculator", "drawdown calculator", "losing streak calculator"],
  },
  {
    slug: "prop-firm",
    title: "Prop firm challenge planner",
    short: "Pick a risk % that passes the challenge without breaking a rule.",
    description:
      "Free prop firm challenge planner for FTMO-style rules. See how many losses hit the daily and maximum loss limits, a safe risk per trade, and your simulated chance of passing.",
    keywords: ["prop firm calculator", "FTMO calculator", "prop firm challenge risk"],
  },
  {
    slug: "market-replay",
    title: "Market replay",
    short: "Practise on real gold history, one candle at a time.",
    description:
      "Free gold market replay: start on a random day in XAUUSD history, play the candles forward and practise entries with a stop and a target. Results in R and dollars.",
    keywords: ["market replay", "gold backtest", "XAUUSD replay", "trading simulator"],
  },
  {
    slug: "sessions",
    title: "Forex market hours",
    short: "Which sessions are open now, in your own time zone.",
    description:
      "Live forex market hours: Sydney, Tokyo, London and New York sessions in your local time, with the London and New York overlap when gold moves most.",
    keywords: ["forex market hours", "forex sessions", "gold trading hours", "market hours Kigali time"],
  },
  {
    slug: "economic-calendar",
    title: "Economic calendar",
    short: "This week's high-impact news that moves gold and the dollar.",
    description:
      "Free economic calendar: this week's scheduled releases such as NFP, CPI and FOMC, shown in your local time, with high-impact events marked.",
    keywords: ["economic calendar", "forex news calendar", "NFP date", "gold news today"],
  },
  {
    slug: "trading-plan",
    title: "Trading plan and pre-trade checklist",
    short: "Write your rules once; check every trade against them.",
    description:
      "Free trading plan builder and pre-trade checklist. Set your risk limit, trade limit, daily stop and news buffer, and see before each trade whether it fits your plan.",
    keywords: ["trading plan template", "pre-trade checklist", "forex trading rules"],
  },
  {
    slug: "broker-check",
    title: "Check a broker or signal seller",
    short: "Official regulator registers and the red flags of a scam.",
    description:
      "Free broker and signal seller check: links to official regulator registers (CMA Rwanda, CMA Kenya, FSCA, FCA, CySEC, ASIC) and a red-flag checklist to spot forex scams before you send money.",
    keywords: ["is my forex broker regulated", "forex scam check", "CMA Kenya forex brokers list", "forex broker Rwanda"],
  },
];

export function tool(slug: string): ToolEntry {
  const t = TOOLS.find((x) => x.slug === slug);
  if (!t) throw new Error(`unknown tool ${slug}`);
  return t;
}
