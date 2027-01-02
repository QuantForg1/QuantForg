import type { LucideIcon } from "lucide-react";
import {
  IdCard,
  Activity,
  Gift,
  Globe,
  Calculator,
  HandCoins,
  AlertTriangle,
  ArrowUpFromLine,
  BadgeCheck,
  BarChart3,
  Beaker,
  Bell,
  BookOpen,
  Bot,
  Brain,
  Briefcase,
  Building2,
  Cable,
  Calendar,
  CalendarClock,
  CandlestickChart,
  ClipboardCheck,
  Coins,
  Crosshair,
  Database,
  FileText,
  FileLock2,
  FlaskConical,
  Flame,
  Gauge,
  GitCompare,
  GraduationCap,
  HeartPulse,
  History,
  Keyboard,
  Layers3,
  LayoutTemplate,
  Library,
  LineChart,
  ListOrdered,
  MessageSquareWarning,
  Network,
  NotebookPen,
  Repeat2,
  PieChart,
  Radar,
  Repeat,
  Scale,
  ScanSearch,
  Settings,
  Shield,
  ShieldCheck,
  Sparkles,
  Store,
  Target,
  Timer,
  Trophy,
  Wallet,
  Workflow,
} from "lucide-react";

export type NavItem = {
  href: string;
  label: string;
  icon: LucideIcon;
  /** Short job description for command palette */
  hint?: string;
  /** Extra paths that mark this item active (hubs that absorbed old pages). */
  match?: string[];
};

export type NavGroup = {
  title: string;
  items: NavItem[];
};

export type PrimaryNavItem = NavItem & {
  /** Path prefixes that count as active for this desk (beyond href). */
  match?: string[];
  /** ⌘N desk jump hint shown in rail tooltip */
  shortcut?: string;
  /** Compact rail chip (e.g. AI / notification count) matching reference chrome. */
  railBadge?: { label: string; tone?: "accent" | "danger" };
  /**
   * Bloomberg-style section title. Rendered when it changes from the
   * previous item (expanded rail only).
   */
  section?:
    | "Workspace"
    | "Trading"
    | "Signals"
    | "Market"
    | "Portfolio"
    | "Operator"
    | "Research"
    | "System"
    | "Tools"
    | "More";
};

/**
 * Accounts & wallet is off the menu for now. Turn this and WALLET_HIDDEN in
 * lib/navigation/customer-routes.ts to false together to bring it back; a test
 * fails when they differ. (A shared import would break the plain Node tests.)
 */
export const WALLET_OFF_MENU: boolean = true;

function isHiddenRoute(href: string): boolean {
  return WALLET_OFF_MENU && ["/funds", "/verification"].includes(href);
}

/** Product desks for authenticated traders — ops/internal routes stay off this list. */
export const TRADER_DESK_HREFS = new Set([
  "/dashboard",
  "/intelligence",
  "/signals",
  "/positions",
  "/book",
  "/markets",
  "/portfolio",
  "/broker",
  "/funds",
  "/strategy",
  "/robot-control-center",
  "/trading-journal",
  "/notifications",
  "/settings",
]);

const OPS_HREF_PREFIXES = [
  "/ops",
  "/admin",
  "/mission-control",
  "/operator-home",
  "/executive-home",
  "/executive-dashboard",
  "/trading-kernel",
  "/auto-trading",
  "/institutional-alpha",
  "/market-scanner",
  "/gateway",
  "/logs",
  "/monitoring",
  "/api-inspector",
  "/live-alerts",
  "/risk",
  "/risk-lab",
  "/risk-automation",
  "/execution",
  "/executions",
  "/execution-intel",
  "/execution-intelligence",
  "/operations",
  "/strategy-lifecycle",
  "/account-orchestration",
  "/incident-center",
  "/governance",
  "/intelligence-center",
  "/predictive-market-intelligence",
  "/strategy-analytics",
  "/predictive-risk",
  "/portfolio-optimization",
  "/execution-optimization",
  "/decision-intelligence",
  "/institutional-reports",
  "/autonomous-trading",
  "/autonomy-control",
  "/decision-approvals",
  "/trade-intelligence",
  "/quant-research",
  "/strategy-factory",
  "/research-data",
  "/strategy-backtesting",
  "/strategy-optimization",
  "/research-leaderboard",
  "/research-governance",
  "/strategy-diagnostics",
  "/strategy-performance",
  "/strategy-intelligence-center",
  "/strategy-research",
  "/signal-intelligence",
  "/signal-center",
  "/symbol-management",
];

export function isOpsNavHref(href: string): boolean {
  const path = href.split("?")[0] ?? href;
  return OPS_HREF_PREFIXES.some((prefix) => path === prefix || path.startsWith(`${prefix}/`));
}

const TRADER_COMMAND_EXTRA = new Set([
  "/orders",
  "/positions",
  "/journal",
  "/counsel",
  "/book",
  "/trust",
  "/marketplace",
  "/account-intelligence",
  "/referrals",
  "/community",
  "/my-journal",
  "/copy-trading",
  "/prop-companion",
  "/competitions",
  "/affiliate",
  "/calculators",
  "/discipline",
  "/public-profile",
  "/academy",
  "/invite",
]);

export function isTraderFacingHref(href: string): boolean {
  const path = href.split("?")[0] ?? href;
  if (TRADER_DESK_HREFS.has(path)) return true;
  if (path.startsWith("/symbols/")) return true;
  return TRADER_COMMAND_EXTRA.has(path);
}

/**
 * Authenticated trader rail order.
 * Markets catalogue stays at /markets for services and deep links, but is not
 * shown on the trader rail (Overview → Intelligence → Signals → Positions…).
 */
export const TRADER_DESK_ORDER = ([
  "/dashboard",
  "/intelligence",
  "/signals",
  "/book",
  "/broker",
  "/funds",
  "/strategy",
  "/robot-control-center",
  "/settings",
] as const).filter((href) => !isHiddenRoute(href));

export const OPERATOR_RAIL_ORDER = TRADER_DESK_ORDER;

/**
 * Secondary customer pages, listed right after the main desks (no separate
 * section) and before Settings, which is always last.
 * They exist and are allowed (CUSTOMER_ROUTES) but used to be reachable only
 * through search.
 */
export const TRADER_MORE_ORDER = [
  "/calculators",
  "/my-journal",
  "/copy-trading",
  "/discipline",
  "/prop-companion",
  "/competitions",
  "/public-profile",
  "/academy",
  "/invite",
] as const;

