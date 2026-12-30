"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { PricingFooter, PricingHeader } from "@/components/pricing/marketing-chrome";
import { apiFetch } from "@/lib/api/client";

type Summary = {
  trades: number;
  wins: number;
  losses: number;
  breakeven: number;
  win_rate_pct: number | null;
  net_pnl_usd: number;
  profit_factor: number | null;
  avg_r: number | null;
};
type Account = "demo" | "real";
type AccountRecord = {
  all_time?: Summary;
  last_30_days?: Summary;
  last_7_days?: Summary;
  equity_curve_r?: { t: string; cum_r: number }[];
  recent?: { opened_at: string; side: string; result_r: number | null; outcome: string }[];
};
type Perf = {
  available: boolean;
  account?: Account;
  records?: Record<Account, AccountRecord>;
  generated_at?: string;
  all_time?: Summary;
  last_30_days?: Summary;
  last_7_days?: Summary;
  equity_curve_r?: { t: string; cum_r: number }[];
  rules?: {
    max_lot: string;
    max_open_positions: number;
    daily_loss_stop_pct: string;
    max_spread: string;
    min_reward_risk: string;
    stop_atr_multiplier: string;
  } | null;
  recent?: { opened_at: string; side: string; result_r: number | null; outcome: string }[];
  disclosure?: string;
  verified_url?: string | null;
};

const dash = (v: number | null | undefined, suffix = "") =>
  v === null || v === undefined ? "—" : `${v}${suffix}`;

function CurveChart({ pts }: { pts: { t: string; cum_r: number }[] }) {
  if (pts.length < 2) return null;
  const w = 640;
  const h = 160;
  const ys = pts.map((p) => p.cum_r);
  const min = Math.min(0, ...ys);
  const max = Math.max(0, ...ys);
  const span = max - min || 1;
  const x = (i: number) => (i / (pts.length - 1)) * w;
  const y = (v: number) => h - ((v - min) / span) * h;
  const path = pts.map((p, i) => `${i === 0 ? "M" : "L"}${x(i).toFixed(1)},${y(p.cum_r).toFixed(1)}`).join(" ");
  const last = pts[pts.length - 1].cum_r;
  return (
    <section className="mt-8 rounded-xl border border-[var(--border)] bg-[var(--card)] p-5">
      <div className="flex items-baseline justify-between">
        <h2 className="text-sm font-semibold text-[var(--muted)]">
          Cumulative result (R), last {pts.length} trades
        </h2>
        <p className="text-sm tabular-nums">
          {last >= 0 ? "+" : ""}
          {last.toFixed(2)} R
        </p>
      </div>
      <svg viewBox={`0 0 ${w} ${h}`} className="mt-3 h-40 w-full" role="img" aria-label="Cumulative R curve">
        <line x1="0" x2={w} y1={y(0)} y2={y(0)} stroke="currentColor" strokeOpacity="0.25" strokeDasharray="4 4" />
        <path d={path} fill="none" stroke="currentColor" strokeWidth="2" />
      </svg>
    </section>
  );
}

