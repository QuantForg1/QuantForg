"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { SiteFooter } from "@/components/marketing/site-footer";
import { SiteHeader } from "@/components/marketing/site-header";
import { apiFetch } from "@/lib/api/client";

type Summary = {
  trades: number;
  wins: number;
  losses: number;
  breakeven: number;
  win_rate_pct: number | null;
  net_pnl_usd: number;
  avg_r: number | null;
};
type Perf = {
  available: boolean;
  all_time?: Summary;
  last_30_days?: Summary;
  recent?: { opened_at: string; side: string; result_r: number | null; outcome: string }[];
  disclosure?: string;
};

const TELEGRAM_URL = process.env.NEXT_PUBLIC_TELEGRAM_SIGNALS_URL || "";

const STEPS = [
  ["Entry", "A message is posted when the robot opens an XAUUSD position: side, entry, stop loss and take profit."],
  ["Updates", "If the stop is moved to the entry price, or the trade changes, a reply is added to the same message."],
  ["Result", "When the trade closes, the result is posted in R (multiples of the planned risk), win or loss."],
];

export default function GoldSignalsPage() {
  const perf = useQuery({
    queryKey: ["signals-performance"],
    queryFn: () => apiFetch<Perf>("/public/market/performance", { auth: false }),
  });
  const d = perf.data;
  const s30 = d?.last_30_days;

  return (
    <div className="min-h-screen overflow-x-hidden bg-[var(--bg)] text-[var(--fg)]">
      <SiteHeader active="signals" />
      <main id="main-content" className="mx-auto max-w-4xl px-4 py-12 sm:px-6" tabIndex={-1}>
        <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[var(--accent)]">Signals</p>
        <h1 className="mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">Gold (XAUUSD) signals from the robot</h1>
        <p className="mt-3 max-w-2xl leading-relaxed text-[var(--fg-muted)]">
          These signals are generated automatically by the QuantForg trading robot. They are the same trades the
          robot takes on its live account, not a person&apos;s opinion, and they are posted whether the trade wins or
          loses.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          {TELEGRAM_URL ? (
            <a
              href={TELEGRAM_URL}
              target="_blank"
              rel="noopener noreferrer"
              className="rounded-lg bg-[var(--accent)] px-4 py-2 text-sm font-medium text-black"
            >
              Join the Telegram channel
            </a>
          ) : (
            <Link href="/contact" className="rounded-lg bg-[var(--accent)] px-4 py-2 text-sm font-medium text-black">
              Ask for the channel link
            </Link>
          )}
          <Link href="/track-record" className="rounded-lg border border-[var(--border)] px-4 py-2 text-sm">
            See the full track record
          </Link>
        </div>

        <section className="mt-12" aria-labelledby="how">
          <h2 id="how" className="text-lg font-semibold">
            What you receive
          </h2>
          <ol className="mt-4 grid gap-4 sm:grid-cols-3">
            {STEPS.map(([t, body], i) => (
              <li key={t} className="rounded-xl border border-[var(--border)] bg-[var(--surface-2)] p-4">
                <p className="text-xs text-[var(--accent)]">Step {i + 1}</p>
                <h3 className="mt-1 font-semibold">{t}</h3>
                <p className="mt-2 text-sm text-[var(--fg-muted)]">{body}</p>
              </li>
            ))}
          </ol>
        </section>

        <section className="mt-12" aria-labelledby="results" aria-live="polite">
          <h2 id="results" className="text-lg font-semibold">
            Recent results, wins and losses
          </h2>
          {perf.isLoading ? (
            <p className="mt-3 text-sm text-[var(--fg-muted)]">Loading results…</p>
          ) : !d?.available || !d.recent?.length ? (
            <p className="mt-3 text-sm text-[var(--fg-muted)]">Results are not available right now.</p>
          ) : (
            <>
              {s30 ? (
                <p className="mt-3 text-sm text-[var(--fg-muted)]">
                  Last 30 days: {s30.trades} closed trades, {s30.wins} wins, {s30.losses} losses
                  {s30.breakeven ? `, ${s30.breakeven} breakeven` : ""}.
                </p>
              ) : null}
              <div className="mt-4 overflow-x-auto rounded-xl border border-[var(--border)]">
                <table className="w-full text-left text-sm">
                  <thead className="text-xs text-[var(--fg-muted)]">
                    <tr>
                      <th className="px-4 py-2 font-medium">Opened (UTC)</th>
                      <th className="px-4 py-2 font-medium">Side</th>
                      <th className="px-4 py-2 font-medium">Result</th>
                    </tr>
                  </thead>
                  <tbody>
                    {d.recent.slice(0, 10).map((r, i) => (
                      <tr key={i} className="border-t border-[var(--border)]">
                        <td className="px-4 py-2 tabular-nums">{r.opened_at.slice(0, 16).replace("T", " ")}</td>
                        <td className="px-4 py-2">{r.side}</td>
                        <td className="px-4 py-2 tabular-nums">
                          {r.outcome}
                          {r.result_r !== null ? ` (${r.result_r > 0 ? "+" : ""}${r.result_r.toFixed(2)} R)` : ""}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </section>

        <p className="mt-12 rounded-lg border border-[var(--border)] p-4 text-xs leading-relaxed text-[var(--fg-muted)]">
          {d?.disclosure ??
            "Past results do not guarantee future results. Trading gold carries a high risk of loss. Signals are information only, not financial advice."}{" "}
          Read the{" "}
          <Link href="/risk-disclosure" className="underline">
            risk disclosure
          </Link>
          .
        </p>
      </main>
      <SiteFooter />
    </div>
  );
}