const MORE_LABELS: Record<string, { label: string; hint: string }> = {
  "/calculators": { label: "Trading tools", hint: "Lot size, risk, prop planner, calendar" },
  "/discipline": { label: "Discipline", hint: "Daily score, streaks, reports" },
  "/verification": { label: "Verification", hint: "Confirm your identity" },
  "/academy": { label: "Learn & community", hint: "Academy, feed, weekly outlook" },
  "/invite": { label: "Invite & earn", hint: "Free months and cash commissions" },
  "/public-profile": { label: "Public profile", hint: "Share your verified results" },
  "/my-journal": { label: "My journal", hint: "Your own MT5 trades · AI coach" },
  "/copy-trading": { label: "Copy trading", hint: "Copy the robot's gold trades into your MT5" },
  "/prop-companion": { label: "Prop firm companion", hint: "Live loss limits · alerts" },
  "/competitions": { label: "Demo competition", hint: "Monthly leaderboard · free" },
  "/affiliate": { label: "Affiliate program", hint: "Earn on every payment you refer" },
  "/courses": { label: "Academy", hint: "Lessons, quizzes, certificates" },
  "/referrals": { label: "Invite friends", hint: "Share your link · get a free month" },
  "/community": { label: "Feed", hint: "Posts and discussion with members" },
  "/trust": { label: "Verified performance", hint: "Broker-verified results" },
  "/marketplace": { label: "Strategy catalog", hint: "Strategies and their evidence" },
  "/journal": { label: "Journal", hint: "Closed trades and notes" },
  "/analytics": { label: "Analytics", hint: "Win rate · expectancy · drawdown" },
  "/trade-replay": { label: "Trade replay", hint: "Replay closed trades" },
  "/account-intelligence": { label: "Account health", hint: "Risk, reliability and coaching" },
};

/**
 * Authenticated trader shell rail.
 * Admin is never shown here — operators open /admin by URL; RBAC still gates the route.
 */
export function visiblePrimaryRail(isOperator = false): PrimaryNavItem[] {
  void isOperator;
  const allowed = new Map(primaryRail.map((item) => [item.href, item]));
  const desks = TRADER_DESK_ORDER.map((href) => allowed.get(href))
    .filter((item): item is PrimaryNavItem => item != null)
    .map((item) => {
      // Flat institutional reference rail — no section headers between desks.
      const withBadge =
        item.href === "/intelligence"
          ? { ...item, railBadge: { label: "AI", tone: "accent" as const } }
          : item;
      return { ...withBadge, section: undefined };
    });
  const byHref = new Map(
    appNav.flatMap((group) => group.items).map((item) => [item.href, item]),
  );
  const more = TRADER_MORE_ORDER.map((href) => byHref.get(href))
    .filter((item): item is NavItem => item != null)
    .map(
      (item): PrimaryNavItem => ({
        ...item,
        ...(MORE_LABELS[item.href] ?? {}),
        section: undefined,
      }),
    );
  // One flat list on a single page: main desks, then the tools, and
  // Settings always last.
  const settings = desks.filter((item) => item.href === "/settings");
  const main = desks.filter((item) => item.href !== "/settings");
  return [...main, ...more, ...settings];
}

/**
 * Command palette for the trader shell — never surfaces /admin or ops routes.
 * Operators still reach Admin via direct /admin (layout + backend RBAC).
 */
export function visibleCommandItems(
  _isOperator: boolean,
  items: NavItem[],
): NavItem[] {
  return items.filter(
    (item) =>
      isTraderFacingHref(item.href) && !isOpsNavHref(item.href) && !isHiddenRoute(item.href),
  );
}

/**
 * Production workspace rail — grouped navigation to existing surfaces.
 * ⌘1–8 jump the first eight trader desks. Inbox and Settings stay on the rail.
 */
