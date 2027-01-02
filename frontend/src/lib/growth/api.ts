import { apiFetch } from "@/lib/api/client";
import { getRuntimeApiBaseUrl } from "@/lib/env";

export type DemoTrial = {
  state: "available" | "active" | "ended" | "off";
  days: number;
  enabled: boolean;
  started_at?: string;
  expires_at?: string;
  days_left?: number;
  hours_left?: number;
};

export type CompetitionRow = {
  rank: number | null;
  display_name: string;
  return_pct: number;
  trades: number;
  max_drawdown_pct: number;
  status: "ranked" | "needs_trades" | "disqualified_drawdown" | "not_demo" | "account_removed";
};

export type Competition = {
  month: string;
  starts_at: string;
  ends_at: string;
  live: boolean;
  open_for_entries: boolean;
  entries: number;
  rules: { min_trades: number; max_drawdown_pct: number; join_closes_days_before_end: number };
  rows: CompetitionRow[];
  enabled?: boolean;
};

export type CompetitionMe = {
  month: string;
  joined: boolean;
  display_name: string | null;
  account_id: string | null;
  result: Omit<CompetitionRow, never> | null;
  eligible_accounts: { id: string; label: string; login: string | null; online: boolean }[];
};

export type AffiliateDashboard = {
  joined: boolean;
  tier?: "affiliate" | "educator";
  students?: { signed_up: number; paying: number };
  status: string | null;
  payout_method: string | null;
  payout_destination: string | null;
  methods: Record<string, string>;
  rate_pct: number;
  hold_days: number;
  min_payout_usd: number;
  balances: { pending: number; available: number; requested: number; paid: number; lifetime: number };
  commissions: {
    id: string;
    amount_usd: number;
    rate_pct: number;
    commission_usd: number;
    status: string;
    available_at: string;
    created_at: string;
  }[];
  payouts: {
    id: string;
    amount_usd: number;
    status: "requested" | "paid" | "rejected";
    payout_method: string;
    requested_at: string;
    processed_at: string | null;
    note: string | null;
  }[];
};

export type AffiliateAdmin = {
  affiliates: number;
  accounts?: {
    user_id: string;
    email: string | null;
    status: "active" | "suspended";
    tier: "affiliate" | "educator";
    custom_rate_pct: number | null;
    students: { signed_up: number; paying: number };
  }[];
  rate_pct: number;
  payouts: {
    id: string;
    user_id: string;
    email: string | null;
    amount_usd: number;
    payout_method: string;
    payout_destination: string;
    status: "requested" | "paid" | "rejected";
    requested_at: string;
    note: string | null;
  }[];
};

export type OnboardingStep = {
  key: string;
  title: string;
  detail: string;
  href: string;
  done: boolean;
};

export type Onboarding = {
  goal: "learn" | "signals" | "robot" | "prop" | null;
  goals: { key: string; label: string }[];
  steps: OnboardingStep[];
  done: number;
  total: number;
  complete: boolean;
  next: OnboardingStep | null;
  /** True only until the first-visit card has been shown once. */
  welcome?: boolean;
};

export type ActivationFunnel = {
  days: number;
  stages: { key: string; label: string; count: number; pct_of_signups: number }[];
  goals: { key: string; label: string; count: number }[];
  extras?: { key: string; label: string; count: number }[];
  biggest_drop?: { from: string; to: string; lost: number; pct: number } | null;
  waiting?: {
    email: string;
    name: string;
    signed_up: string;
    last_sign_in: string | null;
    stopped_at: string;
  }[];
};

export const growthApi = {
  onboarding: () => apiFetch<Onboarding>("/growth/onboarding"),
  setGoal: (goal: string) =>
    apiFetch<Onboarding>("/growth/onboarding", { method: "PUT", body: { goal } }),
  markWelcomed: () => apiFetch<{ ok: boolean }>("/growth/onboarding/seen", { method: "POST" }),
  markPropTool: () =>
    apiFetch<{ ok: boolean }>("/growth/onboarding/prop-tool", { method: "POST" }),
  trials: () =>
    apiFetch<{
      days: number;
      trials: {
        user_id: string;
        email: string;
        started_at: string;
        expires_at: string;
        account: string;
        paid: boolean;
      }[];
    }>("/growth/admin/trials"),
  funnel: (days: number) => apiFetch<ActivationFunnel>(`/growth/admin/funnel?days=${days}`),
  trial: () => apiFetch<DemoTrial>("/growth/demo-trial"),
  startTrial: () => apiFetch<DemoTrial>("/growth/demo-trial/start", { method: "POST" }),
  competition: () => apiFetch<Competition>("/growth/competitions/current"),
  competitionMonth: (month: string) => apiFetch<Competition>(`/growth/competitions/${month}`),
  competitionMe: () => apiFetch<CompetitionMe>("/growth/competitions/me"),
  joinCompetition: (account_id: string, display_name: string) =>
    apiFetch<{ ok: boolean }>("/growth/competitions/join", {
      method: "POST",
      body: { account_id, display_name },
    }),
  leaveCompetition: () => apiFetch<{ ok: boolean }>("/growth/competitions/entry", { method: "DELETE" }),
  affiliate: () => apiFetch<AffiliateDashboard>("/growth/affiliate"),
  joinAffiliate: (payout_method: string, payout_destination: string) =>
    apiFetch<AffiliateDashboard>("/growth/affiliate/join", {
      method: "POST",
      body: { payout_method, payout_destination },
    }),
  requestPayout: () => apiFetch<AffiliateDashboard>("/growth/affiliate/payout", { method: "POST" }),
  affiliateAdmin: () => apiFetch<AffiliateAdmin>("/growth/affiliate/admin"),
  setAffiliate: (userId: string, body: { tier: string; custom_rate_pct: number | null; status: string }) =>
    apiFetch<{ ok: boolean }>(`/growth/affiliate/admin/accounts/${userId}`, { method: "POST", body }),
  setPayout: (id: string, status: "paid" | "rejected", note: string | null) =>
    apiFetch<{ ok: boolean }>(`/growth/affiliate/admin/payouts/${id}`, {
      method: "POST",
      body: { status, note },
    }),
};

/** Public leaderboard fetch for server components and the logged-out page. */
export async function fetchPublicCompetition(month?: string): Promise<Competition | null> {
  try {
    const base = getRuntimeApiBaseUrl();
    const res = await fetch(`${base}/growth/competitions/${month ?? "current"}`, {
      headers: { Accept: "application/json" },
      cache: "no-store",
    });
    if (!res.ok) return null;
    return (await res.json()) as Competition;
  } catch {
    return null;
  }
}

export function monthLabel(month: string): string {
  const [y, m] = month.split("-").map(Number);
  if (!y || !m) return month;
  return new Date(Date.UTC(y, m - 1, 1)).toLocaleDateString("en-US", {
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
}

export function pct(v: number): string {
  return `${v > 0 ? "+" : ""}${v.toFixed(2)}%`;
}

export function usd(v: number): string {
  return `$${v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}
