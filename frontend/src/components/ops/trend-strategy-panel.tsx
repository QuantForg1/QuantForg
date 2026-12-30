"use client";

import { useQuery } from "@tanstack/react-query";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch } from "@/lib/api/client";

type Health = {
  trades?: number;
  win_pct?: number | null;
  profit_factor?: number | string | null;
  avg_r?: number | null;
  net_r?: number;
  max_drawdown_pct_at_1pct?: number;
  status?: string;
};

type Trade = {
  signal_key: string;
  timeframe: string;
  side: string;
  status: string;
  volume?: string | null;
  entry?: string | null;
  stop_loss?: string | null;
  take_profit?: string | null;
  planned_risk_usd?: string | null;
  profit_usd?: string | null;
  r_multiple?: string | null;
  message?: string;
  opened_at?: string;
};

type Report = {
  enabled?: boolean;
  health?: Health;
  last_cycle?: Record<string, unknown> | null;
  trades?: Trade[];
};

const REASONS: Record<string, string> = {
  GATEWAY_UNREACHABLE: "Gateway / MT5 not reachable — check the gateway on the trading server",
  H1_TREND_DISAGREES: "M15 breakout against the H1 trend — skipped",
  OUTSIDE_TRADING_HOURS: "Outside the configured trading hours — waiting",
  M5_NOT_CONFIRMED: "M5 breakout not confirmed by a strong H1 trend and M15 — skipped",
  LOSS_STREAK_COOLDOWN: "Pause after 3 losses in a row (12 hours) — protecting capital",
  NO_SIGNAL: "Watching the market — no trend breakout on the last closed bar",
  SIGNAL_ALREADY_HANDLED: "Last signal already handled",
  SPREAD_ABOVE_MAX: "Spread above the limit — waiting",
  HIGH_IMPACT_NEWS: "High-impact news window — no new entries",
  STRATEGY_SUSPENDED_BY_ADMIN: "Suspended by the owner in Robot settings — no new entries",
  EQUITY_PEAK_UNAVAILABLE: "Equity peak unknown (database) — no new entries until it is readable",
  SPREAD_ABOVE_NORMAL: "Spread is more than twice its normal level — waiting",
  SEGMENT_UNDERPERFORMING: "This session or trend strength is losing in live results — skipped",
  STRATEGY_HEALTH_PAUSE: "Suspended by Strategy Health — probation after the cooling-off period",
  MIN_LOT_ABOVE_RISK_BUDGET_FLOOR_OFF: "Minimum lot above the reduced budget — skipped",
  MIN_LOT_ABOVE_RISK_BUDGET: "Minimum lot would risk more than the budget — skipped",
  NET_RR_BELOW_FLOOR: "Reward/risk after costs below the floor — skipped",
  BREAKOUT_ALREADY_EXTENDED: "Breakout already ran too far — skipped",
  RUNTIME_POLICY_UNAVAILABLE: "Risk policy not available — no entries",
  EQUITY_UNAVAILABLE: "Account equity unavailable",
  QUOTE_UNAVAILABLE: "No live quote",
};

function describe(reason: unknown): string {
  const r = String(reason ?? "");
  if (!r) return "—";
  if (r.startsWith("MAX_POSITIONS")) return "Maximum open positions reached";
  if (r.startsWith("INSUFFICIENT_")) return "Not enough bars yet";
  return REASONS[r] ?? r;
}

function statusTone(status?: string): "neutral" | "success" | "warning" | "danger" {
  if (status === "ACTIVE") return "success";
  if (status === "PAUSE") return "danger";
  if (status === "WATCH") return "warning";
  return "neutral";
}

export function TrendStrategyPanel() {
  const q = useQuery({
    queryKey: ["ite", "trend-strategy"],
    queryFn: () => apiFetch<Report>("/ite/reliability/trend-strategy"),
    refetchInterval: 30_000,
    retry: 1,
  });

  const data = q.data;
  const health = data?.health ?? {};
  const cycle = data?.last_cycle ?? null;
  const trades = (data?.trades ?? []).filter((t) => t.status !== "REJECTED" || t.volume);

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between gap-2">
        <CardTitle>Trend strategy (live)</CardTitle>
        <div className="flex gap-2">
          <Badge tone={data?.enabled ? "accent" : "neutral"}>
            {data?.enabled ? "Selected" : "Not selected"}
          </Badge>
          <Badge tone={statusTone(health.status)}>{health.status ?? "—"}</Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-4 text-sm">
        {q.isLoading ? <p className="text-[var(--fg-muted)]">Loading…</p> : null}
        {q.isError ? (
          <p className="text-[var(--fg-muted)]">Trend strategy status is refreshing…</p>
        ) : null}
        {data ? (
          <>
            <div>
              <p className="text-[var(--fg-muted)]">Now</p>
              <p className="font-medium">{describe(cycle?.reason ?? cycle?.action)}</p>
              {cycle?.at ? (
                <p className="text-xs text-[var(--fg-muted)]">
                  {new Date(String(cycle.at)).toLocaleString()}
                  {cycle.timeframe ? ` · ${String(cycle.timeframe)}` : ""}
                  {cycle.spread ? ` · spread ${String(cycle.spread)}` : ""}
                </p>
              ) : null}
            </div>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
              <Stat label="Closed trades" value={health.trades ?? 0} />
              <Stat label="Win rate" value={health.win_pct != null ? `${health.win_pct}%` : "—"} />
              <Stat label="Profit factor" value={health.profit_factor ?? "—"} />
              <Stat label="Avg R" value={health.avg_r ?? "—"} />
              <Stat
                label="Drawdown (1%)"
                value={
                  health.max_drawdown_pct_at_1pct != null
                    ? `${health.max_drawdown_pct_at_1pct}%`
                    : "—"
                }
              />
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="text-[var(--fg-muted)]">
                  <tr>
                    <th className="py-1 pr-2">Opened</th>
                    <th className="py-1 pr-2">TF</th>
                    <th className="py-1 pr-2">Side</th>
                    <th className="py-1 pr-2">Lots</th>
                    <th className="py-1 pr-2">Risk $</th>
                    <th className="py-1 pr-2">Status</th>
                    <th className="py-1 pr-2">P/L $</th>
                    <th className="py-1">R</th>
                  </tr>
                </thead>
                <tbody>
                  {trades.length === 0 ? (
                    <tr>
                      <td colSpan={8} className="py-2 text-[var(--fg-muted)]">
                        No trend trades yet.
                      </td>
                    </tr>
                  ) : (
                    trades.slice(0, 20).map((t) => (
                      <tr key={t.signal_key} className="border-t border-[var(--border)]">
                        <td className="py-1 pr-2">
                          {t.opened_at ? new Date(t.opened_at).toLocaleString() : "—"}
                        </td>
                        <td className="py-1 pr-2">{t.timeframe}</td>
                        <td className="py-1 pr-2 uppercase">{t.side}</td>
                        <td className="py-1 pr-2">{t.volume ?? "—"}</td>
                        <td className="py-1 pr-2">{t.planned_risk_usd ?? "—"}</td>
                        <td className="py-1 pr-2">{t.status}</td>
                        <td className="py-1 pr-2">{t.profit_usd ?? "—"}</td>
                        <td className="py-1">{t.r_multiple ?? "—"}</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </>
        ) : null}
      </CardContent>
    </Card>
  );
}

function Stat({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="rounded-md border border-[var(--border)] p-2">
      <p className="text-xs text-[var(--fg-muted)]">{label}</p>
      <p className="font-semibold">{value}</p>
    </div>
  );
}
