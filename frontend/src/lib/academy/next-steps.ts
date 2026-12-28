/** What each course leads to: free tools to practise, and the QuantForg product that applies it. */
export type Step = { href: string; title: string; text: string };

const T = {
  pip: { href: "/tools/pip-value", title: "Pip value calculator", text: "Turn pips into money for any pair and lot size." },
  lot: { href: "/tools/lot-size", title: "Lot size calculator", text: "Size every trade from your stop and risk %." },
  margin: { href: "/tools/margin", title: "Margin calculator", text: "See the margin a position needs at your leverage." },
  ruin: { href: "/tools/risk-of-ruin", title: "Risk of ruin simulator", text: "See how risk per trade changes your survival odds." },
  plan: { href: "/tools/trading-plan", title: "Trading plan builder", text: "Write your rules on one page." },
  sessions: { href: "/tools/sessions", title: "Market sessions clock", text: "Know which sessions are open right now." },
  calendar: { href: "/tools/economic-calendar", title: "Economic calendar", text: "High-impact events for the week ahead." },
  broker: { href: "/tools/broker-check", title: "Broker check", text: "Check a broker's regulation before you deposit." },
  replay: { href: "/tools/market-replay", title: "Market replay", text: "Practise reading charts candle by candle." },
  prop: { href: "/tools/prop-firm", title: "Prop firm calculator", text: "Plan risk inside challenge loss limits." },
  strategies: { href: "/strategies", title: "Strategy library", text: "Rule sets explained with examples." },
  outlook: { href: "/weekly-outlook", title: "Weekly gold outlook", text: "Key levels and events for XAU/USD." },
} satisfies Record<string, Step>;

const P = {
  robot: { href: "/gold-trading-robot", title: "QuantForg Gold Robot", text: "See how our MT5 robot applies fixed risk, stops and session filters to XAU/USD." },
  ea: { href: "/mt5-expert-advisor", title: "MT5 Expert Advisor", text: "How the QuantForg EA runs on MetaTrader 5 with risk checks and monitoring." },
  signals: { href: "/gold-signals", title: "Gold signals", text: "Gold trade ideas with entry, stop and target, so you can practise planning." },
  ai: { href: "/ai-trading-assistant", title: "AI trading assistant", text: "Ask questions about any lesson, chart or plan and get clear answers." },
} satisfies Record<string, Step>;

const MAP: Record<string, { tools: Step[]; product: Step }> = {
  "forex-fundamentals": { tools: [T.pip, T.sessions, T.lot], product: P.ai },
  "platforms-and-brokers": { tools: [T.broker, T.margin, T.calendar], product: P.ea },
  "risk-management": { tools: [T.lot, T.ruin, T.plan], product: P.robot },
  "technical-analysis": { tools: [T.replay, T.strategies, T.sessions], product: P.ai },
  "candlesticks-price-action": { tools: [T.replay, T.strategies, T.lot], product: P.signals },
  "fundamental-analysis": { tools: [T.calendar, T.outlook, T.sessions], product: P.signals },
  "trading-strategies": { tools: [T.strategies, T.replay, T.sessions], product: P.robot },
  "institutional-concepts": { tools: [T.replay, T.strategies, T.lot], product: P.ai },
  "trading-psychology": { tools: [T.plan, T.ruin, T.lot], product: P.robot },
  "systems-backtesting": { tools: [T.replay, T.plan, T.ruin], product: P.ea },
  "gold-trading-masterclass": { tools: [T.outlook, T.lot, T.calendar], product: P.robot },
  "algorithmic-trading": { tools: [T.ruin, T.plan, T.margin], product: P.ea },
  "prop-and-professional": { tools: [T.prop, T.ruin, T.plan], product: P.robot },
};

export function nextSteps(slug: string): { tools: Step[]; product: Step } {
  return MAP[slug] ?? { tools: [T.lot, T.pip, T.sessions], product: P.ai };
}
