"use client";

import { useQuery } from "@tanstack/react-query";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch } from "@/lib/api/client";

type Seg = {
  trades: number;
  win_pct: number | null;
  profit_factor: number | null;
  expectancy_r: number | null;
  expectancy_ci95: [number | null, number | null];
  avg_win_r: number | null;
  avg_loss_r: number | null;
  net_r: number;
  max_drawdown_pct_at_1pct: number;
  max_consecutive_losses: number;
  current_consecutive_losses: number;
  enough_data: boolean;
};

type HealthV2 = {
  lifecycle: { status: string; risk_scale: number; entries_allowed: boolean; resume_at: string | null };
  rolling: Seg;
  all_time: Seg;
  by_timeframe: Record<string, Seg>;
  by_session: Record<string, Seg>;
  by_regime: Record<string, Seg>;
  by_news?: Record<string, Seg>;
  execution: {
    avg_spread_at_entry: number | null;
    avg_slippage_usd_per_oz: number | null;
    measured_trades: number;
  };
  alerts: string[];
  rules: Record<string, unknown>;
};

const STATUS_TEXT: Record<string, string> = {
  INSUFFICIENT_DATA: "Not enough closed trades yet (needs 20) — no automatic decisions",
  ACTIVE: "Healthy — normal risk",
  WATCH: "Weakening (PF below 1.2) — risk halved automatically",
  PAUSE: "Deteriorated (PF < 1 or drawdown > 15%) — new entries suspended",
  PROBATION: "Cooling-off over — one trade at a time at half risk until it recovers",
};

function tone(s: string): "neutral" | "success" | "warning" | "danger" {
  if (s === "ACTIVE") return "success";
  if (s === "PAUSE") return "danger";
  if (s === "WATCH" || s === "PROBATION") return "warning";
  return "neutral";
}

function fmt(v: number | null | undefined, suffix = ""): string {
  return v == null ? "—" : `${v}${suffix}`;
}

function SegTable({ title, rows }: { title: string; rows: Record<string, Seg> }) {
  const keys = Object.keys(rows);
  return (
    <div>
      <p className="mb-1 font-medium">{title}</p>
      {keys.length === 0 ? (
        <p className="text-xs text-[var(--fg-muted)]">No closed trades yet.</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead className="text-[var(--fg-muted)]">
              <tr>
                <th className="text-left">Group</th>
                <th className="text-right">Trades</th>
                <th className="text-right">Win %</th>
                <th className="text-right">PF</th>
                <th className="text-right">Exp. R (95% CI)</th>
                <th className="text-right">Net R</th>
              </tr>
            </thead>
            <tbody>
              {keys.map((k) => {
                const s = rows[k];
                return (
                  <tr key={k} className={s.enough_data ? "" : "text-[var(--fg-muted)]"}>
                    <td>{k}</td>
                    <td className="text-right">{s.trades}</td>
                    <td className="text-right">{fmt(s.win_pct)}</td>
                    <td className="text-right">{fmt(s.profit_factor)}</td>
                    <td className="text-right">
                      {fmt(s.expectancy_r)}
                      {s.expectancy_ci95[0] != null
                        ? ` (${s.expectancy_ci95[0]}…${s.expectancy_ci95[1]})`
                        : ""}
                    </td>
                    <td className="text-right">{s.net_r}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

/** Strategy Health v2: rolling metrics, segments, lifecycle and alerts. */
export function StrategyHealthPanel() {
  const q = useQuery({
    queryKey: ["ite", "trend-strategy"],
    queryFn: () => apiFetch<{ health_v2?: HealthV2 }>("/ite/reliability/trend-strategy"),
    refetchInterval: 30_000,
    retry: 1,
  });
  const h = q.data?.health_v2;
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between gap-2">
        <CardTitle>Strategy Health</CardTitle>
        {h ? <Badge tone={tone(h.lifecycle.status)}>{h.lifecycle.status}</Badge> : null}
      </CardHeader>
      <CardContent className="space-y-4 text-sm">
        {!h && q.isError ? (
          <p className="text-[var(--fg-muted)]">
            Not available right now. It refreshes automatically every 30 seconds.
          </p>
        ) : null}
        {!h && !q.isError ? <p className="text-[var(--fg-muted)]">Loading…</p> : null}
        {h ? (
          <>
            <div>
              <p className="font-medium">{STATUS_TEXT[h.lifecycle.status] ?? h.lifecycle.status}</p>
              <p className="text-xs text-[var(--fg-muted)]">
                Risk multiplier ×{h.lifecycle.risk_scale}
                {h.lifecycle.resume_at
                  ? ` · probation from ${new Date(h.lifecycle.resume_at).toLocaleString()}`
                  : ""}
              </p>
              {h.alerts.length ? (
                <div className="mt-1 flex flex-wrap gap-1">
                  {h.alerts.map((a) => (
                    <Badge key={a} tone="warning">
                      {a}
                    </Badge>
                  ))}
                </div>
              ) : null}
            </div>
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
              {[
                ["Rolling trades", h.rolling.trades],
                ["Rolling win %", fmt(h.rolling.win_pct)],
                ["Rolling PF", fmt(h.rolling.profit_factor)],
                ["Expectancy R", fmt(h.rolling.expectancy_r)],
                ["Avg win R", fmt(h.rolling.avg_win_r)],
                ["Avg loss R", fmt(h.rolling.avg_loss_r)],
                ["Max DD (1%)", fmt(h.rolling.max_drawdown_pct_at_1pct, "%")],
                [
                  "Losses in a row",
                  `${h.rolling.current_consecutive_losses} (max ${h.rolling.max_consecutive_losses})`,
                ],
                ["Avg spread", fmt(h.execution.avg_spread_at_entry)],
                ["Avg slippage $/oz", fmt(h.execution.avg_slippage_usd_per_oz)],
                ["All-time trades", h.all_time.trades],
                ["All-time net R", h.all_time.net_r],
              ].map(([label, value]) => (
                <div key={String(label)} className="rounded-md border border-[var(--border)] p-2">
                  <p className="text-xs text-[var(--fg-muted)]">{label}</p>
                  <p className="font-semibold">{value}</p>
                </div>
              ))}
            </div>
            <SegTable title="By timeframe" rows={h.by_timeframe} />
            <SegTable title="By session (UTC)" rows={h.by_session} />
            <SegTable title="By market regime" rows={h.by_regime} />
            <SegTable title="Near high-impact news vs clear" rows={h.by_news ?? {}} />
            <p className="text-xs text-[var(--fg-muted)]">
              Groups in grey have fewer than 20 trades: shown, but never used for automatic decisions.
            </p>
          </>
        ) : null}
      </CardContent>
    </Card>
  );
}
