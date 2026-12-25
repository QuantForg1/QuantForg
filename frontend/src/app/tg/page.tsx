"use client";

import { Bell, CalendarClock, LineChart, ShieldCheck } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { BrandLogo } from "@/components/brand/brand-logo";
import { getRuntimeApiBaseUrl } from "@/lib/env";

type TgWebApp = {
  initData: string;
  ready: () => void;
  expand: () => void;
  colorScheme?: "light" | "dark";
  openLink?: (url: string) => void;
};

type Summary = {
  journal?: {
    trades_30d: number;
    net_30d: number | null;
    win_rate_30d: number | null;
    currency: string;
    accounts: { label: string; equity: number | null; currency: string | null; online: boolean; trade_mode: string | null }[];
  };
  prop?: { name: string; state: string; daily_used_pct?: number; max_used_pct?: number; target_pct_done?: number | null }[];
  news?: { title: string; country: string; scheduled_at: string }[];
  trial?: { state: string; days_left?: number };
};

type State =
  | { kind: "loading" }
  | { kind: "outside" }
  | { kind: "unlinked"; name: string }
  | { kind: "error"; message: string }
  | { kind: "ready"; name: string; data: Summary };

const SITE = "https://www.quantforg.com";

function tg(): TgWebApp | null {
  if (typeof window === "undefined") return null;
  const w = window as unknown as { Telegram?: { WebApp?: TgWebApp } };
  return w.Telegram?.WebApp ?? null;
}

function money(v: number | null | undefined, cur = "USD"): string {
  if (v == null || Number.isNaN(v)) return "–";
  const sign = v > 0 ? "+" : "";
  return `${sign}${v.toLocaleString("en-US", { maximumFractionDigits: 2 })} ${cur}`;
}

function open(path: string) {
  const app = tg();
  const url = `${SITE}${path}`;
  if (app?.openLink) app.openLink(url);
  else window.open(url, "_blank", "noopener");
}

function Panel({ icon: Icon, title, children }: { icon: typeof Bell; title: string; children: React.ReactNode }) {
  return (
    <section className="rounded-2xl border border-[var(--border)] bg-[var(--bg-elevated)] p-4">
      <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold text-[var(--fg)]">
        <Icon className="size-4 text-[var(--accent)]" aria-hidden /> {title}
      </h2>
      {children}
    </section>
  );
}

function eventTime(e: { scheduled_at: string }): string {
  const raw = e.scheduled_at;
  const d = new Date(raw);
  return Number.isNaN(d.getTime()) ? raw : d.toLocaleString(undefined, { weekday: "short", hour: "2-digit", minute: "2-digit" });
}

