import { apiFetch } from "@/lib/api/client";

export const tradersApi = {
  hook: () =>
    apiFetch<{ enabled: boolean; events: { id: string; title: string; body: string; received_at: string }[] }>("/hooks/me"),
  rotateHook: () => apiFetch<{ token: string; path: string }>("/hooks/me/rotate", { method: "POST" }),
  deleteHook: () => apiFetch<{ ok: boolean }>("/hooks/me", { method: "DELETE" }),
};