function Rules({ r }: { r: NonNullable<Perf["rules"]> }) {
  const items: [string, string][] = [
    ["Lot size cap", r.max_lot],
    ["Open positions", String(r.max_open_positions)],
    ["Daily loss stop", `${r.daily_loss_stop_pct}%`],
    ["Max spread", r.max_spread],
    ["Min reward:risk", r.min_reward_risk],
    ["Stop distance", `${r.stop_atr_multiplier}× ATR`],
  ];
  return (
    <section className="mt-8 rounded-xl border border-[var(--border)] bg-[var(--card)] p-5">
      <h2 className="text-sm font-semibold text-[var(--muted)]">Risk rules in force right now</h2>
      <dl className="mt-3 grid grid-cols-2 gap-x-6 gap-y-2 text-sm sm:grid-cols-3">
        {items.map(([k, v]) => (
          <div key={k}>
            <dt className="text-[var(--muted)]">{k}</dt>
            <dd className="tabular-nums">{v}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-3 text-xs text-[var(--muted)]">
        Every trade has a stop loss. No martingale, no grid, no averaging down.
      </p>
    </section>
  );
}

function Card({ title, s }: { title: string; s?: Summary }) {
  return (
    <section className="rounded-xl border border-[var(--border)] bg-[var(--card)] p-5">
      <h2 className="text-sm font-semibold text-[var(--muted)]">{title}</h2>
      <p className="mt-2 text-3xl font-semibold tabular-nums">{s ? s.trades : "—"}</p>
      <p className="text-xs text-[var(--muted)]">closed trades</p>
      <dl className="mt-4 grid grid-cols-2 gap-2 text-sm">
        <dt className="text-[var(--muted)]">Wins / Losses</dt>
        <dd className="text-right tabular-nums">{s ? `${s.wins} / ${s.losses}` : "—"}</dd>
        <dt className="text-[var(--muted)]">Win rate</dt>
        <dd className="text-right tabular-nums">{dash(s?.win_rate_pct, "%")}</dd>
        <dt className="text-[var(--muted)]">Profit factor</dt>
        <dd className="text-right tabular-nums">{dash(s?.profit_factor)}</dd>
        <dt className="text-[var(--muted)]">Average R</dt>
        <dd className="text-right tabular-nums">{dash(s?.avg_r)}</dd>
        <dt className="text-[var(--muted)]">Net result</dt>
        <dd className="text-right tabular-nums">
          {s ? `${s.net_pnl_usd >= 0 ? "+" : "-"}$${Math.abs(s.net_pnl_usd).toFixed(2)}` : "—"}
        </dd>
      </dl>
    </section>
  );
}

type Health = {
  status: "active" | "paused" | "market_closed" | "unknown";
  reason: string;
  last_trade_at: string | null;
  trades_today: number;
  as_of: string;
};

const HEALTH_LABEL: Record<Health["status"], string> = {
  active: "Robot active",
  paused: "Robot paused",
  market_closed: "Market closed",
  unknown: "Status updating",
};

function HealthBanner() {
  const q = useQuery({
    queryKey: ["public-robot-health"],
    queryFn: () => apiFetch<Health>("/public/market/robot-health", { auth: false }),
    retry: 1,
    refetchInterval: 60_000,
  });
  const h = q.data;
  if (!h) return null;
  const dot =
    h.status === "active"
      ? "bg-emerald-500"
      : h.status === "paused"
        ? "bg-amber-500"
        : "bg-slate-400";
  return (
    <div className="mt-6 flex items-start gap-3 rounded-xl border border-[var(--border)] bg-[var(--card)] p-4">
      <span className={`mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full ${dot}`} aria-hidden />
      <div>
        <p className="text-sm font-semibold">{HEALTH_LABEL[h.status]}</p>
        <p className="text-sm text-[var(--muted)]">{h.reason}</p>
        <p className="mt-1 text-xs text-[var(--muted)]">
          Trades today: {h.trades_today}
          {h.last_trade_at
            ? ` · Last trade: ${h.last_trade_at.replace("T", " ").slice(0, 16)} UTC`
            : ""}
        </p>
      </div>
    </div>
  );
}

export default function TrackRecordPage() {
  const q = useQuery({
    queryKey: ["public-performance"],
    queryFn: () => apiFetch<Perf>("/public/market/performance", { auth: false }),
    retry: 1,
    refetchInterval: 300_000,
  });
  const d = q.data;
  const [picked, setPicked] = useState<Account | null>(null);
  const account: Account = picked ?? d?.account ?? "demo";
  const rec: AccountRecord = d?.records?.[account] ?? d ?? {};
  return (
    <div className="min-h-screen bg-[var(--bg)] text-[var(--fg)]">
      <PricingHeader active="home" />
      <main id="main-content" className="mx-auto w-full max-w-5xl px-4 pb-16 pt-10 sm:px-6">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-3xl font-semibold tracking-tight">Robot track record</h1>
        </div>
        <p className="mt-2 max-w-2xl text-[var(--muted)]">
          Every closed XAUUSD trade, wins and losses. Nothing is filtered out. Results are in R
          (multiples of the planned risk) and in dollars. Demo and real accounts are never mixed.
        </p>
        <HealthBanner />
        {q.isLoading ? <p className="mt-8 text-sm">Loading…</p> : null}
        {(d && !d.available) || (q.isError && !d) ? (
          <p className="mt-8 text-sm text-[var(--muted)]">
            Track record is temporarily unavailable. Please try again shortly.
          </p>
        ) : null}
        {d?.verified_url ? (
          <a
            href={d.verified_url}
            target="_blank"
            rel="noopener noreferrer"
            className="mt-4 inline-flex items-center gap-2 rounded-full border border-[var(--accent)] px-3 py-1 text-sm text-[var(--accent)]"
          >
            Independently verified — open the third-party record ↗
          </a>
        ) : null}
        {d?.available ? (
          <>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <div
                role="group"
                aria-label="Account type"
                className="inline-flex rounded-xl border border-[var(--border)] bg-[var(--card)] p-1"
              >
                {(["real", "demo"] as const).map((a) => (
                  <button
                    key={a}
                    type="button"
                    aria-pressed={account === a}
                    onClick={() => setPicked(a)}
                    className={`rounded-lg px-4 py-2 text-sm font-medium ${
                      account === a
                        ? "bg-[var(--accent)] text-[var(--accent-fg)]"
                        : "text-[var(--muted)] hover:text-[var(--fg)]"
                    }`}
                  >
                    {a === "real" ? "Real account" : "Demo account"} ({d.records?.[a]?.all_time?.trades ?? 0})
                  </button>
                ))}
              </div>
              <p className="text-sm text-[var(--muted)]">
                {account === "real"
                  ? "Trades made with real money."
                  : "Virtual money. Results on a real account can differ."}
              </p>
            </div>
            {rec.all_time?.trades ? (
              <div className="mt-4 grid gap-4 sm:grid-cols-3">
                <Card title="Last 7 days" s={rec.last_7_days} />
                <Card title="Last 30 days" s={rec.last_30_days} />
                <Card title="All time" s={rec.all_time} />
              </div>
            ) : (
              <p className="mt-4 rounded-xl border border-[var(--border)] bg-[var(--card)] p-5 text-sm text-[var(--muted)]">
                {account === "real"
                  ? "No closed trades on a real account yet. They appear here by themselves after the first one closes."
                  : "No closed trades on a demo account yet. They appear here after a trade closes."}
              </p>
            )}
            <CurveChart pts={rec.equity_curve_r ?? []} />
            {d.rules ? <Rules r={d.rules} /> : null}
            {rec.recent?.length ? (
            <>
            <h2 className="mt-10 text-lg font-semibold">Latest trades</h2>
            <div className="mt-3 overflow-x-auto rounded-xl border border-[var(--border)]">
              <table className="w-full text-sm">
                <thead className="text-left text-[var(--muted)]">
                  <tr>
                    <th className="px-4 py-2">Opened (UTC)</th>
                    <th className="px-4 py-2">Side</th>
                    <th className="px-4 py-2 text-right">Result (R)</th>
                    <th className="px-4 py-2 text-right">Outcome</th>
                  </tr>
                </thead>
                <tbody>
                  {(rec.recent ?? []).map((t) => (
                    <tr key={t.opened_at + t.side} className="border-t border-[var(--border)]">
                      <td className="px-4 py-2 tabular-nums">
                        {t.opened_at.replace("T", " ").slice(0, 16)}
                      </td>
                      <td className="px-4 py-2">{t.side}</td>
                      <td className="px-4 py-2 text-right tabular-nums">{dash(t.result_r)}</td>
                      <td className="px-4 py-2 text-right capitalize">{t.outcome}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            </>
            ) : null}
            <p className="mt-6 text-xs text-[var(--muted)]">
              {d.disclosure} Trading gold involves a high risk of loss. See our{" "}
              <a className="underline" href="/risk-disclosure">
                risk disclosure
              </a>
              .
            </p>
          </>
        ) : null}
      </main>
      <PricingFooter />
    </div>
  );
}
