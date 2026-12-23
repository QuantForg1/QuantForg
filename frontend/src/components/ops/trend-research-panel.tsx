"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch } from "@/lib/api/client";

type Res = {
  breakout: number;
  stop_atr: number;
  trades: number;
  total_r: number;
  avg_r: number;
  profit_factor: number | null;
  max_dd_r: number;
};
type Report = {
  status: string;
  created_at?: string;
  verdict?: string;
  note?: string;
  first_bar?: string;
  last_bar?: string;
  bars?: number;
  live_settings_full_window?: Res;
  folds?: { chosen_on_train: Res; live_settings_on_test: Res }[];
};

const PATH = "/ite/reliability/trend-strategy/research";

function line(r: Res): string {
  return `N${r.breakout} / ${r.stop_atr}×ATR — ${r.trades} trades, ${r.total_r >= 0 ? "+" : ""}${r.total_r}R, PF ${r.profit_factor ?? "—"}, max DD ${r.max_dd_r}R`;
}

/** Monthly walk-forward report. Research only: it never changes a setting. */
export function TrendResearchPanel() {
  const qc = useQueryClient();
  const q = useQuery({
    queryKey: ["ite", "trend-research"],
    queryFn: () => apiFetch<{ report: Report | null }>(PATH),
    retry: 1,
  });
  const run = useMutation({
    mutationFn: () => apiFetch<{ report: Report }>(`${PATH}/run`, { method: "POST" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["ite", "trend-research"] }),
  });
  const r = q.data?.report;
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between gap-2">
        <CardTitle>Monthly research (walk-forward)</CardTitle>
        {r?.verdict ? (
          <Badge tone={r.verdict.startsWith("KEEP") ? "success" : "warning"}>
            {r.verdict.split(":")[0]}
          </Badge>
        ) : null}
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        <p className="text-xs text-[var(--fg-muted)]">
          Every 30 days the robot re-tests its breakout length and stop on the latest H1 bars and
          checks the live settings on data the test never saw. It reports only; nothing changes
          without you.
        </p>
        {q.isLoading ? <p>Loading…</p> : null}
        {q.isError ? <p className="text-[var(--fg-muted)]">Not available right now.</p> : null}
        {q.isSuccess && !r ? (
          <p className="text-[var(--fg-muted)]">No report yet. The first one runs automatically.</p>
        ) : null}
        {r && r.status === "OK" ? (
          <div className="space-y-2">
            <p className="font-medium">{r.verdict}</p>
            <p className="text-xs text-[var(--fg-muted)]">
              {r.bars} H1 bars, {r.first_bar?.slice(0, 10)} → {r.last_bar?.slice(0, 10)}
              {r.created_at ? ` · run ${new Date(r.created_at).toLocaleString()}` : ""}
            </p>
            {r.live_settings_full_window ? (
              <p>Live settings, whole window: {line(r.live_settings_full_window)}</p>
            ) : null}
            {(r.folds ?? []).map((f, i) => (
              <div key={i} className="rounded-md border border-[var(--border)] p-2 text-xs">
                <p className="font-medium">Test period {i + 1}</p>
                <p>Best on the past: {line(f.chosen_on_train)}</p>
                <p>Live settings: {line(f.live_settings_on_test)}</p>
              </div>
            ))}
            <p className="text-xs text-[var(--fg-muted)]">{r.note}</p>
          </div>
        ) : null}
        {r && r.status !== "OK" ? <p>Not enough data for a report ({r.status}).</p> : null}
        <Button size="sm" disabled={run.isPending} onClick={() => run.mutate()}>
          {run.isPending ? "Running…" : "Run now"}
        </Button>
        {run.isError ? (
          <p className="text-xs text-[var(--danger)]">Could not run: market data unavailable.</p>
        ) : null}
      </CardContent>
    </Card>
  );
}
