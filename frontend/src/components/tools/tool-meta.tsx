import type { LucideIcon } from "lucide-react";
import {
  CalendarClock,
  Calculator,
  ClipboardCheck,
  Clock,
  Coins,
  Gauge,
  History,
  Scale,
  ShieldAlert,
  Target,
  TrendingUpDown,
} from "lucide-react";

export const TOOL_ICONS: Record<string, LucideIcon> = {
  "lot-size": Calculator,
  "pip-value": Coins,
  margin: Scale,
  "profit-loss": TrendingUpDown,
  "risk-of-ruin": Gauge,
  "prop-firm": Target,
  "market-replay": History,
  sessions: Clock,
  "economic-calendar": CalendarClock,
  "trading-plan": ClipboardCheck,
  "broker-check": ShieldAlert,
};

/** Hub sections, in display order. */
export const TOOL_GROUPS: { title: string; hint: string; slugs: string[] }[] = [
  { title: "Size every trade", hint: "Calculators", slugs: ["lot-size", "pip-value", "margin", "profit-loss"] },
  { title: "Manage risk", hint: "Planning", slugs: ["risk-of-ruin", "prop-firm", "trading-plan", "market-replay"] },
  { title: "Know the market", hint: "Timing and safety", slugs: ["sessions", "economic-calendar", "broker-check"] },
];