export const primaryRail: PrimaryNavItem[] = [
  {
    href: "/dashboard",
    label: "Overview",
    icon: Radar,
    hint: "Workspace · research · account",
    match: ["/dashboard"],
    shortcut: "1",
    section: "Trading",
  },
  {
    href: "/admin",
    label: "Admin",
    icon: ShieldCheck,
    hint: "Internal operations portal",
    match: ["/admin", "/ops"],
    section: "Operator",
  },
  {
    href: "/mission-control",
    label: "Mission Control",
    icon: Radar,
    hint: "Production homepage · status · burn-in",
    match: ["/mission-control"],
    section: "Trading",
  },
  {
    href: "/operator-home",
    label: "Operator Home",
    icon: Briefcase,
    hint: "Morning brief · today desks",
    match: ["/operator-home"],
    section: "Trading",
  },
  {
    href: "/executive-home",
    label: "Executive Home",
    icon: Gauge,
    hint: "CEO intelligence desk",
    match: ["/executive-home", "/executive-dashboard"],
    section: "Trading",
  },
  {
    href: "/markets",
    label: "Markets",
    icon: CandlestickChart,
    hint: "Global market terminal",
    match: ["/markets"],
    shortcut: "2",
    section: "Trading",
  },
  {
    href: "/trading-kernel",
    label: "Trading Engine",
    icon: Gauge,
    hint: "Kernel · cycle · live gates",
    match: ["/trading-kernel", "/trading-engine"],
    section: "Trading",
  },
  {
    href: "/auto-trading",
    label: "Auto Trading",
    icon: Bot,
    hint: "Autonomous command center",
    match: ["/auto-trading"],
    section: "Trading",
  },
  {
    href: "/institutional-alpha",
    label: "Multi Asset",
    icon: Layers3,
    hint: "Multi-symbol ranking and handoff",
    match: ["/institutional-alpha", "/multi-asset"],
    section: "Trading",
  },
  {
    href: "/market-scanner",
    label: "Scanner",
    icon: ScanSearch,
    hint: "Scan liquid markets",
    match: ["/market-scanner", "/screeners"],
    section: "Trading",
  },
  {
    href: "/signals",
    label: "Signal",
    icon: Crosshair,
    hint: "Research intelligence · no broker required",
    match: ["/signals"],
    shortcut: "3",
    section: "Signals",
  },
  {
    href: "/signal-intelligence?tab=history",
    label: "Signal History",
    icon: History,
    hint: "Per-symbol signal timeline",
    match: ["/signal-intelligence"],
    section: "Signals",
  },
  {
    href: "/signal-intelligence",
    label: "Signal Intelligence",
    icon: Brain,
    hint: "History · outcomes · analytics",
    match: ["/signal-intelligence"],
    section: "Signals",
  },
  {
    href: "/signal-intelligence?tab=heatmap",
    label: "Heat Map",
    icon: Flame,
    hint: "Session × symbol heat map",
    match: ["/signal-intelligence"],
    section: "Signals",
  },
  {
    href: "/signal-intelligence?tab=analytics",
    label: "Probability",
    icon: BarChart3,
    hint: "Aggregate quality and probability",
    match: ["/signal-intelligence"],
    section: "Signals",
  },
  {
    href: "/signal-intelligence?tab=outcomes",
    label: "Outcomes",
    icon: ClipboardCheck,
    hint: "LIVE outcomes vs closes",
    match: ["/signal-intelligence"],
    section: "Signals",
  },
  {
    href: "/symbol-management",
    label: "Symbols",
    icon: Library,
    hint: "Universe · enable · favorites",
    match: ["/symbol-management", "/symbols"],
    section: "Market",
  },
  {
    href: "/watchlist",
    label: "Watchlists",
    icon: CandlestickChart,
    hint: "Terminal market watch",
    match: ["/watchlist"],
    section: "Market",
  },
  {
    href: "/symbol-management",
    label: "Symbol Management",
    icon: Activity,
    hint: "Enable · favorites · sync",
    match: ["/symbol-management", "/favorites", "/active-symbols"],
    section: "Market",
  },
  {
    href: "/orders",
    label: "Orders",
    icon: ListOrdered,
    hint: "Working and pending orders",
    match: ["/orders"],
    section: "Portfolio",
  },
  {
    href: "/order-monitor",
    label: "Order Monitor",
    icon: Workflow,
    hint: "LIVE order lifecycle",
    match: ["/order-monitor"],
    section: "Portfolio",
  },
  {
    href: "/positions",
    label: "Positions",
    icon: Layers3,
    hint: "Open exposure blotter",
    match: ["/positions"],
    section: "Portfolio",
  },
  {
    href: "/executions",
    label: "Executions",
    icon: History,
    hint: "Fills and deal tape",
    match: ["/executions", "/oms"],
    section: "Portfolio",
  },
  {
    href: "/performance",
    label: "Performance",
    icon: LineChart,
    hint: "Equity path and returns",
    match: ["/performance"],
    section: "Portfolio",
  },
  {
    href: "/exposure",
    label: "Exposure",
    icon: Target,
    hint: "Symbol and side exposure",
    match: ["/exposure"],
    section: "Portfolio",
  },
  {
    href: "/robot-control-center",
    label: "Robot & Risk",
    icon: Bot,
    hint: "Robot controls and your risk limits",
    match: ["/robot-control-center", "/risk-center", "/risk"],
    section: "Portfolio",
  },
  {
    href: "/trading-journal",
    label: "Journal",
    icon: NotebookPen,
    hint: "Closed trades · notes · export",
    match: ["/trading-journal", "/journal"],
    section: "Operator",
  },
  {
    href: "/ai-trade-replay",
    label: "AI Replay",
    icon: History,
    hint: "Animated execution replay",
    match: ["/ai-trade-replay", "/trade-replay"],
    section: "Operator",
  },
  {
    href: "/daily-reports",
    label: "Daily Reports",
    icon: FileText,
    hint: "Daily · weekly · monthly",
    match: ["/daily-reports", "/reports"],
    section: "Operator",
  },
  {
    href: "/ai-coach",
    label: "AI Coach",
    icon: GraduationCap,
    hint: "Recommendations only",
    match: ["/ai-coach"],
    section: "Operator",
  },
  {
    href: "/portfolio-intelligence",
    label: "Portfolio Intel",
    icon: PieChart,
    hint: "Equity · allocation · attribution",
    match: ["/portfolio-intelligence"],
    section: "Operator",
  },
  {
    href: "/market-intelligence",
    label: "Market Intel",
    icon: Flame,
    hint: "Heat map · breadth · opportunities",
    match: ["/market-intelligence"],
    section: "Operator",
  },
  {
    href: "/portfolio-heatmap",
    label: "Heatmap",
    icon: Flame,
    hint: "Asset-class exposure map",
    match: ["/portfolio-heatmap"],
    section: "Operator",
  },
  {
    href: "/strategy-leaderboard",
    label: "Strategy Analytics",
    icon: Trophy,
    hint: "SMC · Trend · Momentum · Breakout · Range",
    match: ["/strategy-leaderboard"],
    section: "Operator",
  },
  {
    href: "/performance-lab",
    label: "Performance Lab",
    icon: Beaker,
    hint: "Institutional performance lab",
    match: ["/performance-lab"],
    section: "Operator",
  },
  {
    href: "/performance-analytics",
    label: "Perf Analytics",
    icon: BarChart3,
    hint: "Symbol · session · strategy",
    match: ["/performance-analytics", "/analytics"],
    section: "Operator",
  },
  {
    href: "/notifications",
    label: "Inbox",
    icon: Bell,
    hint: "Alerts and messages",
    match: ["/notifications", "/inbox"],
    section: "Operator",
  },
  {
    href: "/live-alerts",
    label: "Live Alerts",
    icon: AlertTriangle,
    hint: "Desktop · email · Telegram-ready",
    match: ["/live-alerts", "/alerts"],
    section: "Operator",
  },
  {
    href: "/strategy",
    label: "Strategies & Research",
    icon: FlaskConical,
    hint: "Library, research, backtest, and promotion",
    match: ["/strategy", "/research", "/screeners", "/strategy-lab", "/strategy-research"],
    shortcut: "4",
    section: "Research",
  },
  {
    href: "/ai-signals",
    label: "Counsel",
    icon: Scale,
    hint: "Decision intelligence",
    match: ["/ai-signals", "/counsel"],
    shortcut: "4",
    section: "Research",
  },
  {
    href: "/book",
    label: "Book",
    icon: PieChart,
    hint: "Household portfolio · risk · exposure",
    match: ["/book", "/portfolio", "/exposure", "/allocation"],
    shortcut: "5",
    section: "Portfolio",
  },
  {
    href: "/settings",
    label: "Settings",
    icon: Settings,
    hint: "Profile, org, preferences",
    match: ["/settings", "/integrations", "/shortcuts"],
    shortcut: "7",
    section: "System",
  },
  {
    href: "/api-inspector",
    label: "API Inspector",
    icon: Network,
    hint: "Client API latency inspector",
    match: ["/api-inspector"],
    section: "System",
  },
  {
    href: "/gateway",
    label: "Gateway",
    icon: Cable,
    hint: "Gateway connectivity",
    match: ["/gateway"],
    section: "System",
  },
  {
    href: "/broker",
    label: "Broker Accounts",
    icon: Building2,
    hint: "Connect MT5 · account ownership",
    match: ["/broker"],
    shortcut: "8",
    section: "Trading",
  },
  {
    href: "/funds",
    label: "Accounts & wallet",
    icon: Wallet,
    hint: "Open demo or real MT5 accounts, deposit and withdraw",
    match: ["/funds"],
    section: "Trading",
  },
  {
    href: "/intelligence",
    label: "Intelligence",
    icon: Brain,
    hint: "Market regime, levels, and context",
    match: ["/intelligence", "/market-intelligence"],
    section: "Market",
  },
  {
    href: "/logs",
    label: "Logs",
    icon: FileText,
    hint: "Operational logs",
    match: ["/logs"],
    section: "System",
  },
  {
    href: "/monitoring",
    label: "Monitoring",
    icon: HeartPulse,
    hint: "Health · latency · uptime",
    match: ["/monitoring", "/institutional-observability", "/system-health"],
    section: "System",
  },
];

