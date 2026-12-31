import { apiFetch } from "@/lib/api/client";

export type EmailTemplateRow = {
  key: string;
  category: string;
  category_label: string;
  name: string;
  description: string;
  optional: boolean;
  subject: string;
};

export type EmailLogRow = {
  id: string;
  template_key: string;
  category: string;
  to_email: string;
  status: "sent" | "skipped" | "failed";
  provider_id: string | null;
  error: string | null;
  subject: string;
  created_at: string;
};

export type EmailOverview = {
  provider_configured: boolean;
  auth_hook_configured: boolean;
  auth_hook_url: string;
  templates: EmailTemplateRow[];
  stats_30d: Record<string, number>;
  recent: EmailLogRow[];
};

export type EmailPref = { key: "trading" | "product" | "marketing"; label: string; hint: string; enabled: boolean };

export const emailApi = {
  overview: () => apiFetch<EmailOverview>("/email/admin/overview"),
  render: (key: string) =>
    apiFetch<{ key: string; subject: string; preheader: string; html: string; text: string }>(
      `/email/admin/render/${encodeURIComponent(key)}`,
    ),
  sendTest: (key: string) =>
    apiFetch<{ status: string; reason: string; to: string }>("/email/admin/test", { method: "POST", body: { key } }),
  invitePreview: () =>
    apiFetch<{ ready: number; waiting: number; quiet_days: number }>("/email/admin/connect-invite"),
  inviteSend: (expected: number) =>
    apiFetch<{ sent: number; queued?: number; skipped: number; changed: boolean; ready: number }>("/email/admin/connect-invite", {
      method: "POST",
      body: { expected },
    }),
  preferences: () => apiFetch<{ preferences: EmailPref[]; always_on: string[] }>("/email/preferences"),
  setPreference: (key: EmailPref["key"], enabled: boolean) =>
    apiFetch<{ preferences: EmailPref[] }>("/email/preferences", { method: "PUT", body: { key, enabled } }),
  unsubscribeInfo: (u: string, c: string, t: string) =>
    apiFetch<{ category: string; label: string; subscribed: boolean }>(
      `/email/unsubscribe?${new URLSearchParams({ u, c, t }).toString()}`,
    ),
  unsubscribe: (body: { u: string; c: string; t: string; subscribe?: boolean }) =>
    apiFetch<{ category: string; label: string; subscribed: boolean }>("/email/unsubscribe", { method: "POST", body }),
};
