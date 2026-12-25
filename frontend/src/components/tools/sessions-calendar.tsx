"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { ToolShell } from "@/components/tools/tool-shell";
import { Panel } from "@/components/tools/tool-kit";
import { apiFetch } from "@/lib/api/client";
import { forexOpen, SESSIONS, sessionOpen, sessionTimeIn } from "@/lib/tools/calc";
import { cn } from "@/lib/utils";

function useNow(ms = 30_000): Date | null {
  const [now, setNow] = useState<Date | null>(null);
  useEffect(() => {
    setNow(new Date());
    const t = setInterval(() => setNow(new Date()), ms);
    return () => clearInterval(t);
  }, [ms]);
  return now;
}

function viewerZone(): string {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
  } catch {
    return "UTC";
  }
}

export function SessionsTool() {
  const now = useNow();
  const tz = useMemo(() => (now ? viewerZone() : "UTC"), [now]);
  const open = now ? forexOpen(now) : null;
  const clock = now
    ? new Intl.DateTimeFormat("en-GB", { timeZone: tz, hour: "2-digit", minute: "2-digit", weekday: "long" }).format(now)
    : "";
  const london = SESSIONS.find((s) => s.id === "london")!;
  const ny = SESSIONS.find((s) => s.id === "newyork")!;
  const overlapNow = now ? sessionOpen(london, now) && sessionOpen(ny, now) : false;
  return (
    <ToolShell
      slug="sessions"
      title="Forex market hours"
      intro="The forex market runs from Sunday evening to Friday evening, passing from Sydney to Tokyo, London and New York. Times below are in your own time zone and follow daylight saving automatically."
      faq={[
        { q: "When does gold move most?", a: "Usually in the London morning and during the London and New York overlap, when US data such as NFP and CPI comes out. Spreads are often widest just after the daily close and on Monday's open." },
        { q: "Is forex open on weekends?", a: "No. The market closes on Friday at 17:00 New York time and reopens on Sunday at 17:00 New York time. Prices can gap between the two." },
        { q: "What is Kigali time for the London open?", a: "London opens at 08:00 London time: 10:00 in Kigali in winter and 09:00 in summer. The table shows today's times in your zone." },
      ]}
    >
      <Panel>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs uppercase tracking-wide text-[var(--fg-subtle)]">Your time ({tz})</p>
            <p className="mt-1 text-2xl font-semibold tabular-nums text-[var(--fg)]">{clock || "—"}</p>
          </div>
          <span
            className={cn(
              "inline-flex items-center gap-2 rounded-full border px-3 py-1 text-sm font-medium",
              open ? "border-[var(--success)] text-[var(--success)]" : "border-[var(--border)] text-[var(--fg-muted)]",
            )}
          >
            <span className={cn("h-2 w-2 rounded-full", open ? "bg-[var(--success)]" : "bg-[var(--fg-subtle)]")} />
            {open == null ? "Checking…" : open ? "Forex market open" : "Forex market closed"}
          </span>
        </div>
        {overlapNow ? (
          <p className="mt-4 rounded-[var(--radius-sm)] bg-[color-mix(in_srgb,var(--accent)_12%,transparent)] px-3 py-2 text-sm text-[var(--fg)]">
            London and New York are both open now: the busiest hours for gold and the dollar.
          </p>
        ) : null}
        <div className="mt-6 overflow-hidden rounded-[var(--radius-sm)] border border-[var(--border)]">
          <table className="w-full text-sm">
            <thead className="bg-[var(--surface-2)] text-left text-xs text-[var(--fg-muted)]">
              <tr>
                <th className="px-4 py-2.5 font-medium">Session</th>
                <th className="px-4 py-2.5 font-medium">Opens</th>
                <th className="px-4 py-2.5 font-medium">Closes</th>
                <th className="px-4 py-2.5 text-right font-medium">Now</th>
              </tr>
            </thead>
            <tbody>
              {SESSIONS.map((s) => {
                const on = now ? sessionOpen(s, now) : false;
                return (
                  <tr key={s.id} className="border-t border-[var(--border)]">
                    <td className="px-4 py-3 font-medium text-[var(--fg)]">{s.name}</td>
                    <td className="px-4 py-3 tabular-nums text-[var(--fg-muted)]">{now ? sessionTimeIn(s, "open", tz, now) : "—"}</td>
                    <td className="px-4 py-3 tabular-nums text-[var(--fg-muted)]">{now ? sessionTimeIn(s, "close", tz, now) : "—"}</td>
                    <td className="px-4 py-3 text-right">
                      <span className={cn("text-xs font-semibold", on ? "text-[var(--success)]" : "text-[var(--fg-subtle)]")}>
                        {on ? "Open" : "Closed"}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <p className="mt-3 text-xs text-[var(--fg-subtle)]">
          Sessions use each city&apos;s normal business hours (08:00–17:00 London and New York, 09:00–18:00 Tokyo, 07:00–16:00 Sydney). Brokers&apos; own hours can differ slightly.
        </p>
      </Panel>
    </ToolShell>
  );
}

type CalEvent = {
  id: string;
  title: string;
  country: string;
  impact: string;
  high: boolean;
  scheduled_at: string;
  forecast: string | null;
  previous: string | null;
  actual: string | null;
};

export function EconomicCalendarView({ showAlertsLink = false }: { showAlertsLink?: boolean }) {
  const [highOnly, setHighOnly] = useState(true);
  const [ccy, setCcy] = useState("ALL");
  const q = useQuery({
    queryKey: ["public", "economic-calendar"],
    queryFn: () =>
      apiFetch<{ configured: boolean; events: CalEvent[] }>("/public/market/economic-calendar?days=7", {
        auth: false,
        silent: true,
      }),
    staleTime: 5 * 60_000,
    refetchInterval: 10 * 60_000,
  });
  const now = useNow(60_000);
  const tz = useMemo(() => (now ? viewerZone() : "UTC"), [now]);
  const events = (q.data?.events ?? []).filter((e) => (!highOnly || e.high) && (ccy === "ALL" || e.country === ccy));
  const currencies = Array.from(new Set((q.data?.events ?? []).map((e) => e.country))).sort();
  const byDay = new Map<string, CalEvent[]>();
  for (const e of events) {
    const day = new Intl.DateTimeFormat("en-GB", { timeZone: tz, weekday: "long", day: "numeric", month: "long" }).format(new Date(e.scheduled_at));
    byDay.set(day, [...(byDay.get(day) ?? []), e]);
  }
  const fmtTime = (iso: string) =>
    new Intl.DateTimeFormat("en-GB", { timeZone: tz, hour: "2-digit", minute: "2-digit" }).format(new Date(iso));

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <div role="radiogroup" aria-label="Impact" className="inline-flex rounded-[var(--radius-sm)] border border-[var(--border)] p-1">
          {[
            { v: true, l: "High impact" },
            { v: false, l: "All events" },
          ].map((o) => (
            <button
              key={o.l}
              type="button"
              role="radio"
              aria-checked={highOnly === o.v}
              onClick={() => setHighOnly(o.v)}
              className={cn(
                "h-8 rounded-[calc(var(--radius-sm)-2px)] px-3 text-sm font-medium",
                highOnly === o.v ? "bg-[var(--accent)] text-[var(--accent-fg)]" : "text-[var(--fg-muted)] hover:text-[var(--fg)]",
              )}
            >
              {o.l}
            </button>
          ))}
        </div>
        <select
          aria-label="Currency"
          value={ccy}
          onChange={(e) => setCcy(e.target.value)}
          className="h-10 rounded-[var(--radius-sm)] border border-[var(--border)] bg-[var(--bg-elevated)] px-3 text-sm text-[var(--fg)]"
        >
          <option value="ALL">All currencies</option>
          {currencies.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
        <span className="text-xs text-[var(--fg-subtle)]">Times in {tz}</span>
        {showAlertsLink ? (
          <Link href="/notifications" className="ml-auto text-sm font-medium text-[var(--accent)] hover:underline">
            Get an alert before high-impact news
          </Link>
        ) : null}
      </div>

      {q.isLoading ? (
        <p className="text-sm text-[var(--fg-muted)]">Loading this week&apos;s events…</p>
      ) : q.isError || (q.data && !q.data.configured) ? (
        <p className="rounded-[var(--radius-sm)] border border-[var(--border)] px-4 py-3 text-sm text-[var(--fg-muted)]">
          The economic calendar is unavailable right now. Please try again later.
        </p>
      ) : events.length === 0 ? (
        <p className="rounded-[var(--radius-sm)] border border-[var(--border)] px-4 py-3 text-sm text-[var(--fg-muted)]">
          No {highOnly ? "high-impact " : ""}events this week{ccy !== "ALL" ? ` for ${ccy}` : ""}.
        </p>
      ) : (
        <div className="space-y-5">
          {[...byDay.entries()].map(([day, list]) => (
            <section key={day}>
              <h3 className="mb-2 text-sm font-semibold text-[var(--fg)]">{day}</h3>
              <ul className="divide-y divide-[var(--border)] rounded-[var(--radius-sm)] border border-[var(--border)] sm:hidden">
                {list.map((e) => {
                  const past = now ? new Date(e.scheduled_at) < now : false;
                  return (
                    <li key={`m-${e.scheduled_at}-${e.country}-${e.title}`} className={cn("flex gap-3 px-3 py-3", past && "opacity-60")}>
                      <span className="w-12 shrink-0 pt-0.5 text-sm tabular-nums text-[var(--fg-muted)]">{fmtTime(e.scheduled_at)}</span>
                      <span className="min-w-0 flex-1">
                        <span className="flex items-start gap-2 text-sm text-[var(--fg)]">
                          <span
                            aria-label={e.high ? "High impact" : `${e.impact} impact`}
                            className={cn("mt-1.5 h-2 w-2 shrink-0 rounded-full", e.high ? "bg-[var(--danger)]" : e.impact.toLowerCase() === "medium" ? "bg-[var(--warning)]" : "bg-[var(--fg-subtle)]")}
                          />
                          <span>
                            <span className="font-semibold">{e.country}</span> {e.title}
                          </span>
                        </span>
                        <span className="mt-1 block pl-4 text-xs tabular-nums text-[var(--fg-muted)]">
                          Forecast {e.forecast ?? "—"} · Previous {e.previous ?? "—"}
                          {e.actual ? <span className="font-semibold text-[var(--fg)]"> · Actual {e.actual}</span> : null}
                        </span>
                      </span>
                    </li>
                  );
                })}
              </ul>
              <div className="hidden overflow-x-auto rounded-[var(--radius-sm)] border border-[var(--border)] sm:block">
                <table className="w-full min-w-[520px] text-sm">
                  <thead className="bg-[var(--surface-2)] text-left text-xs text-[var(--fg-muted)]">
                    <tr>
                      <th className="w-16 px-3 py-2 font-medium">Time</th>
                      <th className="w-16 px-3 py-2 font-medium">Ccy</th>
                      <th className="px-3 py-2 font-medium">Event</th>
                      <th className="w-24 px-3 py-2 text-right font-medium">Forecast</th>
                      <th className="w-24 px-3 py-2 text-right font-medium">Previous</th>
                      <th className="w-24 px-3 py-2 text-right font-medium">Actual</th>
                    </tr>
                  </thead>
                  <tbody>
                    {list.map((e) => {
                      const past = now ? new Date(e.scheduled_at) < now : false;
                      return (
                        <tr key={`${e.scheduled_at}-${e.country}-${e.title}`} className={cn("border-t border-[var(--border)]", past && "opacity-60")}>
                          <td className="px-3 py-2.5 tabular-nums text-[var(--fg-muted)]">{fmtTime(e.scheduled_at)}</td>
                          <td className="px-3 py-2.5 font-medium text-[var(--fg)]">{e.country}</td>
                          <td className="px-3 py-2.5 text-[var(--fg)]">
                            <span className="inline-flex items-center gap-2">
                              <span
                                aria-label={e.high ? "High impact" : `${e.impact} impact`}
                                className={cn("h-2 w-2 shrink-0 rounded-full", e.high ? "bg-[var(--danger)]" : e.impact.toLowerCase() === "medium" ? "bg-[var(--warning)]" : "bg-[var(--fg-subtle)]")}
                              />
                              {e.title}
                            </span>
                          </td>
                          <td className="px-3 py-2.5 text-right tabular-nums text-[var(--fg-muted)]">{e.forecast ?? "—"}</td>
                          <td className="px-3 py-2.5 text-right tabular-nums text-[var(--fg-muted)]">{e.previous ?? "—"}</td>
                          <td className="px-3 py-2.5 text-right tabular-nums font-medium text-[var(--fg)]">{e.actual ?? "—"}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </section>
          ))}
        </div>
      )}
    </div>
  );
}

export function EconomicCalendarTool() {
  return (
    <ToolShell
      slug="economic-calendar"
      title="Economic calendar"
      intro="This week's scheduled releases in your local time. Red marks high-impact events such as NFP, CPI and FOMC, when gold can move several dollars in seconds and spreads widen."
      faq={[
        { q: "Which news moves gold the most?", a: "US releases: Non-Farm Payrolls, CPI inflation, FOMC rate decisions and Fed speeches. They change expectations for US interest rates and the dollar, which gold reacts to." },
        { q: "Should I trade during the news?", a: "Many traders avoid opening trades a few minutes before and after high-impact news because spreads widen and stops can be filled at worse prices. QuantForg customers can get an alert before each event." },
      ]}
    >
      <Panel>
        <EconomicCalendarView />
      </Panel>
    </ToolShell>
  );
}
