"use client";

import { useQuery } from "@tanstack/react-query";
import { Landmark } from "lucide-react";
import { apiFetch } from "@/lib/api/client";

type Rec = Record<string, unknown>;

type Drivers = {
  cot?: Rec;
  us_real_yield_10y?: Rec;
  us_nominal_yield_10y?: Rec;
  usd?: Rec;
  read?: string[];
  as_of_utc?: string;
};

function n(value: unknown): number | null {
  const x = typeof value === "number" ? value : Number(value);
  return Number.isFinite(x) ? x : null;
}

function signed(value: number | null, digits = 2, suffix = ""): string {
  if (value === null) return "—";
  return `${value > 0 ? "+" : ""}${value.toFixed(digits)}${suffix}`;
}

function Tile({
  label,
  value,
  sub,
}: {
  label: string;
  value: string;
  sub?: string;
}) {
  return (
    <div className="rounded-xl border border-[var(--border)] bg-[var(--surface-2)] p-3">
      <p className="text-xs text-[var(--fg-muted)]">{label}</p>
      <p className="mt-1 text-lg font-semibold tabular-nums text-[var(--fg)]">{value}</p>
      {sub ? <p className="mt-0.5 text-xs text-[var(--fg-subtle)]">{sub}</p> : null}
    </div>
  );
}

export function GoldDriversCard() {
  const q = useQuery({
    queryKey: ["intelligence", "gold-drivers"],
    queryFn: () => apiFetch<Drivers>("/intelligence/gold-drivers"),
    staleTime: 15 * 60_000,
    refetchInterval: 30 * 60_000,
    retry: 1,
  });
  const d = q.data;
  const cot = d?.cot ?? {};
  const real = d?.us_real_yield_10y ?? {};
  const nominal = d?.us_nominal_yield_10y ?? {};
  const usd = d?.usd ?? {};

  return (
    <section className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-4 sm:p-5">
      <div className="flex items-center gap-2">
        <Landmark className="h-4 w-4 text-[var(--accent)]" aria-hidden />
        <h2 className="text-base font-semibold text-[var(--fg)]">Gold drivers</h2>
      </div>
      <p className="mt-1 text-xs text-[var(--fg-muted)]">
        What moves gold beyond the chart: hedge-fund positioning, real yields and the dollar.
      </p>
      {q.isLoading ? (
        <p className="mt-4 text-sm text-[var(--fg-muted)]">Loading…</p>
      ) : null}
      {q.isError ? (
        <p className="mt-4 text-sm text-[var(--fg-muted)]">Gold drivers are refreshing…</p>
      ) : null}
      {d ? (
        <>
          <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-4">
            <Tile
              label="Hedge funds net long"
              value={
                cot.available
                  ? (n(cot.managed_money_net) ?? 0).toLocaleString("en-US")
                  : "—"
              }
              sub={
                cot.available
                  ? `${signed(n(cot.managed_money_net_change_week), 0)} wk · CFTC ${String(cot.report_date ?? "")}`
                  : "CFTC unavailable"
              }
            />
            <Tile
              label="US 10Y real yield"
              value={real.available ? `${n(real.value)?.toFixed(2)}%` : "—"}
              sub={real.available ? `${signed(n(real.change_5d), 2)} pts 5d` : "Treasury unavailable"}
            />
            <Tile
              label="US 10Y yield"
              value={nominal.available ? `${n(nominal.value)?.toFixed(2)}%` : "—"}
              sub={nominal.available ? `${signed(n(nominal.change_5d), 2)} pts 5d` : "—"}
            />
            <Tile
              label="US dollar (vs EUR)"
              value={usd.available ? signed(n(usd.usd_change_pct_5d), 2, "%") : "—"}
              sub={usd.available ? "5-day change" : "—"}
            />
          </div>
          {d.read && d.read.length > 0 ? (
            <ul className="mt-4 space-y-1.5 text-sm leading-relaxed text-[var(--fg)]">
              {d.read.map((line) => (
                <li key={line} className="flex gap-2">
                  <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[var(--accent)]" />
                  <span>{line}</span>
                </li>
              ))}
            </ul>
          ) : null}
          {cot.available && cot.positioning ? (
            <p className="mt-3 text-xs text-[var(--fg-subtle)]">
              Positioning: {String(cot.positioning)}
              {n(cot.managed_money_net_rank_52w_pct) !== null
                ? ` · 52-week rank ${n(cot.managed_money_net_rank_52w_pct)}%`
                : ""}
              . Sources: CFTC, US Treasury, Twelve Data.
            </p>
          ) : null}
        </>
      ) : null}
    </section>
  );
}
