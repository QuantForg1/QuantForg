"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Clock } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Switch } from "@/components/ui/switch";
import { apiFetch } from "@/lib/api/client";
import { cn } from "@/lib/utils";

type Prefs = {
  enabled: boolean;
  sessions: string[];
  minutes_before: number;
  options: { sessions: { id: string; label: string; opens_utc: string }[]; minutes: number[] };
};

const PATH = "/notifications/session-alerts";

function localTime(utc: string) {
  const [h, m] = utc.split(":").map(Number);
  const d = new Date();
  d.setUTCHours(h, m, 0, 0);
  return d.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
}

/** Reminder before the Tokyo, London and New York opens (phone + Telegram when linked). */
export function SessionAlertsCard() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["session-alerts"], queryFn: () => apiFetch<Prefs>(PATH), retry: 1 });
  const save = useMutation({
    mutationFn: (p: Pick<Prefs, "enabled" | "sessions" | "minutes_before">) => apiFetch<Prefs>(PATH, { method: "PUT", body: p }),
    onSuccess: (data) => qc.setQueryData(["session-alerts"], data),
  });
  const p = q.data;
  const update = (patch: Partial<Pick<Prefs, "enabled" | "sessions" | "minutes_before">>) => {
    if (!p) return;
    save.mutate({ enabled: p.enabled, sessions: p.sessions, minutes_before: p.minutes_before, ...patch });
  };
  const toggle = (id: string) => {
    if (!p) return;
    const next = p.sessions.includes(id) ? p.sessions.filter((x) => x !== id) : [...p.sessions, id];
    if (next.length) update({ sessions: next });
  };
  const chip = (on: boolean) =>
    cn(
      "h-9 rounded-full border px-3.5 text-xs font-medium transition-colors",
      on ? "border-[var(--accent)] bg-[var(--accent)]/15 text-[var(--accent)]" : "border-[var(--border)] text-[var(--fg-muted)] hover:text-[var(--fg)]",
    );

  return (
    <Card className="mb-4">
      <CardContent className="p-4">
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-start gap-3">
            <span className="mt-0.5 inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[color-mix(in_srgb,var(--accent)_15%,transparent)] text-[var(--accent)]">
              <Clock className="h-4 w-4" aria-hidden />
            </span>
            <div>
              <p id="session-alerts-title" className="font-medium text-[var(--fg)]">
                Session open reminders
              </p>
              <p className="text-xs leading-5 text-[var(--fg-muted)]">
                A reminder before the markets you trade open, with today&apos;s high-impact news count. Weekdays only.
              </p>
            </div>
          </div>
          <Switch
            checked={Boolean(p?.enabled)}
            disabled={!p || save.isPending}
            onCheckedChange={(enabled) => update({ enabled })}
            aria-labelledby="session-alerts-title"
          />
        </div>
        {p?.enabled ? (
          <div className="mt-4 grid gap-4 border-t border-[var(--border)] pt-4 sm:grid-cols-2">
            <div>
              <p className="mb-2 text-xs font-medium text-[var(--fg-muted)]">Sessions</p>
              <div className="flex flex-wrap gap-2">
                {p.options.sessions.map((s) => (
                  <button key={s.id} type="button" aria-pressed={p.sessions.includes(s.id)} onClick={() => toggle(s.id)} className={chip(p.sessions.includes(s.id))}>
                    {s.label} · {localTime(s.opens_utc)}
                  </button>
                ))}
              </div>
            </div>
            <div>
              <p className="mb-2 text-xs font-medium text-[var(--fg-muted)]">Remind me</p>
              <div className="flex flex-wrap gap-2">
                {p.options.minutes.map((m) => (
                  <button key={m} type="button" aria-pressed={p.minutes_before === m} onClick={() => update({ minutes_before: m })} className={chip(p.minutes_before === m)}>
                    {m === 0 ? "At the open" : `${m} min before`}
                  </button>
                ))}
              </div>
            </div>
          </div>
        ) : null}
        {save.isError ? <p className="mt-3 text-xs text-[var(--danger)]">Couldn&apos;t save. Try again.</p> : null}
      </CardContent>
    </Card>
  );
}