export function isPrimaryActive(
  pathname: string,
  item: PrimaryNavItem,
  search = "",
): boolean {
  const hrefPath = item.href.split("?")[0] || item.href;
  const prefixes = item.match ?? [hrefPath];
  const pathOk = prefixes.some(
    (p) => pathname === p || pathname.startsWith(`${p}/`),
  );
  if (!pathOk) return false;

  const wantTab = (() => {
    const q = item.href.includes("?") ? item.href.slice(item.href.indexOf("?") + 1) : "";
    return new URLSearchParams(q).get("tab");
  })();
  const params = new URLSearchParams(
    search.startsWith("?") ? search.slice(1) : search,
  );
  const haveTab = params.get("tab");

  if (wantTab) {
    return haveTab === wantTab;
  }

  // Bare Signal Intelligence entry: active only on overview (no / default tab).
  if (hrefPath === "/signal-intelligence" && item.label === "Signal Intelligence") {
    return !haveTab || haveTab === "overview";
  }

  // Avoid highlighting every SI deep-link alias when on a tabbed SI page.
  if (
    hrefPath === "/signal-intelligence" &&
    haveTab &&
    haveTab !== "overview" &&
    item.label !== "Signal Intelligence"
  ) {
    return false;
  }

  return true;
}

/**
 * Full product catalog for command palette / deep links.
 * NOT rendered in the left rail. Routes stay alive; features stay reachable.
 * Terminal remains the sole live execution surface.
 */
