"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Award, CalendarCheck, ChevronDown, Flame, Lock, MessageCircle, Send, ShieldCheck, Sparkles } from "lucide-react";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import { LinkAccountDialog } from "@/components/connect/link-account-dialog";
import { PageMotion } from "@/components/desk/motion";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Switch } from "@/components/ui/switch";
import { habitsApi, scoreTone, type DayScore, type Plan, type TraderReport } from "@/lib/habits/api";
import { cn } from "@/lib/utils";

const field =
  "h-11 w-full min-w-0 rounded-[var(--radius-sm)] border border-[var(--border-strong)] bg-[var(--surface-2)] px-3 text-base text-[var(--fg)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)] sm:text-sm";

function money(v: number | null | undefined, cur: string) {
  if (v == null) return "–";
  return `${v > 0 ? "+" : ""}${v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} ${cur}`;
}

function ScoreRing({ score, size = 132 }: { score: number | null; size?: number }) {
  const r = (size - 14) / 2;
  const c = 2 * Math.PI * r;
  const v = score ?? 0;
  const color = scoreTone(score);
  return (
    <div className="relative shrink-0" style={{ width: size, height: size }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} className="-rotate-90" aria-hidden>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--surface-3)" strokeWidth={10} />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={color}
          strokeWidth={10}
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={c * (1 - v / 100)}
          style={{ transition: "stroke-dashoffset 600ms ease" }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-3xl font-semibold tabular-nums" style={{ color: score == null ? "var(--fg-subtle)" : "var(--fg)" }}>
          {score ?? "–"}
        </span>
        <span className="text-[11px] font-medium text-[var(--fg-subtle)]">out of 100</span>
      </div>
    </div>
  );
}

/** Last 30 calendar days; empty squares are days without trades. */
function DayStrip({ days }: { days: DayScore[] }) {
  const cells = useMemo(() => {
    const map = new Map(days.map((d) => [d.date, d]));
    const out: { date: string; d?: DayScore }[] = [];
    const end = new Date();
    for (let i = 29; i >= 0; i--) {
      const dt = new Date(end);
      dt.setDate(end.getDate() - i);
      const key = `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, "0")}-${String(dt.getDate()).padStart(2, "0")}`;
      out.push({ date: key, d: map.get(key) });
    }
    return out;
  }, [days]);
  return (
    <div>
      <div className="grid grid-cols-[repeat(15,minmax(0,1fr))] gap-1.5 sm:grid-cols-[repeat(30,minmax(0,1fr))]">
        {cells.map(({ date, d }) => (
          <div
            key={date}
            title={d ? `${date}: ${d.score}/100, ${d.trades} trades` : `${date}: no trades`}
            className="aspect-square rounded-[5px] border"
            style={
              d
                ? { background: `color-mix(in srgb, ${scoreTone(d.score)} 70%, transparent)`, borderColor: "transparent" }
                : { background: "transparent", borderColor: "var(--border)" }
            }
          />
        ))}
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-[var(--fg-subtle)]">
        <span>Last 30 days</span>
        {[
          ["80–100", "var(--success)"],
          ["60–79", "var(--warning)"],
          ["under 60", "var(--danger)"],
        ].map(([l, c]) => (
          <span key={l} className="inline-flex items-center gap-1.5">
            <span className="size-2.5 rounded-[3px]" style={{ background: c }} /> {l}
          </span>
        ))}
        <span className="inline-flex items-center gap-1.5">
          <span className="size-2.5 rounded-[3px] border border-[var(--border)]" /> no trades
        </span>
      </div>
    </div>
  );
}

