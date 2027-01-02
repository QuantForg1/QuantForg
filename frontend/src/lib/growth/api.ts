import { apiFetch } from "@/lib/api/client";

export type DemoTrial = {
  state: "available" | "active" | "ended" | "off";
  days: number;
  enabled: boolean;
  started_at?: string;
  expires_at?: string;
  days_left?: number;
  hours_left?: number;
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

export function usd(v: number): string {
  return `$${v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}