export const appNav: NavGroup[] = [
  {
    title: "Trading",
    items: [
      {
        href: "/alerts",
        label: "Alerts",
        icon: Bell,
        hint: "Price and session alerts",
      },
      {
        href: "/orders",
        label: "Orders",
        icon: ListOrdered,
        hint: "Working and pending orders",
      },
      {
        href: "/positions",
        label: "Positions",
        icon: Layers3,
        hint: "Open exposure blotter",
      },
      {
        href: "/executions",
        label: "Executions",
        icon: History,
        hint: "Fills and deal tape",
      },
    ],
  },
  {
    title: "Portfolio",
    items: [
      {
        href: "/portfolio",
        label: "Portfolio",
        icon: Briefcase,
        hint: "Equity · health · book OS",
      },
      {
        href: "/performance",
        label: "Performance",
        icon: LineChart,
        hint: "Equity path and returns",
      },
      {
        href: "/exposure",
        label: "Exposure",
        icon: Target,
        hint: "Symbol and side exposure",
      },
      {
        href: "/allocation",
        label: "Allocation",
        icon: PieChart,
        hint: "Capital allocation map",
      },
    ],
  },
  {
    title: "Research",
    items: [
      {
        href: "/strategy",
        label: "Strategies & Research",
        icon: FlaskConical,
        hint: "Library, research, backtest, and promotion",
      },
      {
        href: "/institutional-research-lab",
        label: "Institutional Research Lab",
        icon: FlaskConical,
        hint: "IRL · experiments · replay · leaderboard · isolated",
      },
      {
        href: "/ai-quant-scientist",
        label: "AI Quant Scientist",
        icon: Brain,
        hint: "AQS · patterns · recommendations · explainability",
      },
      {
        href: "/ai-quant-copilot",
        label: "AI Quant Copilot",
        icon: Bot,
        hint: "AQC · ops Q&A · investigations · evidence",
      },
      {
        href: "/quant-knowledge-graph",
        label: "Knowledge Graph",
        icon: Workflow,
        hint: "QKG · nodes · relationships · evidence chains",
      },
      {
        href: "/execution-quality-suite",
        label: "Execution Quality",
        icon: Gauge,
        hint: "EQS · latency · slippage · fill quality",
      },
      {
        href: "/reliability-engineering-suite",
        label: "Reliability Suite",
        icon: HeartPulse,
        hint: "RES · health · recovery · failures",
      },
      {
        href: "/continuous-validation",
        label: "Continuous Validation",
        icon: ClipboardCheck,
        hint: "CVF · drift · replay vs live · evidence",
      },
      {
        href: "/institutional-simulation",
        label: "Simulation Engine",
        icon: Repeat,
        hint: "ISE · digital twin · monte carlo · stress",
      },
      {
        href: "/institutional-release",
        label: "Release Platform",
        icon: ArrowUpFromLine,
        hint: "IRDP · approval · rollback · release health",
      },
      {
        href: "/institutional-risk-analytics",
        label: "Risk Analytics",
        icon: Scale,
        hint: "IRAP · exposure · drawdown · VaR · stress",
      },
      {
        href: "/institutional-strategy-lifecycle",
        label: "Strategy Lifecycle",
        icon: Library,
        hint: "ISLM · registry · health · evidence · approval",
      },
      {
        href: "/institutional-experimentation",
        label: "Experimentation",
        icon: Beaker,
        hint: "IEP · hypothesis · compare · evidence · decision",
      },
      {
        href: "/institutional-control-plane",
        label: "Control Plane",
        icon: Network,
        hint: "ICP · executive health · timeline · dependencies",
      },
      {
        href: "/quantforg-certification",
        label: "Certification",
        icon: BadgeCheck,
        hint: "QCS · readiness · blockers · institutional gate",
      },
      {
        href: "/quantforg-strategy-marketplace",
        label: "Strategy Registry",
        icon: Store,
        hint: "QSMR · discovery · compare · evidence",
      },
      {
        href: "/quantforg-portfolio-manager",
        label: "Portfolio Manager",
        icon: PieChart,
        hint: "QPM · allocation · ranking · diversification",
      },
      {
        href: "/quantforg-operations-center",
        label: "Operations Center",
        icon: Radar,
        hint: "AOC · queue · recommendations · readiness",
      },
      {
        href: "/operations",
        label: "Phase 5 Control Center",
        icon: Radar,
        hint: "Ops · lifecycle · execution · risk · incidents · governance",
      },
      {
        href: "/strategy-lifecycle",
        label: "Strategy Lifecycle",
        icon: Workflow,
        hint: "Draft → archive · LIVE gates · approvals",
      },
      {
        href: "/execution-intelligence",
        label: "Execution Intelligence",
        icon: Activity,
        hint: "OMS lifecycle · latency · slippage · rejections",
      },
      {
        href: "/account-orchestration",
        label: "Account Orchestration",
        icon: Network,
        hint: "Workers · routing · observe-only production",
      },
      {
        href: "/risk-automation",
        label: "Risk Automation",
        icon: Shield,
        hint: "Exposure · blocks · kill-switch readout",
      },
      {
        href: "/incident-center",
        label: "Incident Center",
        icon: AlertTriangle,
        hint: "Incidents · recovery · reconcile-first",
      },
      {
        href: "/governance",
        label: "Governance",
        icon: Scale,
        hint: "Approvals · audit · accountability",
      },
      {
        href: "/intelligence-center",
        label: "Phase 6 Intelligence Center",
        icon: Brain,
        hint: "Market · strategy · risk · portfolio · execution · decisions",
      },
      {
        href: "/predictive-market-intelligence",
        label: "Predictive Market",
        icon: LineChart,
        hint: "Regime · forecast · limitations",
      },
      {
        href: "/strategy-analytics",
        label: "Strategy Analytics",
        icon: BarChart3,
        hint: "Performance · degradation · result classes",
      },
      {
        href: "/predictive-risk",
        label: "Predictive Risk",
        icon: ShieldCheck,
        hint: "Early warning · hard limits priority",
      },
      {
        href: "/portfolio-optimization",
        label: "Portfolio Optimization",
        icon: PieChart,
        hint: "Allocation recommendations · no auto-rebalance",
      },
      {
        href: "/execution-optimization",
        label: "Execution Optimization",
        icon: Gauge,
        hint: "Latency · slippage · fills only",
      },
      {
        href: "/institutional-reports",
        label: "Institutional Reports",
        icon: FileText,
        hint: "Catalogs · actual vs backtest labeling",
      },
      {
        href: "/autonomous-trading",
        label: "Phase 7 Autonomous Trading",
        icon: Bot,
        hint: "Decision workspace · NO TRADE · never LIVE dispatch",
      },
      {
        href: "/autonomy-control",
        label: "Autonomy Control",
        icon: Settings,
        hint: "OBSERVE_ONLY default · audited mode changes",
      },
      {
        href: "/decision-approvals",
        label: "Decision Approvals",
        icon: Scale,
        hint: "Bound params · Approved ≠ LIVE",
      },
      {
        href: "/trade-intelligence",
        label: "Trade Intelligence",
        icon: LineChart,
        hint: "Post-trade · feedback · confirmed fills only",
      },
      {
        href: "/quant-research",
        label: "Phase 8 Quant Research",
        icon: FlaskConical,
        hint: "Projects · experiments · research-only hub",
      },
      {
        href: "/strategy-factory",
        label: "Strategy Factory Desk",
        icon: Workflow,
        hint: "Specs · AI hypothesize · never LIVE",
      },
      {
        href: "/research-data",
        label: "Research Data",
        icon: Database,
        hint: "Data quality · never fabricate OHLCV",
      },
      {
        href: "/strategy-backtesting",
        label: "Strategy Backtesting",
        icon: Beaker,
        hint: "Backtest · walk-forward · Monte Carlo",
      },
      {
        href: "/strategy-optimization",
        label: "Strategy Optimization",
        icon: Gauge,
        hint: "Holdout honesty · never auto-deploy",
      },
      {
        href: "/research-leaderboard",
        label: "Research Leaderboard",
        icon: Trophy,
        hint: "Risk-adjusted · validation classes",
      },
      {
        href: "/research-governance",
        label: "Research Governance",
        icon: Scale,
        hint: "Pipeline · approvals · Approved ≠ LIVE",
      },
      {
        href: "/quantforg-event-mesh",
        label: "Event Mesh",
        icon: Cable,
        hint: "QEM · stream · timeline · correlation",
      },
      {
        href: "/quantforg-canonical-data",
        label: "Canonical Data",
        icon: Database,
        hint: "QCDM · schema · models · relationships",
      },
      {
        href: "/quantforg-decision-intelligence",
        label: "Decision Intelligence",
        icon: Scale,
        hint: "QDIE · recommendations · evidence · trade-offs",
      },
      {
        href: "/quantforg-strategy-factory",
        label: "Strategy Factory",
        icon: Workflow,
        hint: "QSF · pipeline · dossiers · human approvals",
      },
      {
        href: "/quantforg-paper-trading",
        label: "Paper Trading",
        icon: ClipboardCheck,
        hint: "QPTCM · campaigns · graduation · paper only",
      },
      {
        href: "/strategy-lab",
        label: "Strategy Lab",
        icon: Layers3,
        hint: "Validate · promote · lab only",
      },
      {
        href: "/threshold-performance-analysis",
        label: "Threshold Performance",
        icon: BarChart3,
        hint: "Offline Q×C gate matrix · research only",
      },
      {
        href: "/candidate-validation",
        label: "Candidate Validation",
        icon: GitCompare,
        hint: "Production 80/80 vs candidate 70/75",
      },
      {
        href: "/research-validation",
        label: "Validation Platform",
        icon: FlaskConical,
        hint: "Certify · rollback · release gates",
      },
      {
        href: "/intelligence-platform",
        label: "Intelligence",
        icon: BookOpen,
        hint: "Replay · review · governance",
      },
      {
        href: "/ai-signals",
        label: "AI Signals",
        icon: Sparkles,
        hint: "Decision intelligence signals",
      },
      {
        href: "/economic-calendar",
        label: "Economic Calendar",
        icon: Calendar,
        hint: "Macro event calendar",
      },
      {
        href: "/market-scanner",
        label: "Market Scanner",
        icon: Radar,
        hint: "Live market scan",
      },
      {
        href: "/screeners",
        label: "Screeners",
        icon: ScanSearch,
        hint: "Saved screen criteria",
      },
    ],
  },
  {
    title: "Operations",
    items: [
      {
        href: "/institutional-control-center",
        label: "Institutional Control Center",
        icon: LayoutTemplate,
        hint: "Executive cockpit · all subsystems · read-only",
      },
      {
        href: "/mission-control",
        label: "Mission Control",
        icon: LayoutTemplate,
        hint: "Executive platform supervision",
      },
      {
        href: "/trading-operations-center",
        label: "Ops Center",
        icon: ClipboardCheck,
        hint: "Daily brief · checklist · EOD reviews",
      },
      {
        href: "/audit-governance",
        label: "Governance",
        icon: Scale,
        hint: "Audit trail · forensics · compliance",
      },
      {
        href: "/institutional-data-warehouse",
        label: "Data Warehouse",
        icon: Database,
        hint: "Read-only analytics · dataset explorer",
      },
      {
        href: "/institutional-observability",
        label: "Observability",
        icon: Radar,
        hint: "Health · latency · uptime · alerts",
      },
      {
        href: "/production-readiness",
        label: "Readiness",
        icon: Shield,
        hint: "Production readiness program",
      },
      {
        href: "/monitoring",
        label: "Monitoring",
        icon: Gauge,
        hint: "Production ops · live execution",
      },
      {
        href: "/operations-runbook",
        label: "Operations Runbook",
        icon: BookOpen,
        hint: "State guidance · evidence · operator actions",
      },
      {
        href: "/auto-trading",
        label: "Auto Trading",
        icon: Bot,
        hint: "Autonomous command center",
      },
      {
        href: "/institutional-alpha",
        label: "Institutional Alpha",
        icon: ScanSearch,
        hint: "Multi-symbol ranking · correlation · adaptive risk",
      },
      {
        href: "/admin/noc",
        label: "NOC Command Center",
        icon: Gauge,
        hint: "Production ops · real telemetry · OWNER/ADMIN",
      },
      {
        href: "/admin/copy-trading",
        label: "Copy trading control",
        icon: Repeat2,
        hint: "Demo · real-money switch · test signal · OWNER/ADMIN",
      },
      {
        href: "/admin/courses",
        label: "Course Studio",
        icon: ListOrdered,
        hint: "Write and publish free courses · OWNER/ADMIN",
      },
      {
        href: "/admin/partners",
        label: "Affiliates and competitions",
        icon: HandCoins,
        hint: "Affiliate payouts · competition winners · OWNER/ADMIN",
      },
      {
        href: "/symbol-management",
        label: "Symbol Management",
        icon: ListOrdered,
        hint: "Enable · disable · priority · trading universe",
      },
      {
        href: "/signals",
        label: "Signal",
        icon: Crosshair,
        hint: "Market intelligence · research only",
      },
      {
        href: "/signal-center",
        label: "Signal Center",
        icon: Radar,
        hint: "Operator XAUUSD scan board",
      },
      {
        href: "/signal-intelligence",
        label: "Signal Intelligence",
        icon: BarChart3,
        hint: "History · outcomes · heat map · analytics · LIVE",
      },
      {
        href: "/admin/customer-ops",
        label: "Customer Operations",
        icon: Building2,
        hint: "Fleet · licenses · brokers · support · OWNER/ADMIN",
      },
      {
        href: "/admin/enterprise",
        label: "Enterprise Platform",
        icon: Building2,
        hint: "Orgs · RBAC · API keys · compliance · OWNER/ADMIN",
      },
      {
        href: "/admin/reliability",
        label: "Production Reliability",
        icon: Activity,
        hint: "SLA · incidents · health · security ops · OWNER/ADMIN",
      },
      {
        href: "/admin/continuous-improvement",
        label: "Continuous Improvement",
        icon: Activity,
        hint: "Validation · effectiveness · scorecard · OWNER/ADMIN",
      },
      {
        href: "/admin/live-trading-evidence",
        label: "Live Trading Evidence",
        icon: Activity,
        hint: "Trade archive · rejections · readiness · OWNER/ADMIN",
      },
      {
        href: "/admin/live-trading",
        label: "Live Trading Control",
        icon: Activity,
        hint: "DISABLED · ARM · ENABLE · KILL · OWNER/ADMIN",
      },
      {
        href: "/production-validation",
        label: "Production Validation",
        icon: BadgeCheck,
        hint: "Live pipeline · evidence only · never trades",
      },
      {
        href: "/strategy-diagnostics",
        label: "Strategy Diagnostics",
        icon: ScanSearch,
        hint: "Why NO_TRADE · quality · confluence · MTF",
      },
      {
        href: "/strategy-performance",
        label: "Strategy Performance",
        icon: LineChart,
        hint: "Five-pack scorecards · attribution · post-#182 · OWNER/ADMIN",
      },
      {
        href: "/live-execution-explain",
        label: "Live Execution Explain",
        icon: MessageSquareWarning,
        hint: "Decision card · first block · full trace",
      },
      {
        href: "/adaptive-opportunity",
        label: "Adaptive Opportunity",
        icon: Gauge,
        hint: "What is missing · opportunity meter · wait ETA",
      },
      {
        href: "/opportunity-timeline",
        label: "Opportunity Timeline",
        icon: LineChart,
        hint: "Last 100 evals · trends · approaching / weakening",
      },
      {
        href: "/strategy-intelligence-center",
        label: "Strategy Intelligence",
        icon: Brain,
        hint: "Closed trades · patterns · historical favorability",
      },
      {
        href: "/strategy-research",
        label: "Strategy Research",
        icon: FlaskConical,
        hint: "Matched expectancy · shadow expansion · sample status",
      },
      {
        href: "/market-regime-intelligence",
        label: "Market Regime",
        icon: Layers3,
        hint: "TRENDING · BREAKOUT · vol · history · performance",
      },
      {
        href: "/portfolio-analytics",
        label: "Portfolio Analytics",
        icon: PieChart,
        hint: "Institutional dashboard · risk · health · reports",
      },
      {
        href: "/production-readiness-review",
        label: "Production Readiness Review",
        icon: ClipboardCheck,
        hint: "Institutional PRR · score · risks · checklist",
      },
      {
        href: "/micro-account-analyzer",
        label: "Micro Account Analyzer",
        icon: Coins,
        hint: "XAUUSD micro balances · broker min lot · eligibility",
      },
      {
        href: "/threshold-promotion",
        label: "Threshold Promotion",
        icon: ArrowUpFromLine,
        hint: "Promote 70/75 · rollback 80/80 · operator gated",
      },
      {
        href: "/experimental-threshold",
        label: "Experimental Threshold",
        icon: FlaskConical,
        hint: "EXPERIMENTAL_75 · Q75/C75 overlay · 100-eval report",
      },
      {
        href: "/production-reliability",
        label: "Production Reliability",
        icon: Activity,
        hint: "DNS · network incidents · reconnects · uptime",
      },
      {
        href: "/ai-validation",
        label: "AI Validation",
        icon: Brain,
        hint: "Shadow AI · strategy metrics · slippage · optimizer",
      },
      {
        href: "/performance-lab",
        label: "Performance Lab",
        icon: FlaskConical,
        hint: "Champion vs Challenger · calibration · replay",
      },
      {
        href: "/portfolio-intelligence",
        label: "Portfolio Intelligence",
        icon: PieChart,
        hint: "AI portfolio manager · allocation · risk budget",
      },
      {
        href: "/research-platform",
        label: "Research Platform",
        icon: FlaskConical,
        hint: "Experiments · backtests · models · promotions",
      },
      {
        href: "/rc1",
        label: "Release Candidate",
        icon: ShieldCheck,
        hint: "RC1 checklist · smoke · go-live score",
      },
      {
        href: "/ai-scalping",
        label: "AI Scalping",
        icon: Crosshair,
        hint: "H1/M15/M5/M1 · BUY/SELL quality gates",
      },
      {
        href: "/witness-health",
        label: "Witness Health",
        icon: HeartPulse,
        hint: "Auth vs execution · heartbeat continuity",
      },
      {
        href: "/production-burnin",
        label: "Burn-in Monitor",
        icon: Flame,
        hint: "Stability until first live fill",
      },
      {
        href: "/production-acceptance",
        label: "Production Acceptance",
        icon: ClipboardCheck,
        hint: "Read-only certification · first-fill evidence",
      },
      {
        href: "/automatic-production-acceptance",
        label: "Auto Acceptance",
        icon: BadgeCheck,
        hint: "Evidence-only gate · immutable report",
      },
      {
        href: "/production-acceptance-test",
        label: "Acceptance Test (PAT)",
        icon: FlaskConical,
        hint: "First live fill checklist · PDF/JSON export",
      },
      {
        href: "/first-execution-evidence",
        label: "First Execution Evidence",
        icon: FileLock2,
        hint: "Immutable write-once first live fill",
      },
      {
        href: "/production-acceptance-countdown",
        label: "Acceptance Countdown",
        icon: Timer,
        hint: "First eligible fill · session ETA · blockers",
      },
      {
        href: "/session-readiness",
        label: "Session Readiness",
        icon: CalendarClock,
        hint: "Allowed/blocked · execution window metrics",
      },
      {
        href: "/execution-timeline",
        label: "Execution Timeline",
        icon: ListOrdered,
        hint: "Chronological stages · blockers · filters",
      },
      {
        href: "/production-replay",
        label: "Production Replay",
        icon: Repeat,
        hint: "Simulation-only walk-forward replay · never trades",
      },
      {
        href: "/scalping-ai-v2",
        label: "Scalping AI V2",
        icon: Crosshair,
        hint: "XAUUSD scalp · never bypass Risk/Safety",
      },
      {
        href: "/adaptive-scalping-intelligence",
        label: "ASI",
        icon: Brain,
        hint: "Adaptive intelligence · explainable · advisory",
      },
      {
        href: "/institutional-edge-engine",
        label: "Edge Engine",
        icon: Gauge,
        hint: "Edge score · stability · institutional grade",
      },
      {
        href: "/alpha-factory",
        label: "Alpha Factory",
        icon: FlaskConical,
        hint: "Research lab · never touches production",
      },
      {
        href: "/institutional-validation-program",
        label: "Validation Program",
        icon: ClipboardCheck,
        hint: "IVP · read-only evidence · never trades",
      },
      {
        href: "/real-market-intelligence-platform",
        label: "Market Context",
        icon: Radar,
        hint: "RMIP · real-world context · never trades",
      },
      {
        href: "/live-learning-program",
        label: "Live Learning",
        icon: GraduationCap,
        hint: "LLP · evidence only · never auto-tunes",
      },
      {
        href: "/production-readiness-certification",
        label: "Readiness Cert",
        icon: BadgeCheck,
        hint: "PRC · certify only · human approval",
      },
      {
        href: "/integration-sprint-v1",
        label: "Integration Bus",
        icon: Cable,
        hint: "Read-only feeds · never trades",
      },
      {
        href: "/ai-robot",
        label: "AI Robot",
        icon: Shield,
        hint: "Robot V1 · capital preservation",
      },
      {
        href: "/institutional-decision",
        label: "AI Decision",
        icon: Scale,
        hint: "Institutional decision engine V1",
      },
      {
        href: "/decision-intelligence",
        label: "Decision Center",
        icon: Target,
        hint: "Final pre-execution decision gate",
      },
      {
        href: "/market-intelligence",
        label: "Market Intel",
        icon: Radar,
        hint: "Market Intelligence Engine V1",
      },
      {
        href: "/alpha-engine",
        label: "Alpha Engine",
        icon: CandlestickChart,
        hint: "Market quality before execution",
      },
      {
        href: "/trading-kernel",
        label: "Trading Kernel",
        icon: Layers3,
        hint: "Core OS · orchestrate · never bypass",
      },
      {
        href: "/multi-agent-ai",
        label: "Multi-Agent AI",
        icon: Bot,
        hint: "Agents collaborate before approval",
      },
      {
        href: "/trading-brain-v3",
        label: "Trading Brain V3",
        icon: Brain,
        hint: "Capital preservation orchestration",
      },
      {
        href: "/gateway",
        label: "Gateway",
        icon: Workflow,
        hint: "MT5 gateway control",
      },
      {
        href: "/broker",
        label: "Broker",
        icon: Building2,
        hint: "Connect · diagnose · settings",
      },
      {
        href: "/execution/diagnostics",
        label: "Execution Audit",
        icon: FileText,
        hint: "Validation · risk · MT5 audit",
      },
      {
        href: "/logs",
        label: "Logs",
        icon: BookOpen,
        hint: "Operational log stream",
      },
      {
        href: "/incidents",
        label: "Incidents",
        icon: AlertTriangle,
        hint: "Active and resolved incidents",
      },
    ],
  },
  {
    title: "History",
    items: [
      {
        href: "/journal",
        label: "Journal",
        icon: NotebookPen,
        hint: "Trade memory and notes",
      },
      {
        href: "/trade-replay",
        label: "Trade Replay",
        icon: CandlestickChart,
        hint: "Replay closed trades",
      },
      {
        href: "/analytics",
        label: "Analytics",
        icon: Activity,
        hint: "Win rate · expectancy · DD",
      },
      {
        href: "/trust",
        label: "Verified performance",
        icon: ShieldCheck,
        hint: "Broker history · missing money stays unavailable",
      },
      {
        href: "/marketplace",
        label: "Strategy catalog",
        icon: Library,
        hint: "Catalog names · performance stays unavailable",
      },
      {
        href: "/account-intelligence",
        label: "Account intelligence",
        icon: HeartPulse,
        hint: "Read-only · missing checks stay unknown",
      },
      {
        href: "/verification",
        label: "Verification",
        icon: IdCard,
        hint: "Confirm your identity",
      },
      {
        href: "/calculators",
        label: "Trading tools",
        icon: Calculator,
        hint: "Lot size, pip value, risk, prop planner, calendar",
      },
      {
        href: "/my-journal",
        label: "My journal",
        icon: NotebookPen,
        hint: "Your own MT5 trades · stats · AI coach",
      },
      {
        href: "/copy-trading",
        label: "Copy trading",
        icon: Repeat2,
        hint: "Copy the robot's gold trades into your own MT5",
      },
      {
        href: "/discipline",
        label: "Discipline",
        icon: Flame,
        hint: "Daily score for following your plan · streaks · reports",
      },
      {
        href: "/prop-companion",
        label: "Prop firm companion",
        icon: ShieldCheck,
        hint: "Live daily and maximum loss · alerts",
      },
      {
        href: "/competitions",
        label: "Demo competition",
        icon: Trophy,
        hint: "Monthly demo leaderboard · free to enter",
      },
      {
        href: "/academy",
        label: "Learn & community",
        icon: GraduationCap,
        hint: "Academy courses, members' feed, weekly gold outlook",
        match: ["/academy", "/community"],
      },
      {
        href: "/invite",
        label: "Invite & earn",
        icon: Gift,
        hint: "One link: free months and cash commissions",
        match: ["/invite", "/referrals", "/affiliate"],
      },
      {
        href: "/public-profile",
        label: "Public profile",
        icon: Globe,
        hint: "Share your verified results in percent",
      },
      {
        href: "/affiliate",
        label: "Affiliate program",
        icon: HandCoins,
        hint: "Earn a share of every payment you refer",
      },
      {
        href: "/courses",
        label: "Academy",
        icon: GraduationCap,
        hint: "Lessons, quizzes and certificates",
      },
      {
        href: "/referrals",
        label: "Referrals",
        icon: Coins,
        hint: "Codes and attributions · rewards stay unavailable",
      },
      {
        href: "/community",
        label: "Feed",
        icon: MessageSquareWarning,
        hint: "Your posts · private until you choose public",
      },
      {
        href: "/performance-intelligence",
        label: "Performance IQ",
        icon: BarChart3,
        hint: "Sessions · regimes · signals · NO_TRADE",
      },
      {
        href: "/replay-evidence-lab",
        label: "Evidence Lab",
        icon: FlaskConical,
        hint: "Replay · counterfactual · confidence gates",
      },
      {
        href: "/reports",
        label: "Reports",
        icon: FileText,
        hint: "Exportable performance reports",
      },
    ],
  },
  {
    title: "System",
    items: [
      {
        href: "/settings",
        label: "Settings",
        icon: Settings,
        hint: "Profile, org, prefs",
      },
      {
        href: "/notifications",
        label: "Notifications",
        icon: Bell,
        hint: "Inbox and delivery",
      },
      {
        href: "/integrations",
        label: "Integrations",
        icon: Workflow,
        hint: "Connected services",
      },
      {
        href: "/shortcuts",
        label: "Keyboard Shortcuts",
        icon: Keyboard,
        hint: "Global and desk shortcuts",
      },
    ],
  },
];

