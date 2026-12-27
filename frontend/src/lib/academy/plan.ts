import type { Level } from "@/lib/courses/types";

export type PlannedCourse = {
  slug: string;
  title: string;
  level: Level;
  path: PathId;
  theme: string;
  blurb: string;
  topics: string[];
};

export type PathId = "beginner" | "intermediate" | "advanced" | "professional";

export const PATHS: { id: PathId; title: string; description: string }[] = [
  { id: "beginner", title: "Beginner path", description: "From zero to placing your first well-sized trade on a demo account." },
  { id: "intermediate", title: "Intermediate path", description: "Read charts, understand the economy and build a trading plan." },
  { id: "advanced", title: "Advanced path", description: "Strategies, institutional concepts, psychology and testing your edge." },
  { id: "professional", title: "Professional path", description: "Gold, automation and trading as a business." },
];

/**
 * The full QuantForg Forex Academy curriculum. Courses appear here before
 * they are published; once a course with the same slug is live it replaces
 * the planned card.
 */
export const ACADEMY_PLAN: PlannedCourse[] = [
  { slug: "forex-fundamentals", title: "Forex Fundamentals", level: "beginner", path: "beginner", theme: "teal", blurb: "How the currency market works, from pairs and pips to leverage and sessions.", topics: ["Pairs & quotes", "Pips & pip value", "Lots, leverage, margin", "Sessions", "First chart"] },
  { slug: "platforms-and-brokers", title: "Trading Platforms & Brokers", level: "beginner", path: "beginner", theme: "blue", blurb: "Choose a regulated broker and master MetaTrader 5 and TradingView.", topics: ["Broker types & regulation", "MT5 & TradingView", "Order types", "Costs: spread, commission, swap", "Margin call & stop out"] },
  { slug: "risk-management", title: "Professional Risk Management", level: "beginner", path: "beginner", theme: "emerald", blurb: "The skill that decides whether you survive: position sizing, drawdown and risk of ruin.", topics: ["Risk per trade", "Position sizing", "Risk-reward", "Drawdown & daily limits", "Risk of ruin"] },
  { slug: "technical-analysis", title: "Technical Analysis Masterclass", level: "intermediate", path: "intermediate", theme: "violet", blurb: "Support and resistance, trendlines, structure, Fibonacci and indicators on real charts.", topics: ["Support & resistance", "Market structure", "Fibonacci", "Moving averages, RSI, MACD", "Multi-timeframe analysis"] },
  { slug: "candlesticks-price-action", title: "Candlesticks & Price Action", level: "intermediate", path: "intermediate", theme: "amber", blurb: "Read the story each candle tells, and trade patterns in context.", topics: ["Candle anatomy", "Reversal patterns", "Continuation patterns", "Chart patterns", "Price action in context"] },
  { slug: "fundamental-analysis", title: "Fundamental Analysis & Macroeconomics", level: "intermediate", path: "intermediate", theme: "sky", blurb: "Interest rates, inflation, central banks and how news moves currencies and gold.", topics: ["Interest rates & inflation", "CPI, GDP, NFP", "Fed, ECB, BoE", "Economic calendar", "Bond yields & the dollar"] },
  { slug: "trading-strategies", title: "Forex Trading Strategies", level: "advanced", path: "advanced", theme: "rose", blurb: "Scalping, day, swing and position trading: rules, invalidation and when not to trade.", topics: ["Trend following", "Breakouts & pullbacks", "Range trading", "Session strategies", "News trading"] },
  { slug: "institutional-concepts", title: "Market Structure, SMC & ICT", level: "advanced", path: "advanced", theme: "indigo", blurb: "Liquidity, order blocks, fair value gaps, BOS and CHoCH, taught as methods, not laws.", topics: ["Liquidity", "Order blocks & FVG", "BOS & CHoCH", "Inducement", "Testing these ideas"] },
  { slug: "trading-psychology", title: "Trading Psychology & Discipline", level: "advanced", path: "advanced", theme: "orange", blurb: "Fear, greed, revenge trading and the habits of consistent traders.", topics: ["Fear & greed", "Revenge trading & FOMO", "Following a plan", "Losing streaks", "Professional mindset"] },
  { slug: "systems-backtesting", title: "Trading Systems, Backtesting & Journaling", level: "advanced", path: "advanced", theme: "cyan", blurb: "Turn ideas into rules, test them honestly and measure your performance.", topics: ["Rules & conditions", "Manual & automated backtests", "Overfitting", "Expectancy & profit factor", "Journaling"] },
  { slug: "gold-trading-masterclass", title: "Gold Trading Masterclass (XAUUSD)", level: "professional", path: "professional", theme: "gold", blurb: "Everything specific to gold: drivers, sessions, volatility, sizing and systems.", topics: ["What moves gold", "Gold & the dollar, rates, inflation", "Sessions & volatility", "Gold sizing & costs", "Building a gold system"] },
  { slug: "algorithmic-trading", title: "Algorithmic Trading & Trading Bots", level: "professional", path: "professional", theme: "slate", blurb: "How trading robots work, MQL5 and Python basics, execution and monitoring.", topics: ["How bots work", "MT5 & MQL5", "Python for trading", "Execution, slippage, latency", "Monitoring & security"] },
  { slug: "prop-and-professional", title: "Prop Trading & the Professional Trader", level: "professional", path: "professional", theme: "lime", blurb: "Prop firm rules, trading plans, reporting, record keeping and avoiding fraud.", topics: ["Prop firm evaluations", "Trading plan & business", "Reports & records", "Regulation", "Fraud prevention"] },
];
