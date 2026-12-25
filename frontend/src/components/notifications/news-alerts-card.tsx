"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarClock } from "lucide-react";
import Link from "next/link";
import { Card, CardContent } from "@/components/ui/card";
import { Switch } from "@/components/ui/switch";
import { apiFetch } from "@/lib/api/client";
import { cn } from "@/lib/utils";

type Prefs = {
  enabled: boolean;
  minutes_before: number;
  currencies: string[];
  allowed_minutes: number[];
  allowed_currencies: string[];
};

const PATH = "/notifications/news-alerts";

/** Alert before high-impact economic news (phone notification + Telegram when linked). */
export function NewsAlertsCard() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["news-alerts"], queryFn: () => apiFetch<Prefs>(PATH), retry: 1 });
  const save = useMutation({
    mutationFn: (p: Pick<Prefs, "enabled" | "minutes_before" | "currencies">) =>
      apiFetch<Prefs>(PATH, { method: "PUT", body: p }),
    onSuccess: (data) => qc.setQueryData(["news-alerts"], data),
  });
  const p = q.data;
  const update = (patch: Partial<Pick<Prefs, "enabled" | "minutes_before" | "currencies">>) => {
    if (!p) return;
    save.mutate({ enabled: p.enabled, minutes_before: p.minutes_before, currencies: p.currencies, ...patch });
  };
  const toggleCcy = (c: string) => {
    if (!p) return;
    const has = p.currencies.includes(c);
    const next = has ? p.currencies.filter((x) => x !== c) : [...p.currencies, c];
    if (next.length) update({ currencies: next });
  };

  return (
    <Card className="mb-4">
      <CardContent className="p-4">
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-start gap-3">
            <span className="mt-0.5 inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[color-mix(in_srgb,var(--accent)_15%,transparent)] text-[var(--accent)]">
              <CalendarClock className="h-4 w-4" aria-hidden />
            </span>
            <div>
              <p id="news-alerts-title" className="font-medium text-[var(--fg)]">
                High-impact news alerts
              </p>
              <p className="text-xs leading-5 text-[var(--fg-muted)]">
                A phone notification (and a Telegram message if linked) before events such as NFP, CPI and FOMC.{" "}
                <Link href="/economic-calendar" className="text-[var(--accent)] hover:underline">
                  See this week
                </Link>
              </p>
            </div>
          </div>
          <Switch
            checked={Boolean(p?.enabled)}
            disabled={!p || save.isPending}
            onCheckedChange={(enabled) => update({ enabled })}
            aria-labelledby="news-alerts-title"
          />
        </div>

        {p?.enabled ? (
          <div className="mt-4 grid gap-4 border-t border-[var(--border)] pt-4 sm:grid-cols-2">
            <div>
              <p className="mb-2 text-xs font-medium text-[var(--fg-muted)]">Alert me</p>
              <div className="flex flex-wrap gap-2">
                {p.allowed_minutes.map((m) => (
                  <button
                    key={m}
                    type="button"
                    aria-pressed={p.minutes_before === m}
                    onClick={() => update({ minutes_before: m })}
                    className={cn(
                      "h-9 rounded-full border px-3 text-sm",
                      p.minutes_before === m
                        ? "border-[var(--accent)] bg-[color-mix(in_srgb,var(--accent)_14%,transparent)] text-[var(--fg)]"
                        : "border-[var(--border)] text-[var(--fg-muted)] hover:text-[var(--fg)]",
                    )}
                  >
                    {m < 60 ? `${m} min before` : "1 hour before"}
                  </button>
                ))}
              </div>
            </div>
            <div>
              <p className="mb-2 text-xs font-medium text-[var(--fg-muted)]">For news about</p>
              <div className="flex flex-wrap gap-2">
                {p.allowed_currencies.map((c) => (
                  <button
                    key={c}
                    type="button"
                    aria-pressed={p.currencies.includes(c)}
                    onClick={() => toggleCcy(c)}
                    className={cn(
                      "h-9 min-w-12 rounded-full border px-3 text-sm",
                      p.currencies.includes(c)
                        ? "border-[var(--accent)] bg-[color-mix(in_srgb,var(--accent)_14%,transparent)] text-[var(--fg)]"
                        : "border-[var(--border)] text-[var(--fg-muted)] hover:text-[var(--fg)]",
                    )}
                  >
                    {c}
                  </button>
                ))}
              </div>
              <p className="mt-2 text-[11px] text-[var(--fg-subtle)]">USD news moves gold the most.</p>
            </div>
          </div>
        ) : null}
        {save.isError ? <p className="mt-2 text-xs text-[var(--danger)]">Could not save. Please try again.</p> : null}
      </CardContent>
    </Card>
  );
}
