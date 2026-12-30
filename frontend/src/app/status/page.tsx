"use client";

import { useQuery } from "@tanstack/react-query";
import { PricingFooter, PricingHeader } from "@/components/pricing/marketing-chrome";
import { apiFetch } from "@/lib/api/client";

type Level = "ok" | "degraded" | "paused" | "down" | "checking";

const DOT: Record<Level, string> = {
  ok: "bg-emerald-400",
  degraded: "bg-amber-400",
  paused: "bg-sky-400",
  down: "bg-rose-500",
  checking: "bg-slate-500",
};
const WORD: Record<Level, string> = {
  ok: "Operational",
  degraded: "Degraded",
  paused: "Paused",
  down: "Unavailable",
  checking: "Checking…",
};

function useProbe<T>(key: string, path: string) {
  return useQuery({
    queryKey: ["status", key],
    queryFn: () => apiFetch<T>(path, { auth: false, silent: true }),
    refetchInterval: 30_000,
    retry: 1,
  });
}

/** Public, customer-safe status page (refreshes every 30 seconds). */
export default function StatusPage() {
  const live = useProbe<{ status?: string }>("live", "/health/live");
  const tick = useProbe<{ status?: string; market_open?: boolean; tick?: unknown }>(
    "tick",
    "/public/market/tick/XAUUSD",
  );
  const comps = useProbe<{
    ai?: { status?: string };
    gateway?: { status?: string };
    live_trading?: { live_trading_state?: string };
  }>("components", "/health/trading-components");

  const level = (q: { isLoading: boolean; isError: boolean }, good: boolean): Level =>
    q.isLoading ? "checking" : q.isError ? "down" : good ? "ok" : "degraded";

  const trading: Level = comps.isLoading
    ? "checking"
    : comps.isError
      ? "degraded"
      : ["HEALTHY", "UP"].includes(comps.data?.gateway?.status ?? "") &&
          comps.data?.live_trading?.live_trading_state !== "DISABLED"
        ? "ok"
        : "paused";

  const rows: { name: string; level: Level; note: string }[] = [
    { name: "Website", level: "ok", note: "You are reading it." },
    {
      name: "API and accounts",
      level: level(live, live.data?.status === "ok"),
      note: "Sign-in, settings, billing and your dashboard data.",
    },
    {
      name: "Gold market data",
      level: level(tick, Boolean(tick.data?.tick)),
      note: tick.data?.market_open === false ? "Market closed (weekend or holiday)." : "Live XAUUSD price and charts.",
    },
    {
      name: "QuantForg AI",
      level: level(comps, comps.data?.ai?.status === "HEALTHY"),
      note: "Assistant, chart screenshot analysis and morning brief.",
    },
    {
      name: "Automated trading",
      level: trading,
      note:
        trading === "paused"
          ? "The robot is not opening new trades right now. Open positions keep the stop loss and target set at the broker."
          : "The robot opens trades when its conditions and your risk limits allow.",
    },
  ];
  const worst: Level = rows.some((r) => r.level === "down")
    ? "down"
    : rows.some((r) => r.level === "degraded")
      ? "degraded"
      : rows.some((r) => r.level === "paused")
        ? "paused"
        : rows.some((r) => r.level === "checking")
          ? "checking"
          : "ok";

  return (
    <div className="min-h-screen bg-[var(--bg)] text-[var(--fg)]">
      <PricingHeader active="home" />
      <main id="main-content" className="mx-auto w-full max-w-3xl px-4 pb-16 pt-10 sm:px-6">
        <h1 className="text-3xl font-semibold tracking-tight">System status</h1>
        <p className="mt-2 flex items-center gap-2 text-[var(--muted)]">
          <span className={`inline-block h-2.5 w-2.5 rounded-full ${DOT[worst]}`} aria-hidden />
          {worst === "ok"
            ? "All systems operational."
            : worst === "checking"
              ? "Checking…"
              : "Some services are affected. Details below."}
        </p>
        <ul className="mt-8 divide-y divide-[var(--border)] rounded-xl border border-[var(--border)]">
          {rows.map((r) => (
            <li key={r.name} className="flex items-start justify-between gap-4 p-4">
              <div>
                <p className="font-medium">{r.name}</p>
                <p className="text-sm text-[var(--muted)]">{r.note}</p>
              </div>
              <span className="flex shrink-0 items-center gap-2 text-sm">
                <span className={`inline-block h-2.5 w-2.5 rounded-full ${DOT[r.level]}`} aria-hidden />
                {WORD[r.level]}
              </span>
            </li>
          ))}
        </ul>
        <p className="mt-4 text-xs text-[var(--muted)]">Refreshes every 30 seconds.</p>
      </main>
      <PricingFooter />
    </div>
  );
}
