"use client";

import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { apiFetch } from "@/lib/api/client";

type Sim = {
  risk_per_trade_usd: number;
  typical_min_lot_risk_usd: number;
  share_of_signals_tradable: number;
  equity_needed_for_typical_signal: number;
  one_year: {
    trades_taken_avg: number;
    end_equity_median: number;
    end_equity_bad_5pct: number;
    end_equity_good_5pct: number;
    prob_ending_below_start: number;
    max_drawdown_median_pct: number;
    max_drawdown_bad_5pct: number;
    prob_drawdown_over_30pct: number;
    prob_losing_half: number;
    longest_losing_streak_bad_5pct: number;
  };
  method: string;
};

const RISKS = [0.5, 1, 1.5, 2] as const;
const usd = (v: number) => `$${Math.round(v).toLocaleString("en-US")}`;
const pct = (v: number) => `${Math.round(v * 100)}%`;

function useDebounced<T>(value: T, ms: number): T {
  const [v, setV] = useState(value);
  useEffect(() => {
    const t = window.setTimeout(() => setV(value), ms);
    return () => window.clearTimeout(t);
  }, [value, ms]);
  return v;
}

/** What a risk % means for an account of this size, before choosing it. */
export function RiskSimulator({ defaultEquity = 1000 }: { defaultEquity?: number }) {
  const [equityText, setEquityText] = useState(String(defaultEquity));
  const [risk, setRisk] = useState<number>(1);
  const equity = Math.min(1_000_000, Math.max(100, Number(equityText) || 0));
  const eq = useDebounced(equity, 400);
  const daily = Math.max(3, risk * 3);
  const q = useQuery({
    queryKey: ["risk-sim", eq, risk],
    queryFn: () =>
      apiFetch<Sim>(
        `/public/market/risk-simulator?equity=${eq}&risk_pct=${risk}&daily_stop_pct=${daily}`,
        { auth: false },
      ),
    staleTime: 10 * 60_000,
  });
  const s = q.data;
  const y = s?.one_year;
  return (
    <Card>
      <CardHeader>
        <CardTitle>Risk simulator</CardTitle>
        <p className="text-xs text-[var(--fg-muted)]">
          See what a risk level means for your account before you choose it.
        </p>
      </CardHeader>
      <CardContent className="space-y-4 text-sm">
        <div className="grid gap-3 sm:grid-cols-2">
          <label className="space-y-1">
            <span className="text-xs text-[var(--fg-muted)]">Account size (USD)</span>
            <Input
              inputMode="numeric"
              value={equityText}
              onChange={(e) => setEquityText(e.target.value.replace(/[^0-9]/g, ""))}
            />
          </label>
          <div className="space-y-1">
            <span className="text-xs text-[var(--fg-muted)]">Risk per trade</span>
            <div className="flex gap-2">
              {RISKS.map((r) => (
                <button
                  key={r}
                  type="button"
                  onClick={() => setRisk(r)}
                  className={`h-10 flex-1 rounded-lg border text-sm ${
                    risk === r
                      ? "border-[var(--accent)] bg-[color-mix(in_srgb,var(--accent)_15%,transparent)] text-[var(--fg)]"
                      : "border-[var(--border)] text-[var(--fg-muted)]"
                  }`}
                >
                  {r}%
                </button>
              ))}
            </div>
          </div>
        </div>
        {q.isLoading ? <p className="text-[var(--fg-muted)]">Simulating…</p> : null}
        {q.isError ? <p className="text-[var(--fg-muted)]">The simulator is not available right now.</p> : null}
        {s && y ? (
          <>
            <p>
              At <b>{risk}%</b> you risk <b>{usd(s.risk_per_trade_usd)}</b> per trade. One 0.01 lot
              (the broker minimum) usually risks about <b>{usd(s.typical_min_lot_risk_usd)}</b>, so{" "}
              <b>{pct(s.share_of_signals_tradable)}</b> of the robot&apos;s signals fit your account
              {s.share_of_signals_tradable < 0.9
                ? `; from about ${usd(s.equity_needed_for_typical_signal)} nearly all do.`
                : "."}
            </p>
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
              {[
                ["Typical year (middle)", usd(y.end_equity_median)],
                ["Bad year (1 in 20)", usd(y.end_equity_bad_5pct)],
                ["Typical worst drop", `${y.max_drawdown_median_pct}%`],
                ["Bad-case worst drop", `${y.max_drawdown_bad_5pct}%`],
                ["Chance of ending lower", pct(y.prob_ending_below_start)],
                ["Chance of a drop > 30%", pct(y.prob_drawdown_over_30pct)],
                ["Chance of losing half", pct(y.prob_losing_half)],
                ["Losses in a row (bad case)", String(Math.round(y.longest_losing_streak_bad_5pct))],
              ].map(([label, value]) => (
                <div key={label} className="rounded-md border border-[var(--border)] p-2">
                  <p className="text-[11px] text-[var(--fg-muted)]">{label}</p>
                  <p className="font-semibold">{value}</p>
                </div>
              ))}
            </div>
            <p className="text-[11px] text-[var(--fg-muted)]">
              {s.method} Daily loss stop used: {daily}%.
            </p>
          </>
        ) : null}
      </CardContent>
    </Card>
  );
}
