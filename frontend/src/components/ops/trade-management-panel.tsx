"use client";

import { useQuery } from "@tanstack/react-query";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch } from "@/lib/api/client";
import { describeReason, describeState } from "@/lib/ops/no-trade-reasons";

type Position = {
  signal_key: string;
  ticket: number;
  side: string;
  state: string;
  exit_plan: string;
  entry: string;
  initial_stop: string;
  current_stop: string;
  take_profit: string;
  profit_usd: string;
  current_r: number;
  mfe_r: number;
  mae_r: number;
  breakeven_price: string;
  breakeven_active: boolean;
  trailing_active: boolean;
  trailing_method: string;
  atr: string;
  structure_level: string;
  confirmed_stop: string;
  confirmed_at: string;
  requested_stop: string;
  error: string;
  updated_at: string;
};

type Management = {
  exit_plan_for_new_trades?: string;
  positions?: Position[];
  events?: { signal_key: string; at: string; event: string; detail: string | null }[];
  no_trade_reasons?: { kind: string; reason: string; n: number }[];
};

function when(value?: string): string {
  return value ? new Date(value).toLocaleString() : "—";
}

function money(value: string): string {
  const n = Number(value);
  if (!value || Number.isNaN(n)) return "—";
  return `${n < 0 ? "-" : "+"}$${Math.abs(n).toFixed(2)}`;
}

function tone(state: string): "neutral" | "success" | "warning" | "danger" {
  if (state === "MANAGEMENT_ERROR") return "danger";
  if (state === "BREAK_EVEN_ACTIVE" || state === "TRAILING_ACTIVE") return "success";
  if (state === "EXIT_PENDING" || state === "BREAK_EVEN_ELIGIBLE") return "warning";
  return "neutral";
}

export function TradeManagementPanel() {
  // Same query as the strategy card, so both show one snapshot.
  const q = useQuery({
    queryKey: ["ite", "trend-strategy"],
    queryFn: () => apiFetch<{ management?: Management }>("/ite/reliability/trend-strategy"),
    refetchInterval: 30_000,
    retry: 1,
  });
  const m = q.data?.management;
  const open = (m?.positions ?? []).filter((p) => p.state !== "CLOSED");
  const closed = (m?.positions ?? []).filter((p) => p.state === "CLOSED").slice(0, 5);
  const signals = (m?.no_trade_reasons ?? []).filter((r) => r.kind === "signal");
  const cycles = (m?.no_trade_reasons ?? []).filter((r) => r.kind === "cycle");
  const checks = cycles.reduce((sum, r) => sum + r.n, 0);

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between gap-2">
        <CardTitle>Trade management</CardTitle>
        <Badge tone="neutral">
          {m?.exit_plan_for_new_trades === "structure"
            ? "New trades: structure trailing, 4R"
            : "New trades: standard, 2R"}
        </Badge>
      </CardHeader>
      <CardContent className="space-y-5 text-sm">
        {q.isLoading ? <p className="text-[var(--fg-muted)]">Loading…</p> : null}
        {q.isError ? (
          <p className="text-[var(--fg-muted)]">
            Trade management could not be loaded. It retries every 30 seconds.
          </p>
        ) : null}
        {m ? (
          <>
            {open.length === 0 ? (
              <p className="text-[var(--fg-muted)]">
                No open trade. Each trade appears here from the moment it opens.
              </p>
            ) : (
              open.map((p) => <OpenTrade key={p.signal_key} p={p} />)
            )}
            {closed.length > 0 ? (
              <section>
                <h3 className="mb-1 font-medium">Last closed</h3>
                <ul className="space-y-1 text-xs">
                  {closed.map((p) => (
                    <li key={p.signal_key}>
                      #{p.ticket} {p.side.toUpperCase()} · result {money(p.profit_usd)} · best{" "}
                      {p.mfe_r}R · worst {p.mae_r}R
                    </li>
                  ))}
                </ul>
              </section>
            ) : null}
            <section>
              <h3 className="mb-1 font-medium">Why trades were not taken (7 days)</h3>
              {signals.length === 0 ? (
                <p className="text-xs text-[var(--fg-muted)]">
                  No breakout has been turned down since recording started.
                </p>
              ) : (
                <ul className="space-y-1 text-xs">
                  {signals.map((r) => (
                    <li key={r.reason} className="flex justify-between gap-3">
                      <span>{describeReason(r.reason)}</span>
                      <span className="shrink-0 tabular-nums">{r.n}</span>
                    </li>
                  ))}
                </ul>
              )}
              {checks > 0 ? (
                <p className="mt-2 text-xs text-[var(--fg-muted)]">
                  Of {checks.toLocaleString()} checks:{" "}
                  {cycles
                    .slice(0, 3)
                    .map((r) => `${describeReason(r.reason)} (${Math.round((r.n / checks) * 100)}%)`)
                    .join(" · ")}
                </p>
              ) : null}
            </section>
            {(m.events ?? []).length > 0 ? (
              <details>
                <summary className="cursor-pointer font-medium">Management history</summary>
                <ul className="mt-2 space-y-1 text-xs">
                  {(m.events ?? []).map((e, i) => (
                    <li key={`${e.at}-${i}`} className="break-words">
                      <span className="text-[var(--fg-muted)]">{when(e.at)}</span>{" "}
                      {describeState(e.event)}
                      {e.detail ? ` — ${e.detail}` : ""}
                    </li>
                  ))}
                </ul>
              </details>
            ) : null}
          </>
        ) : null}
      </CardContent>
    </Card>
  );
}

function OpenTrade({ p }: { p: Position }) {
  const rows: [string, string][] = [
    ["Now", `${p.current_r}R (best ${p.mfe_r}R, worst ${p.mae_r}R)`],
    ["Entry", p.entry],
    ["Stop now", p.current_stop],
    ["First stop", p.initial_stop],
    ["Target", p.take_profit],
    ["Break-even price", `${p.breakeven_price}${p.breakeven_active ? " (reached)" : ""}`],
    ["Trailing", p.trailing_active ? p.trailing_method : "Not active"],
    ["ATR", p.atr || "—"],
    ["Swing level", p.structure_level || "—"],
    [
      "Broker confirmed",
      p.confirmed_stop ? `${p.confirmed_stop} at ${when(p.confirmed_at)}` : "No stop move yet",
    ],
  ];
  return (
    <section className="rounded-md border border-[var(--border)] p-3">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <p className="font-medium">
          #{p.ticket} {p.side.toUpperCase()}
        </p>
        <Badge tone={tone(p.state)}>{describeState(p.state)}</Badge>
      </div>
      <dl className="grid grid-cols-2 gap-x-4 gap-y-2 sm:grid-cols-3">
        {rows.map(([label, value]) => (
          <div key={label} className="min-w-0">
            <dt className="text-xs text-[var(--fg-muted)]">{label}</dt>
            <dd className="break-words tabular-nums">{value || "—"}</dd>
          </div>
        ))}
      </dl>
      {p.requested_stop ? (
        <p className="mt-2 text-xs">
          Asked the broker for stop {p.requested_stop}, waiting for confirmation.
        </p>
      ) : null}
      {p.error ? <p className="mt-2 text-xs text-[var(--danger)]">{p.error}</p> : null}
    </section>
  );
}