export default function TelegramMiniApp() {
  const [state, setState] = useState<State>({ kind: "loading" });

  const load = useCallback(async () => {
    const app = tg();
    if (!app || !app.initData) {
      setState({ kind: "outside" });
      return;
    }
    app.ready();
    app.expand();
    const base = getRuntimeApiBaseUrl();
    try {
      const s = await fetch(`${base}/growth/telegram/session`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ init_data: app.initData }),
      });
      if (!s.ok) throw new Error("Could not sign you in. Close and reopen the app.");
      const sess = (await s.json()) as { linked: boolean; first_name: string; session?: string };
      if (!sess.linked || !sess.session) {
        setState({ kind: "unlinked", name: sess.first_name });
        return;
      }
      const r = await fetch(`${base}/growth/telegram/summary`, { headers: { "X-QF-Tg": sess.session } });
      if (!r.ok) throw new Error("Your summary could not load. Pull down to try again.");
      setState({ kind: "ready", name: sess.first_name, data: (await r.json()) as Summary });
    } catch (e) {
      setState({ kind: "error", message: e instanceof Error ? e.message : "Something went wrong." });
    }
  }, []);

  useEffect(() => {
    // Wait up to ~4 s for telegram-web-app.js on slow phones.
    let tries = 0;
    const id = setInterval(() => {
      tries += 1;
      if (tg() || tries >= 20) {
        clearInterval(id);
        void load();
      }
    }, 200);
    return () => clearInterval(id);
  }, [load]);

  return (
    <main className="mx-auto min-h-dvh w-full max-w-md space-y-4 px-4 pb-10 pt-5">
      <header className="flex items-center justify-between">
        <BrandLogo size={30} caption={false} />
        {state.kind === "ready" ? <span className="text-sm text-[var(--fg-muted)]">Hi {state.name}</span> : null}
      </header>

      {state.kind === "loading" ? (
        <div className="space-y-3">
          {[0, 1, 2].map((i) => (
            <div key={i} className="h-28 animate-pulse rounded-2xl bg-[var(--surface-2)]" />
          ))}
        </div>
      ) : null}

      {state.kind === "outside" ? (
        <Panel icon={Bell} title="Open this inside Telegram">
          <p className="text-sm leading-6 text-[var(--fg-muted)]">
            This page is the QuantForg mini app. Open the QuantForg bot in Telegram and tap the QuantForg menu button.
          </p>
          <a href="/dashboard" className="mt-3 inline-block text-sm font-medium text-[var(--accent)] underline">
            Go to the website instead
          </a>
        </Panel>
      ) : null}

      {state.kind === "unlinked" ? (
        <Panel icon={Bell} title={`Welcome${state.name ? `, ${state.name}` : ""}`}>
          <p className="text-sm leading-6 text-[var(--fg-muted)]">
            Link this Telegram account to QuantForg first. On the website open Settings, find Telegram and tap Connect.
            Then come back here.
          </p>
          <div className="mt-3 flex gap-2">
            <button className="qf-btn-primary h-10 rounded-lg px-4 text-sm font-semibold" onClick={() => open("/settings")}>
              Open Settings
            </button>
            <button className="h-10 rounded-lg border border-[var(--border)] px-4 text-sm" onClick={() => void load()}>
              I linked it
            </button>
          </div>
        </Panel>
      ) : null}

      {state.kind === "error" ? (
        <Panel icon={Bell} title="Something went wrong">
          <p className="text-sm text-[var(--fg-muted)]">{state.message}</p>
          <button className="mt-3 h-10 rounded-lg border border-[var(--border)] px-4 text-sm" onClick={() => void load()}>
            Try again
          </button>
        </Panel>
      ) : null}

      {state.kind === "ready" ? (
        <>
          {state.data.trial?.state === "active" ? (
            <p className="rounded-xl bg-[var(--accent-soft)] px-3 py-2 text-sm text-[var(--accent)]">
              Demo trial: {state.data.trial.days_left} days left
            </p>
          ) : null}
          <Panel icon={LineChart} title="Last 30 days">
            {state.data.journal ? (
              <>
                <div className="grid grid-cols-3 gap-2 text-center">
                  <div>
                    <p className="text-xs text-[var(--fg-muted)]">Net</p>
                    <p
                      className="text-base font-semibold tabular-nums"
                      style={{ color: (state.data.journal.net_30d ?? 0) >= 0 ? "var(--success)" : "var(--danger)" }}
                    >
                      {money(state.data.journal.net_30d, state.data.journal.currency)}
                    </p>
                  </div>
                  <div>
                    <p className="text-xs text-[var(--fg-muted)]">Trades</p>
                    <p className="text-base font-semibold tabular-nums">{state.data.journal.trades_30d}</p>
                  </div>
                  <div>
                    <p className="text-xs text-[var(--fg-muted)]">Win rate</p>
                    <p className="text-base font-semibold tabular-nums">
                      {state.data.journal.win_rate_30d == null ? "–" : `${Math.round(state.data.journal.win_rate_30d)}%`}
                    </p>
                  </div>
                </div>
                {state.data.journal.accounts.length ? (
                  <ul className="mt-3 divide-y divide-[var(--border)] text-sm">
                    {state.data.journal.accounts.map((a) => (
                      <li key={a.label} className="flex items-center justify-between gap-2 py-2">
                        <span className="min-w-0 truncate">
                          <span className={a.online ? "text-[var(--success)]" : "text-[var(--fg-subtle)]"}>●</span> {a.label}
                          {a.trade_mode === "demo" ? <span className="ml-1 text-xs text-[var(--fg-muted)]">demo</span> : null}
                        </span>
                        <span className="tabular-nums text-[var(--fg-muted)]">
                          {a.equity == null ? "–" : `${a.equity.toLocaleString("en-US", { maximumFractionDigits: 2 })} ${a.currency ?? ""}`}
                        </span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-3 text-sm text-[var(--fg-muted)]">
                    No MT5 account linked yet.{" "}
                    <button className="text-[var(--accent)] underline" onClick={() => open("/my-journal")}>
                      Link one
                    </button>
                  </p>
                )}
              </>
            ) : (
              <p className="text-sm text-[var(--fg-muted)]">Your journal is not available right now.</p>
            )}
          </Panel>

          {state.data.prop && state.data.prop.length > 0 ? (
            <Panel icon={ShieldCheck} title="Prop challenges">
              <ul className="space-y-3">
                {state.data.prop.map((p) => (
                  <li key={p.name}>
                    <p className="text-sm font-medium">{p.name}</p>
                    <div className="mt-1 grid grid-cols-2 gap-2 text-xs text-[var(--fg-muted)]">
                      <span>Daily limit used: {Math.round(p.daily_used_pct ?? 0)}%</span>
                      <span>Max loss used: {Math.round(p.max_used_pct ?? 0)}%</span>
                    </div>
                  </li>
                ))}
              </ul>
            </Panel>
          ) : null}

          <Panel icon={CalendarClock} title="High-impact news (next 3 days)">
            {state.data.news && state.data.news.length ? (
              <ul className="divide-y divide-[var(--border)] text-sm">
                {state.data.news.map((n, i) => (
                  <li key={i} className="flex items-center justify-between gap-3 py-2">
                    <span className="min-w-0 truncate">
                      <span className="mr-1.5 font-semibold">{n.country}</span>
                      {n.title}
                    </span>
                    <span className="shrink-0 text-xs text-[var(--fg-muted)]">{eventTime(n)}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-[var(--fg-muted)]">No high-impact events in the next 3 days.</p>
            )}
          </Panel>

          <div className="grid grid-cols-2 gap-2">
            {[
              ["My journal", "/my-journal"],
              ["Robot", "/robot-control-center"],
              ["Competition", "/competitions"],
              ["Free tools", "/tools"],
            ].map(([label, path]) => (
              <button
                key={path}
                className="h-11 rounded-xl border border-[var(--border)] bg-[var(--bg-elevated)] text-sm font-medium"
                onClick={() => open(path)}
              >
                {label}
              </button>
            ))}
          </div>
        </>
      ) : null}
    </main>
  );
}