function PlanEditor({ plan, saved }: { plan: Plan; saved: boolean }) {
  const qc = useQueryClient();
  const [f, setF] = useState<Plan>(plan);
  useEffect(() => setF(plan), [plan]);
  const save = useMutation({
    mutationFn: () => habitsApi.savePlan(f),
    onSuccess: (d) => {
      qc.setQueryData(["habits"], d);
      toast.success("Your trading plan is saved. Every day is scored against it.");
    },
    onError: (e: Error) => toast.error(e.message),
  });
  const num = (k: keyof Plan, label: string, hint: string, suffix: string, step = "0.1") => (
    <label className="block min-w-0">
      <span className="mb-1 block text-xs font-medium text-[var(--fg-muted)]">{label}</span>
      <span className="relative block">
        <input
          type="number"
          inputMode="decimal"
          step={step}
          value={String(f[k])}
          onChange={(e) => setF((x) => ({ ...x, [k]: Number(e.target.value) }))}
          className={cn(field, "pr-14")}
        />
        <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-xs text-[var(--fg-subtle)]">{suffix}</span>
      </span>
      <span className="mt-1 block text-[11px] leading-4 text-[var(--fg-subtle)]">{hint}</span>
    </label>
  );
  return (
    <Card>
      <CardContent className="p-5">
        <div className="flex items-start justify-between gap-3">
          <div>
            <p className="flex items-center gap-2 text-base font-semibold text-[var(--fg)]">
              <ShieldCheck className="size-4 text-[var(--accent)]" aria-hidden /> Your trading plan
            </p>
            <p className="mt-1 text-sm text-[var(--fg-muted)]">
              {saved ? "Each trading day is scored against these rules." : "Set your own rules. Until you save, standard rules are used."}
            </p>
          </div>
        </div>
        <div className="mt-5 grid grid-cols-2 gap-x-3 gap-y-4 lg:grid-cols-4">
          {num("max_risk_pct", "Risk per trade", "Largest loss on one trade", "% bal.")}
          {num("max_trades_per_day", "Trades per day", "Most trades in one day", "trades", "1")}
          {num("daily_stop_pct", "Daily stop", "Stop trading after this loss", "% bal.")}
          {num("cooldown_min", "Pause after a loss", "No new trade for", "min", "1")}
        </div>
        <div className="mt-4 flex items-center justify-between gap-4 rounded-[var(--radius-sm)] border border-[var(--border)] bg-[var(--surface-2)] px-4 py-3">
          <div className="min-w-0">
            <p className="text-sm font-medium text-[var(--fg)]">Every trade needs a stop loss</p>
            <p className="text-xs text-[var(--fg-subtle)]">Trades closed with no stop loss count against the score</p>
          </div>
          <Switch checked={f.require_sl} onCheckedChange={(v) => setF((x) => ({ ...x, require_sl: v }))} aria-label="Every trade needs a stop loss" />
        </div>
        <Button className="mt-4 h-11 w-full sm:w-auto" onClick={() => save.mutate()} disabled={save.isPending}>
          {save.isPending ? "Saving…" : "Save my plan"}
        </Button>
      </CardContent>
    </Card>
  );
}

