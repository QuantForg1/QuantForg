import { apiFetch } from "@/lib/api/client";
import { getAccessToken } from "@/lib/auth/session";
import { getRuntimeApiBaseUrl } from "@/lib/env";

export type ConnectAccount = {
  id: string;
  label: string;
  /** "broker": connected on the Broker page. The others are older links. */
  source: "broker" | "ea" | "upload" | "direct";
  login: string | null;
  server: string | null;
  company: string | null;
  currency: string | null;
  trade_mode: "demo" | "contest" | "real" | null;
  balance: number | null;
  equity: number | null;
  margin: number | null;
  floating: number | null;
  day_start_balance: number | null;
  positions: {
    ticket: string;
    symbol: string;
    side: "buy" | "sell";
    volume: number | null;
    open_price: number | null;
    sl: number | null;
    tp: number | null;
    profit: number | null;
    open_time: string;
  }[];
  last_sync_at: string | null;
  online: boolean;
  created_at: string;
  sync_status?: "connecting" | "ok" | "error" | "auth_failed" | "broker_offline" | "paused" | "disconnected" | null;
  sync_error?: string | null;
};

/** Read live, as opposed to an uploaded report or an account since disconnected. */
export function isConnected(a: ConnectAccount): boolean {
  return a.source !== "upload" && a.sync_status !== "disconnected";
}

export type JournalTrade = {
  id: string;
  account_id: string;
  ticket: string;
  symbol: string;
  side: "buy" | "sell";
  volume: number | null;
  open_time: string;
  open_price: number | null;
  close_time: string;
  close_price: number | null;
  sl: number | null;
  tp: number | null;
  commission: number;
  swap: number;
  profit: number;
  net: number;
  note: string | null;
  tags: string[];
};

export type Group = { key: string; trades: number; net: number; win_rate: number };

export type JournalStats =
  | { trades: 0 }
  | {
      trades: number;
      net: number;
      win_rate: number;
      avg_win: number;
      avg_loss: number;
      profit_factor: number | null;
      expectancy: number;
      best: number;
      worst: number;
      max_drawdown: number;
      worst_losing_streak: number;
      long: Group[];
      by_symbol: Group[];
      by_session: Group[];
      by_weekday: Group[];
      daily: { date: string; net: number }[];
      curve: { t: string; v: number }[];
    };

export type PropStatus = {
  state:
    | "waiting"
    | "active"
    | "passed"
    | "target_reached_need_days"
    | "breached_daily"
    | "breached_max"
    | "account_removed";
  message?: string;
  balance?: number;
  equity?: number;
  day_start_balance?: number;
  daily_limit?: number;
  daily_used?: number;
  daily_used_pct?: number;
  daily_room?: number;
  max_limit?: number;
  max_floor?: number;
  max_used?: number;
  max_used_pct?: number;
  max_room?: number;
  target?: number;
  profit?: number;
  target_pct_done?: number | null;
  trading_days?: number;
  min_days?: number;
};

export type PropChallenge = {
  id: string;
  account_id: string;
  name: string;
  size: number;
  target_pct: number;
  daily_loss_pct: number;
  max_loss_pct: number;
  drawdown: "static" | "trailing";
  min_days: number;
  start_date: string;
  status: PropStatus;
  account: ConnectAccount | null;
};

export type PropPreset = {
  id: string;
  name: string;
  target_pct: number;
  daily_loss_pct: number;
  max_loss_pct: number;
  drawdown: "static" | "trailing";
  min_days: number;
};

export const connectApi = {
  directStatus: () => apiFetch<{ available: boolean; max_accounts: number }>("/connect/direct/status"),
  linkDirect: (body: { label: string; login: string; password: string; server: string }) =>
    apiFetch<{ account: ConnectAccount }>("/connect/direct", { method: "POST", body, timeoutMs: 120_000 }),
  resync: (id: string) =>
    apiFetch<{ status: string; account: ConnectAccount }>(`/connect/accounts/${id}/resync`, { method: "POST", timeoutMs: 120_000 }),
  accounts: () => apiFetch<{ accounts: ConnectAccount[] }>("/connect/accounts"),
  create: (label: string) =>
    apiFetch<{ account: ConnectAccount; key: string | null }>("/connect/accounts", {
      method: "POST",
      body: { label },
    }),
  rename: (id: string, label: string) =>
    apiFetch<{ ok: boolean }>(`/connect/accounts/${id}`, { method: "PATCH", body: { label } }),
  rotate: (id: string) =>
    apiFetch<{ key: string }>(`/connect/accounts/${id}/rotate-key`, { method: "POST" }),
  remove: (id: string) => apiFetch<{ ok: boolean }>(`/connect/accounts/${id}`, { method: "DELETE" }),
  trades: (accountId: string | null, days: number) =>
    apiFetch<{ trades: JournalTrade[]; stats: JournalStats }>(
      `/connect/trades?days=${days}${accountId ? `&account_id=${encodeURIComponent(accountId)}` : ""}`,
    ),
  editTrade: (id: string, note: string | null, tags: string[]) =>
    apiFetch<{ ok: boolean }>(`/connect/trades/${id}`, { method: "PATCH", body: { note, tags } }),
  coach: (accountId: string | null, days: number) =>
    apiFetch<{ review: string; trades_reviewed: number }>("/connect/coach", {
      method: "POST",
      body: { account_id: accountId, days },
    }),
  propPresets: () => apiFetch<{ presets: PropPreset[] }>("/connect/prop/presets", { auth: false }),
  prop: () => apiFetch<{ challenges: PropChallenge[] }>("/connect/prop"),
  createProp: (body: Record<string, unknown>) =>
    apiFetch<PropChallenge>("/connect/prop", { method: "POST", body }),
  removeProp: (id: string) => apiFetch<{ ok: boolean }>(`/connect/prop/${id}`, { method: "DELETE" }),
};

export type ImportResult = {
  account_id: string;
  found: number;
  added: number;
  duplicates: number;
  skipped: number;
  format: string;
};

/** Multipart upload of an MT5 report or CSV (apiFetch only sends JSON). */
export async function importStatement(file: File, accountId?: string | null): Promise<ImportResult> {
  const form = new FormData();
  form.append("file", file);
  if (accountId) form.append("account_id", accountId);
  const token = getAccessToken();
  const res = await fetch(`${getRuntimeApiBaseUrl()}/connect/import`, {
    method: "POST",
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    body: form,
  });
  const data = (await res.json().catch(() => ({}))) as { detail?: unknown } & Partial<ImportResult>;
  if (!res.ok) {
    const detail = typeof data.detail === "string" ? data.detail : "The file could not be imported.";
    throw new Error(detail);
  }
  return data as ImportResult;
}

export function eaDownloadUrl(): string {
  return `${getRuntimeApiBaseUrl()}/connect/ea`;
}

export function apiServerOrigin(): string {
  return getRuntimeApiBaseUrl().replace(/\/api\/v1\/?$/, "");
}

export function fmtMoney(v: number | null | undefined, ccy?: string | null, digits = 2): string {
  if (v == null || !Number.isFinite(v)) return "—";
  const code = ccy && /^[A-Z]{3}$/.test(ccy) ? ccy : "USD";
  try {
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: code,
      maximumFractionDigits: digits,
      minimumFractionDigits: digits,
    }).format(v);
  } catch {
    return `${v.toFixed(digits)} ${code}`;
  }
}

export function signed(v: number, ccy?: string | null): string {
  return `${v > 0 ? "+" : ""}${fmtMoney(v, ccy)}`;
}