/** Compact mobile bottom bar — thumb-first primary desks. */
export const mobileTabNav: NavItem[] = [
  {
    href: "/dashboard",
    label: "Overview",
    icon: Radar,
    hint: "Overview",
  },
  {
    href: "/signals",
    label: "Signal",
    icon: Crosshair,
    hint: "Signals",
  },
  {
    href: "/intelligence",
    label: "AI",
    icon: Brain,
    hint: "AI market intelligence",
  },
  {
    href: "/broker",
    label: "Broker",
    icon: Building2,
    hint: "Broker",
  },
];

/** Deduped catalog for ⌘K — every living route remains searchable. */
export const commandItems: NavItem[] = (() => {
  const map = new Map<string, NavItem>();
  for (const item of primaryRail) map.set(item.href, item);
  for (const g of appNav) {
    for (const item of g.items) map.set(item.href, item);
  }
  const extras: NavItem[] = [
    {
      href: "/counsel",
      label: "Counsel",
      icon: Scale,
      hint: "Decision intelligence (advise only)",
    },
    {
      href: "/signal-center",
      label: "Signal Center",
      icon: Radar,
      hint: "Operator gold-scan board",
    },
    {
      href: "/auto-trading",
      label: "Auto Trading",
      icon: Sparkles,
      hint: "Operator auto-trade controls",
    },
    {
      href: "/ops",
      label: "Ops control",
      icon: Gauge,
      hint: "ITE control plane · kill switch",
    },
    {
      href: "/admin/noc",
      label: "NOC Command Center",
      icon: Gauge,
      hint: "Institutional production operations desk",
    },
  ];
  for (const item of extras) map.set(item.href, item);
  return [...map.values()];
})();

