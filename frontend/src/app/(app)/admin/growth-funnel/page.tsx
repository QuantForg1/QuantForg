"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { DeskError, DeskSkeleton } from "@/components/desk/primitives";
import { PageHeader } from "@/components/layout/page-header";
import { Card, CardContent } from "@/components/ui/card";
import { growthApi } from "@/lib/growth/api";
import { cn } from "@/lib/utils";

const RANGES = [7, 30, 90, 3650] as const;

function rangeLabel(d: number) {
  return d >= 3650 ? "All time" : `${d} days`;
}

export default function AdminGrowthFunnelPage() {
  const [days, setDays] = useState<number>(30);
  const q = useQuery({
    queryKey: ["growth-funnel", days],
    queryFn: () => growthApi.funnel(days),
    retry: false,
    refetchInterval: 60_000,
  });
  const d = q.data;
  const top = d?.stages[0]?.count ?? 0;

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Customers"
        title="Activation funnel"
        description="How many customers who signed up in the period went on to each first step. Read from stored data; owner and admin accounts are excluded."
        actions={
          <div className="flex gap-1 rounded-md border border-[var(--border)] p-1" role="group" aria-label="Period">
            {RANGES.map((r) => (
              <button
                key={r}
                type="button"
                onClick={() => setDays(r)}
                aria-pressed={days === r}
                className={cn(
                  "rounded px-2.5 py-1 text-xs",
                  days === r ? "bg-[var(--accent)] text-[#04121A]" : "text-[var(--fg-muted)] hover:text-[var(--fg)]",
                )}
              >
                {rangeLabel(r)}
              </button>
            ))}
          </div>
        }
      />

      {q.isLoading ? <DeskSkeleton /> : null}
      {q.isError ? <DeskError message={(q.error as Error).message} /> : null}

      {d ? (
        <>
          <Card>
            <CardContent className="space-y-3 p-4 sm:p-5">
              {d.stages.map((s, i) => {
                const prev = i > 0 ? d.stages[i - 1].count : 0;
                const width = top && s.count ? Math.max(2, (100 * s.count) / top) : 0;
                return (
                  <div key={s.key}>
                    <div className="flex items-baseline justify-between gap-3 text-sm">
                      <span className="text-[var(--fg)]">{s.label}</span>
                      <span className="tabular-nums text-[var(--fg-muted)]">
                        <span className="font-semibold text-[var(--fg)]">{s.count}</span>
                        {i > 0 ? ` · ${s.pct_of_signups}% of sign-ups` : ""}
                        {i > 1 && prev ? ` · ${Math.round((100 * s.count) / prev)}% of previous` : ""}
                      </span>
                    </div>
                    <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-[var(--border)]">
                      <div className="h-full rounded-full bg-[var(--accent)]" style={{ width: `${width}%` }} />
                    </div>
                  </div>
                );
              })}
              {top === 0 ? (
                <p className="text-sm text-[var(--fg-muted)]">No sign-ups in this period.</p>
              ) : null}
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-4 sm:p-5">
              <h2 className="text-sm font-semibold text-[var(--fg)]">Goals customers picked</h2>
              <ul className="mt-3 grid gap-2 sm:grid-cols-4">
                {d.goals.map((g) => (
                  <li key={g.key} className="rounded-md border border-[var(--border)] p-3">
                    <p className="text-xs text-[var(--fg-muted)]">{g.label}</p>
                    <p className="mt-1 text-xl font-semibold tabular-nums text-[var(--fg)]">{g.count}</p>
                  </li>
                ))}
              </ul>
              <p className="mt-3 text-xs text-[var(--fg-muted)]">
                Customers pick a goal on their dashboard. Onboarding emails on day 1, 3 and 7 name each customer&apos;s next step;
                switch them on or off under “First-week onboarding emails” in the admin control settings.
              </p>
            </CardContent>
          </Card>
        </>
      ) : null}
    </div>
  );
}
