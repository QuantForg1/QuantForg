import { apiFetch } from "@/lib/api/client";
import { getRuntimeApiBaseUrl } from "@/lib/env";

export type PublicTrader = {
  handle: string;
  name: string | null;
  avatar_url: string | null;
  joined: string | null;
  bio: string | null;
  account: {
    type: "demo" | "contest" | "real" | "unknown";
    broker: string | null;
    currency: string | null;
    source: "ea" | "upload";
    verified: boolean;
    last_sync_at: string | null;
  };
  window_days: number;
  stats: {
    trades: number;
    win_rate: number | null;
    profit_factor: number | null;
    return_pct: number | null;
    max_drawdown_pct: number | null;
    monthly_pct: { month: string; pct: number }[];
    curve: { t: string; v: number }[];
    net?: number;
  };
  discipline: { average_30d: number | null; streak: number; best_streak: number };
};

export type ProfileSettings = {
  handle: string;
  enabled: boolean;
  account_id: string | null;
  show_money: boolean;
  bio: string | null;
};

export const tradersApi = {
  mine: () =>
    apiFetch<{
      settings: ProfileSettings | null;
      accounts: { id: string; label: string; source: string; trade_mode: string | null; online: boolean }[];
    }>("/traders/me/profile"),
  save: (s: ProfileSettings) => apiFetch<{ settings: ProfileSettings }>("/traders/me/profile", { method: "PUT", body: s }),
  hook: () =>
    apiFetch<{ enabled: boolean; events: { id: string; title: string; body: string; received_at: string }[] }>("/hooks/me"),
  rotateHook: () => apiFetch<{ token: string; path: string }>("/hooks/me/rotate", { method: "POST" }),
  deleteHook: () => apiFetch<{ ok: boolean }>("/hooks/me", { method: "DELETE" }),
};

export async function fetchPublicTrader(handle: string): Promise<PublicTrader | null> {
  try {
    const res = await fetch(`${getRuntimeApiBaseUrl()}/traders/${encodeURIComponent(handle)}`, {
      headers: { Accept: "application/json" },
      next: { revalidate: 120 },
    });
    if (!res.ok) return null;
    return (await res.json()) as PublicTrader;
  } catch {
    return null;
  }
}

export function pctText(v: number | null | undefined): string {
  if (v == null) return "–";
  return `${v > 0 ? "+" : ""}${v.toFixed(2)}%`;
}
