import { apiFetch } from "@/lib/api/client";
import { getRuntimeApiBaseUrl } from "@/lib/env";

export type CopyFollower = {
  id: string;
  label: string;
  enabled: boolean;
  risk_pct: number;
  max_lot: number;
  daily_loss_pct: number;
  live_acknowledged: boolean;
  live_ack_at: string | null;
  login: string | null;
  server: string | null;
  company: string | null;
  currency: string | null;
  trade_mode: "demo" | "real" | null;
  balance: number | null;
  equity: number | null;
  ea_version: string | null;
  last_seen_at: string | null;
  online: boolean;
  created_at: string;
  copy_state?: { allowed: boolean; reason: string; message: string };
};

export type CopySignal = {
  id: string;
  symbol: string;
  side: "BUY" | "SELL";
  entry: number | null;
  sl: number | null;
  tp: number | null;
  status: "open" | "closed";
  close_reason: string | null;
  test: boolean;
  created_at: string;
  closed_at: string | null;
  age_s: number;
};

export type CopyExecution = {
  id: string;
  account: string | null;
  follower_id: string;
  signal_id: string;
  symbol: string | null;
  side: "BUY" | "SELL" | null;
  action: "open" | "modify" | "close" | "skip" | "error";
  status: string;
  ticket: string | null;
  lots: number | null;
  price: number | null;
  message: string | null;
  at: string;
};

export type CopyStatus = {
  copy_enabled: boolean;
  live_open: boolean;
  followers: CopyFollower[];
  signals: CopySignal[];
  confirmation_phrase: string;
  limits: {
    risk_pct: [number, number];
    daily_loss_pct: [number, number];
    max_lot: [number, number];
    max_accounts: number;
  };
};

export type CopyControl = {
  enabled: boolean;
  live_enabled: boolean;
  changed_by?: string | null;
  updated_at?: string | null;
};

export type CopyOverview = {
  control: CopyControl;
  stats: { followers: number; online: number; real_accounts: number; live_acknowledged: number };
  signals: CopySignal[];
  confirmation_phrase: string;
};

export type FollowerEdit = Partial<Pick<CopyFollower, "label" | "enabled" | "risk_pct" | "max_lot" | "daily_loss_pct">>;

export const copyApi = {
  status: () => apiFetch<CopyStatus>("/copy/status"),
  create: (label: string) =>
    apiFetch<{ follower: CopyFollower; key: string }>("/copy/followers", { method: "POST", body: { label } }),
  edit: (id: string, body: FollowerEdit) =>
    apiFetch<{ follower: CopyFollower }>(`/copy/followers/${id}`, { method: "PATCH", body }),
  allowLive: (id: string, phrase: string) =>
    apiFetch<{ follower: CopyFollower }>(`/copy/followers/${id}/live`, {
      method: "POST",
      body: { confirmation_phrase: phrase },
    }),
  stopLive: (id: string) => apiFetch<{ follower: CopyFollower }>(`/copy/followers/${id}/live`, { method: "DELETE" }),
  rotate: (id: string) => apiFetch<{ key: string }>(`/copy/followers/${id}/rotate-key`, { method: "POST" }),
  remove: (id: string) => apiFetch<{ ok: boolean }>(`/copy/followers/${id}`, { method: "DELETE" }),
  executions: () => apiFetch<{ executions: CopyExecution[] }>("/copy/executions?limit=100"),
  // Owner
  overview: () => apiFetch<CopyOverview>("/copy/admin/overview"),
  setControl: (body: { enabled?: boolean; live_enabled?: boolean; confirmation_phrase?: string }) =>
    apiFetch<{ control: CopyControl }>("/copy/admin/control", { method: "POST", body }),
  testSignal: (body: { side: "BUY" | "SELL"; entry: number; sl: number; tp: number }) =>
    apiFetch<{ signal: CopySignal }>("/copy/admin/test-signal", { method: "POST", body }),
  closeSignal: (id: string) => apiFetch<{ ok: boolean }>(`/copy/admin/signals/${id}/close`, { method: "POST" }),
};

export function copyEaUrl(): string {
  return `${getRuntimeApiBaseUrl()}/copy/ea`;
}

export function copyServerOrigin(): string {
  return getRuntimeApiBaseUrl().replace(/\/api\/v1\/?$/, "");
}

export function fmtPrice(v: number | null | undefined): string {
  if (v == null || !Number.isFinite(v)) return "—";
  return v.toFixed(2);
}

export function ago(iso: string | null | undefined): string {
  if (!iso) return "never";
  const s = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
  if (s < 60) return `${Math.round(s)}s ago`;
  if (s < 3600) return `${Math.round(s / 60)} min ago`;
  if (s < 86400) return `${Math.round(s / 3600)} h ago`;
  return `${Math.round(s / 86400)} d ago`;
}
