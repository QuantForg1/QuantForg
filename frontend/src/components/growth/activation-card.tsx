"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BookOpen, Bot, Check, ChevronRight, LineChart, Trophy, X } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { growthApi, type Onboarding } from "@/lib/growth/api";
import { cn } from "@/lib/utils";
import { useAuth } from "@/providers/auth-provider";

const GOAL_ICON: Record<string, typeof BookOpen> = {
  learn: BookOpen,
  signals: LineChart,
  robot: Bot,
  prop: Trophy,
};

const GOAL_HINT: Record<string, string> = {
  learn: "Free courses, tools and a journal",
  signals: "Gold trade ideas and alerts",
  robot: "Watch it on a demo account first",
  prop: "Stay inside challenge limits",
};

/**
 * First-run card: the customer picks a goal, then sees 4 steps read from
 * what they have actually done.
 *
 * On Overview it greets a new customer once: it is marked as seen on the server
 * as soon as it is shown, so a refresh, another page or another device never
 * brings it back. Skip closes it. The Get started page (`always`) keeps it.
 */
export function ActivationCard({
  className,
  always = false,
}: {
  className?: string;
  always?: boolean;
}) {
  const qc = useQueryClient();
  const { user } = useAuth();
  const key = ["growth", "onboarding", user?.id];
  const q = useQuery({ queryKey: key, queryFn: growthApi.onboarding, retry: false, staleTime: 30_000 });
  const setGoal = useMutation({
    mutationFn: growthApi.setGoal,
    onSuccess: (d) => qc.setQueryData<Onboarding>(key, d),
    onError: (e: Error) => toast.error(e.message),
  });
  const propTool = useMutation({ mutationFn: growthApi.markPropTool });

  const d = q.data;
  // Decided once per visit to the page; marking it as seen does not close it.
  const [open, setOpen] = useState<boolean | null>(null);
  if (!always && open === null && d) setOpen(d.welcome === true && !d.complete);

  const userId = user?.id;
  useEffect(() => {
    if (!open) return;
    qc.setQueryData<Onboarding>(["growth", "onboarding", userId], (old) => (old ? { ...old, welcome: false } : old));
    growthApi.markWelcomed().catch(() => undefined);
  }, [open, qc, userId]);

  if (!d || !(always || open)) return null;
  const close = always ? null : (
    <Button
      type="button"
      variant="ghost"
      size="sm"
      className="-mr-2 -mt-2 shrink-0"
      onClick={() => {
        setOpen(false);
        toast("You can open Get started again from Support.");
      }}
    >
      {d.goal ? "Close" : "Skip"}
      <X className="h-4 w-4" aria-hidden />
    </Button>
  );

  if (!d.goal) {
    return (
      <section aria-label="Choose your goal" className={cn("qf-overview-panel p-4 sm:p-5", className)}>
        <div className="flex items-start justify-between gap-3">
          <h2 className="text-base font-semibold text-[var(--fg)] sm:text-lg">What do you want from QuantForg?</h2>
          {close}
        </div>
        <p className="mt-1 text-sm text-[var(--fg-muted)]">Pick one to see your first four steps.</p>
        <div className="mt-4 grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
          {d.goals.map((g) => {
            const Icon = GOAL_ICON[g.key] ?? BookOpen;
            return (
              <button
                key={g.key}
                type="button"
                disabled={setGoal.isPending}
                onClick={() => setGoal.mutate(g.key)}
                className="group flex items-start gap-3 rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--surface)] p-3 text-left transition-colors hover:border-[var(--accent)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--accent)] disabled:opacity-60"
              >
                <span className="qf-overview-icon qf-overview-icon-sm mt-0.5" aria-hidden>
                  <Icon className="h-4 w-4" />
                </span>
                <span className="min-w-0">
                  <span className="block text-sm font-semibold text-[var(--fg)]">{g.label}</span>
                  <span className="mt-0.5 block text-xs leading-5 text-[var(--fg-muted)]">
                    {GOAL_HINT[g.key]}
                  </span>
                </span>
              </button>
            );
          })}
        </div>
      </section>
    );
  }

  const goalLabel = d.goals.find((g) => g.key === d.goal)?.label ?? "";
  const pct = d.total ? Math.round((100 * d.done) / d.total) : 0;
  return (
    <section aria-label="Your first steps" className={cn("qf-overview-panel p-4 sm:p-5", className)}>
      <div
        className={cn(
          "flex gap-3",
          always ? "flex-col sm:flex-row sm:items-end sm:justify-between" : "items-start justify-between",
        )}
      >
        <div>
          <p className="text-sm text-[var(--fg-muted)]">{goalLabel}</p>
          <h2 className="mt-0.5 text-base font-semibold text-[var(--fg)] sm:text-lg">
            {d.complete ? "All first steps done" : `${d.done} of ${d.total} first steps done`}
          </h2>
        </div>
        {/* On the first visit the card stays simple: close it, or follow a step. */}
        {close ?? (
        <label className="flex items-center gap-2 text-xs text-[var(--fg-muted)]">
          Change goal
          <select
            value={d.goal}
            onChange={(e) => setGoal.mutate(e.target.value)}
            className="rounded-md border border-[var(--border)] bg-[var(--surface)] px-2 py-1 text-xs text-[var(--fg)]"
          >
            {d.goals.map((g) => (
              <option key={g.key} value={g.key}>
                {g.label}
              </option>
            ))}
          </select>
        </label>
        )}
      </div>
      <div
        className="mt-3 h-1.5 w-full overflow-hidden rounded-full bg-[var(--surface-2,var(--border))]"
        role="progressbar"
        aria-valuenow={pct}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label="First steps progress"
      >
        <div className="h-full rounded-full bg-[var(--accent)] transition-all" style={{ width: `${pct}%` }} />
      </div>
      <ol className="mt-4 grid gap-2 lg:grid-cols-2">
        {d.steps.map((s) => {
          const isNext = d.next?.key === s.key;
          return (
            <li key={s.key}>
              <Link
                href={s.href}
                onClick={() => (s.key === "prop_tool" && !s.done ? propTool.mutate() : undefined)}
                className={cn(
                  "flex items-center gap-3 rounded-[var(--radius-os)] border p-3 transition-colors hover:border-[var(--accent)]",
                  isNext ? "border-[var(--accent)]/60 bg-[var(--accent-soft)]" : "border-[var(--border)] bg-[var(--surface)]",
                )}
              >
                <span
                  aria-hidden
                  className={cn(
                    "flex h-6 w-6 shrink-0 items-center justify-center rounded-full border text-xs",
                    s.done
                      ? "border-[var(--accent)] bg-[var(--accent)] text-[var(--accent-fg,#04121A)]"
                      : "border-[var(--border)] text-[var(--fg-subtle)]",
                  )}
                >
                  {s.done ? <Check className="h-3.5 w-3.5" /> : null}
                </span>
                <span className="min-w-0 flex-1">
                  <span className={cn("block text-sm font-medium", s.done ? "text-[var(--fg-muted)] line-through" : "text-[var(--fg)]")}>
                    {s.title}
                  </span>
                  <span className="mt-0.5 block text-xs leading-5 text-[var(--fg-muted)]">{s.detail}</span>
                </span>
                {!s.done ? <ChevronRight className="h-4 w-4 shrink-0 text-[var(--fg-subtle)]" aria-hidden /> : null}
              </Link>
            </li>
          );
        })}
      </ol>
      {always && d.next ? (
        <div className="mt-4">
          <Button asChild size="sm">
            <Link
              href={d.next.href}
              onClick={() => (d.next?.key === "prop_tool" ? propTool.mutate() : undefined)}
            >
              Next: {d.next.title}
            </Link>
          </Button>
        </div>
      ) : null}
    </section>
  );
}
