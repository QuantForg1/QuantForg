"use client";

import { useQuery } from "@tanstack/react-query";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch } from "@/lib/api/client";

type Risk = {
  risk_per_trade_pct: string | null;
  daily_loss_stop_pct: string | null;
  max_open_risk_pct: string | null;
  max_open_positions: string | null;
  drawdown_throttle: string;
  loss_streak_pause: string;
  min_lot_floor: string;
  entries_suspended_by_admin: boolean;
  equity_peak: { peak_equity: string | null; peak_at: string | null; source: string };
  explanations: Record<string, string>;
};

/** Active risk limits exactly as the engine reads them (read-only). */
export function RiskConfigPanel() {
  const q = useQuery({
    queryKey: ["ite", "trend-strategy"],
    queryFn: () => apiFetch<{ risk?: Risk }>("/ite/reliability/trend-strategy"),
    refetchInterval: 30_000,
    retry: 1,
  });
  const r = q.data?.risk;
  const rows: [string, string, string | undefined][] = r
    ? [
        ["Risk per trade", `${r.risk_per_trade_pct ?? "—"}%`, r.explanations.risk_per_trade_pct],
        ["Daily loss stop", `${r.daily_loss_stop_pct ?? "—"}%`, r.explanations.daily_loss_stop_pct],
        ["Max open risk", `${r.max_open_risk_pct ?? "—"}%`, r.explanations.max_open_risk_pct],
        ["Max open positions", r.max_open_positions ?? "—", undefined],
        ["Drawdown throttle", r.drawdown_throttle, r.explanations.drawdown_throttle],
        ["Loss-streak pause", r.loss_streak_pause, undefined],
        ["Min-lot override", r.min_lot_floor, r.explanations.min_lot_floor],
        [
          "Equity peak",
          r.equity_peak.peak_equity ? `$${r.equity_peak.peak_equity}` : "Not known yet (needs MT5 equity)",
          r.equity_peak.peak_at ? `since ${new Date(r.equity_peak.peak_at).toLocaleString()}` : undefined,
        ],
      ]
    : [];
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between gap-2">
        <CardTitle>Risk limits (active)</CardTitle>
        {r?.entries_suspended_by_admin ? <Badge tone="warning">Entries suspended</Badge> : null}
      </CardHeader>
      <CardContent className="space-y-2 text-sm">
        {!r && q.isError ? (
          <p className="text-[var(--fg-muted)]">
            Not available right now. It refreshes automatically every 30 seconds.
          </p>
        ) : null}
        {!r && !q.isError ? <p className="text-[var(--fg-muted)]">Loading…</p> : null}
        {rows.map(([label, value, help]) => (
          <div key={label} className="flex items-start justify-between gap-3 border-b border-[var(--border)] pb-1">
            <div>
              <p>{label}</p>
              {help ? <p className="text-xs text-[var(--fg-muted)]">{help}</p> : null}
            </div>
            <p className="shrink-0 font-semibold">{value}</p>
          </div>
        ))}
        <p className="text-xs text-[var(--fg-muted)]">
          Risk per trade and daily stop are set on Railway by the owner. Live execution is switched on only by the
          owner in Live Trading.
        </p>
      </CardContent>
    </Card>
  );
}