function ReportView({ r }: { r: TraderReport }) {
  const s = r.stats;
  return (
    <div className="space-y-3">
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        {[
          ["Trades", String(s.trades)],
          ["Result", money(s.net, r.currency)],
          ["Won", s.win_rate == null ? "–" : `${s.win_rate}%`],
          ["Discipline", r.score == null ? "–" : `${r.score}/100`],
        ].map(([k, v]) => (
          <div key={k} className="rounded-[var(--radius-sm)] border border-[var(--border)] px-3 py-2">
            <p className="text-[11px] text-[var(--fg-subtle)]">{k}</p>
            <p className="text-sm font-semibold tabular-nums text-[var(--fg)]">{v}</p>
          </div>
        ))}
      </div>
      {r.broken.length ? (
        <ul className="space-y-1 text-sm text-[var(--warning)]">
          {r.broken.map((b) => (
            <li key={b.id}>
              • {b.text}
              {r.kind === "weekly" ? ` (${b.days} day${b.days === 1 ? "" : "s"})` : ""}
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-sm text-[var(--success)]">Every rule in your plan was respected.</p>
      )}
      {r.coach ? (
        <div className="rounded-[var(--radius-sm)] border border-[color-mix(in_srgb,var(--accent)_30%,transparent)] bg-[var(--accent-soft)] p-3">
          <p className="mb-1 flex items-center gap-1.5 text-xs font-semibold text-[var(--accent)]">
            <Sparkles className="size-3.5" aria-hidden /> QuantForg AI coach
          </p>
          <p className="whitespace-pre-line text-sm leading-6 text-[var(--fg)]">{r.coach}</p>
        </div>
      ) : null}
    </div>
  );
}

function Reports() {
  const qc = useQueryClient();
  const prefs = useQuery({ queryKey: ["habits", "prefs"], queryFn: habitsApi.prefs });
  const list = useQuery({ queryKey: ["habits", "reports"], queryFn: habitsApi.reports });
  const [preview, setPreview] = useState<TraderReport | null>(null);
  const [openId, setOpenId] = useState<string | null>(null);
  const save = useMutation({
    mutationFn: habitsApi.savePrefs,
    onSuccess: (d) => {
      qc.setQueryData(["habits", "prefs"], d);
      toast.success("Report settings saved.");
    },
    onError: (e: Error) => toast.error(e.message),
  });
  const gen = useMutation({
    mutationFn: habitsApi.preview,
    onSuccess: (d, kind) => {
      if (!d.report) toast.message(kind === "daily" ? "No closed trades today yet." : "No closed trades in the last 7 days.");
      setPreview(d.report);
    },
    onError: (e: Error) => toast.error(e.message),
  });
  const p = prefs.data;
  return (
    <Card>
      <CardContent className="p-5">
        <p className="flex items-center gap-2 text-base font-semibold text-[var(--fg)]">
          <CalendarCheck className="size-4 text-[var(--accent)]" aria-hidden /> Daily and weekly reports
        </p>
        <p className="mt-1 text-sm text-[var(--fg-muted)]">
          A short summary of your trades with three coaching lines, sent to your phone and Telegram.
        </p>
        {p ? (
          <div className="mt-4 space-y-3">
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="flex items-center justify-between gap-3 rounded-[var(--radius-sm)] border border-[var(--border)] bg-[var(--surface-2)] px-4 py-3">
                <span className="text-sm text-[var(--fg)]">Every evening</span>
                <Switch checked={p.daily} onCheckedChange={(v) => save.mutate({ daily: v })} aria-label="Daily report" />
              </div>
              <div className="flex items-center justify-between gap-3 rounded-[var(--radius-sm)] border border-[var(--border)] bg-[var(--surface-2)] px-4 py-3">
                <span className="text-sm text-[var(--fg)]">Every Sunday (week)</span>
                <Switch checked={p.weekly} onCheckedChange={(v) => save.mutate({ weekly: v })} aria-label="Weekly report" />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <label className="block min-w-0">
                <span className="mb-1 block text-xs font-medium text-[var(--fg-muted)]">Coach language</span>
                <select className={field} value={p.language} onChange={(e) => save.mutate({ language: e.target.value })}>
                  {Object.entries(p.languages).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v}
                    </option>
                  ))}
                </select>
              </label>
              <label className="block min-w-0">
                <span className="mb-1 block text-xs font-medium text-[var(--fg-muted)]">Send at</span>
                <select className={field} value={p.hour} onChange={(e) => save.mutate({ hour: Number(e.target.value) })}>
                  {Array.from({ length: 24 }, (_, h) => (
                    <option key={h} value={h}>
                      {String(h).padStart(2, "0")}:00
                    </option>
                  ))}
                </select>
              </label>
            </div>
          </div>
        ) : (
          <div className="mt-4 h-28 animate-pulse rounded-[var(--radius-sm)] bg-[var(--surface-2)]" />
        )}
        <div className="mt-4 flex flex-wrap gap-2">
          <Button variant="secondary" onClick={() => gen.mutate("daily")} disabled={gen.isPending}>
            Today&apos;s report
          </Button>
          <Button variant="secondary" onClick={() => gen.mutate("weekly")} disabled={gen.isPending}>
            This week
          </Button>
        </div>
        {gen.isPending ? <div className="mt-4 h-24 animate-pulse rounded-[var(--radius-sm)] bg-[var(--surface-2)]" /> : null}
        {preview && !gen.isPending ? (
          <div className="mt-4 rounded-[var(--radius-os)] border border-[var(--border)] p-4">
            <p className="mb-3 text-sm font-semibold text-[var(--fg)]">{preview.kind === "daily" ? "Today" : "This week"}</p>
            <ReportView r={preview} />
          </div>
        ) : null}
        {list.data && list.data.reports.length > 0 ? (
          <div className="mt-5 border-t border-[var(--border)] pt-4">
            <p className="mb-2 text-sm font-semibold text-[var(--fg)]">Sent reports</p>
            <ul className="divide-y divide-[var(--border)]">
              {list.data.reports.map((r) => {
                const id = r.id ?? `${r.kind}-${r.period}`;
                const open = openId === id;
                return (
                  <li key={id}>
                    <button
                      type="button"
                      onClick={() => setOpenId(open ? null : id)}
                      className="flex w-full items-center justify-between gap-3 py-3 text-left"
                      aria-expanded={open}
                    >
                      <span className="min-w-0">
                        <span className="block text-sm font-medium text-[var(--fg)]">
                          {r.kind === "daily" ? "Daily" : "Weekly"} · {r.kind === "daily" ? r.to : `${r.from} – ${r.to}`}
                        </span>
                        <span className="block text-xs text-[var(--fg-subtle)]">
                          {r.stats.trades} trades · {money(r.stats.net, r.currency)}
                          {r.score != null ? ` · score ${r.score}` : ""}
                        </span>
                      </span>
                      <ChevronDown className={cn("size-4 shrink-0 text-[var(--fg-subtle)] transition-transform", open && "rotate-180")} aria-hidden />
                    </button>
                    {open ? (
                      <div className="pb-4">
                        <ReportView r={r} />
                      </div>
                    ) : null}
                  </li>
                );
              })}
            </ul>
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}

export default function DisciplinePage() {
  const q = useQuery({ queryKey: ["habits"], queryFn: habitsApi.overview, refetchInterval: 60_000 });
  const [linkOpen, setLinkOpen] = useState(false);
  const d = q.data;
  const today = d?.today ?? null;
  return (
    <PageMotion>
      <PageHeader
        eyebrow="Journal"
        title="Discipline"
        description="A daily score for following your own plan. Profit does not raise it; breaking your rules lowers it."
      />
      <LinkAccountDialog open={linkOpen} onOpenChange={setLinkOpen} onLinked={() => void q.refetch()} />
      {q.isLoading ? (
        <div className="grid gap-4 lg:grid-cols-3">
          {[0, 1, 2].map((i) => (
            <div key={i} className="h-44 animate-pulse rounded-[var(--radius-os)] bg-[var(--surface-2)]" />
          ))}
        </div>
      ) : null}
      {q.isError ? (
        <Card>
          <CardContent className="flex flex-col items-start gap-3 p-5 text-sm text-[var(--fg-muted)] sm:flex-row sm:items-center sm:justify-between">
            <p>Your discipline score could not be loaded right now.</p>
            <Button variant="secondary" onClick={() => void q.refetch()}>
              Try again
            </Button>
          </CardContent>
        </Card>
      ) : null}
      {d ? (
        <div className="space-y-5">
          {!d.linked ? (
            <Card>
              <CardContent className="flex flex-col gap-4 p-5 sm:flex-row sm:items-center sm:justify-between">
                <div className="min-w-0">
                  <p className="text-base font-semibold text-[var(--fg)]">Link your MT5 account to get scored</p>
                  <p className="mt-1 text-sm leading-6 text-[var(--fg-muted)]">
                    QuantForg reads your closed trades (read-only) and scores each day against your plan.
                  </p>
                </div>
                <Button className="h-11 shrink-0" onClick={() => setLinkOpen(true)}>
                  Link an account
                </Button>
              </CardContent>
            </Card>
          ) : null}

          <div className="grid grid-cols-2 gap-4 lg:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)_minmax(0,1fr)]">
            <Card className="col-span-2 lg:col-span-1">
              <CardContent className="flex items-center gap-5 p-5">
                <ScoreRing score={today?.score ?? null} />
                <div className="min-w-0">
                  <p className="text-xs font-medium uppercase tracking-[0.12em] text-[var(--fg-subtle)]">Today</p>
                  {today ? (
                    <>
                      <p className="mt-1 text-sm text-[var(--fg-muted)]">
                        {today.trades} trade{today.trades === 1 ? "" : "s"} · {today.wins} won
                      </p>
                      {today.broken.length ? (
                        <ul className="mt-2 space-y-1">
                          {today.broken.map((b) => (
                            <li key={b.id} className="text-sm leading-5 text-[var(--warning)]">
                              • {b.text}
                            </li>
                          ))}
                        </ul>
                      ) : (
                        <p className="mt-2 text-sm text-[var(--success)]">Every rule respected. Well done.</p>
                      )}
                    </>
                  ) : (
                    <p className="mt-1 text-sm leading-6 text-[var(--fg-muted)]">No closed trades today. Days off do not break your streak.</p>
                  )}
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="flex h-full flex-col justify-between gap-3 p-5">
                <p className="flex items-center gap-2 text-xs font-medium uppercase tracking-[0.12em] text-[var(--fg-subtle)]">
                  <Flame className="size-4 text-[#ff9f43]" aria-hidden /> Streak
                </p>
                <p className="text-3xl font-semibold tabular-nums text-[var(--fg)] sm:text-4xl">
                  {d.streak}
                  <span className="ml-1.5 text-base font-medium text-[var(--fg-muted)]">day{d.streak === 1 ? "" : "s"}</span>
                </p>
                <p className="text-xs leading-5 text-[var(--fg-subtle)]">
                  Trading days in a row scoring {d.streak_min_score}+. Best: {d.best_streak}.
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="flex h-full flex-col justify-between gap-3 p-5">
                <p className="text-xs font-medium uppercase tracking-[0.12em] text-[var(--fg-subtle)]">30-day average</p>
                <p className="text-3xl font-semibold tabular-nums sm:text-4xl" style={{ color: scoreTone(d.average_30d) }}>
                  {d.average_30d ?? "–"}
                </p>
                <p className="text-xs leading-5 text-[var(--fg-subtle)]">Over {d.days.length} trading day{d.days.length === 1 ? "" : "s"}</p>
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardContent className="p-5">
              <DayStrip days={d.days} />
            </CardContent>
          </Card>

          <PlanEditor plan={d.plan} saved={d.plan_saved} />

          <Card>
            <CardContent className="p-5">
              <p className="flex items-center gap-2 text-base font-semibold text-[var(--fg)]">
                <Award className="size-4 text-[var(--accent)]" aria-hidden /> Badges
              </p>
              <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
                {d.badges.map((b) => (
                  <div
                    key={b.id}
                    className={cn(
                      "rounded-[var(--radius-os)] border p-3",
                      b.earned
                        ? "border-[color-mix(in_srgb,var(--accent)_40%,transparent)] bg-[var(--accent-soft)]"
                        : "border-[var(--border)] opacity-60",
                    )}
                  >
                    <span
                      className={cn(
                        "flex size-9 items-center justify-center rounded-full",
                        b.earned ? "bg-[var(--accent)] text-[var(--accent-fg)]" : "bg-[var(--surface-3)] text-[var(--fg-subtle)]",
                      )}
                    >
                      {b.earned ? <Award className="size-4" aria-hidden /> : <Lock className="size-4" aria-hidden />}
                    </span>
                    <p className="mt-2 text-sm font-semibold text-[var(--fg)]">{b.name}</p>
                    <p className="text-xs leading-4 text-[var(--fg-subtle)]">{b.hint}</p>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          <Reports />

          <Card>
            <CardContent className="flex flex-col gap-4 p-5 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex min-w-0 items-start gap-3">
                <span className="flex size-10 shrink-0 items-center justify-center rounded-full bg-[var(--accent-soft)] text-[var(--accent)]">
                  <MessageCircle className="size-5" aria-hidden />
                </span>
                <div className="min-w-0">
                  <p className="text-base font-semibold text-[var(--fg)]">Ask QuantForg AI on Telegram</p>
                  <p className="mt-1 text-sm leading-6 text-[var(--fg-muted)]">
                    Type or send a voice note in Kinyarwanda, Swahili, French or English. Send /score or /report any time.
                  </p>
                </div>
              </div>
              <Button asChild variant="secondary" className="h-11 shrink-0">
                <Link href="/notifications">
                  <Send className="size-4" aria-hidden /> Connect Telegram
                </Link>
              </Button>
            </CardContent>
          </Card>
        </div>
      ) : null}
    </PageMotion>
  );
}
