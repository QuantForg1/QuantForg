import { apiFetch } from "@/lib/api/client";

export type Plan = {
  max_risk_pct: number;
  max_trades_per_day: number;
  daily_stop_pct: number;
  require_sl: boolean;
  cooldown_min: number;
};

export type DayScore = {
  date: string;
  trades: number;
  net: number;
  wins: number;
  score: number;
  broken: { id: string; text: string }[];
};

export type HabitsOverview = {
  timezone: string;
  plan: Plan;
  plan_saved: boolean;
  linked: boolean;
  today: DayScore | null;
  streak: number;
  best_streak: number;
  average_30d: number | null;
  days: DayScore[];
  badges: { id: string; name: string; hint: string; earned: boolean }[];
  streak_min_score: number;
};

export type ReportPrefs = {
  daily: boolean;
  weekly: boolean;
  language: string;
  hour: number;
  languages: Record<string, string>;
};

export type TraderReport = {
  id?: string;
  kind: "daily" | "weekly";
  period: string;
  from: string;
  to: string;
  currency: string;
  stats: {
    trades: number;
    net: number;
    win_rate: number | null;
    avg_win: number | null;
    avg_loss: number | null;
    best: number | null;
    worst: number | null;
    by_symbol: Record<string, number>;
  };
  score: number | null;
  streak: number;
  broken: { id: string; text: string; days: number }[];
  coach: string | null;
  created_at?: string;
};

export const habitsApi = {
  overview: () => apiFetch<HabitsOverview>("/habits"),
  savePlan: (plan: Plan) => apiFetch<HabitsOverview>("/habits/plan", { method: "PUT", body: plan }),
  prefs: () => apiFetch<ReportPrefs>("/habits/report-prefs"),
  savePrefs: (p: Partial<Omit<ReportPrefs, "languages">>) =>
    apiFetch<ReportPrefs>("/habits/report-prefs", { method: "PUT", body: p }),
  reports: () => apiFetch<{ reports: TraderReport[] }>("/habits/reports"),
  preview: (kind: "daily" | "weekly") =>
    apiFetch<{ report: TraderReport | null }>(`/habits/reports/${kind}`, { method: "POST" }),
};

export function scoreTone(score: number | null | undefined): string {
  if (score == null) return "var(--fg-subtle)";
  if (score >= 80) return "var(--success)";
  if (score >= 60) return "var(--warning)";
  return "var(--danger)";
}