/** Pages that are not in any menu list but still need a name in the top bar. */
const EXTRA_PAGE_LABELS: Record<string, string> = {
  "/support": "Support",
  "/ai-assistant": "AI Assistant",
  "/profile": "Profile",
  "/get-started": "Get started",
  "/billing": "Billing",
  "/admin": "Admin",
};

/**
 * Name of the current page for the top bar and the browser tab.
 * The longest matching path wins, so /admin/noc beats /admin.
 */
export function pageLabel(pathname: string): string | null {
  const desk = primaryRail.find(
    (item) => !item.href.includes("?") && isPrimaryActive(pathname, item),
  );
  const names = new Map<string, string>(Object.entries(EXTRA_PAGE_LABELS));
  for (const item of commandItems) {
    if (!item.href.includes("?")) names.set(item.href, item.label);
  }
  for (const [href, value] of Object.entries(MORE_LABELS)) names.set(href, value.label);
  if (names.has(pathname)) return names.get(pathname) ?? null;
  if (desk) return desk.label;
  let best: string | null = null;
  for (const href of names.keys()) {
    if (pathname.startsWith(`${href}/`) && (best === null || href.length > best.length)) {
      best = href;
    }
  }
  return best ? (names.get(best) ?? null) : null;
}

/** Flat list used by command palette page search. */
export const commandCatalog: NavItem[] = commandItems;
