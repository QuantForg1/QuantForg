"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ChevronDown, Plus, ShieldCheck, Trash2 } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { AccountChip } from "@/components/connect/account-chip";
import { LinkAccountDialog } from "@/components/connect/link-account-dialog";
import { PageMotion } from "@/components/desk/motion";
import { PageHeader } from "@/components/layout/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { connectApi, fmtMoney, type PropChallenge, type PropStatus } from "@/lib/connect/api";
import { cn } from "@/lib/utils";

const STATE: Record<PropStatus["state"], { label: string; tone: "neutral" | "success" | "warning" | "danger" | "accent" }> = {
  waiting: { label: "Waiting for sync", tone: "neutral" },
  active: { label: "In progress", tone: "accent" },
  passed: { label: "Target reached", tone: "success" },
  target_reached_need_days: { label: "Target reached · more trading days needed", tone: "warning" },
  breached_daily: { label: "Daily limit reached", tone: "danger" },
  breached_max: { label: "Maximum loss reached", tone: "danger" },
  account_removed: { label: "Account removed", tone: "neutral" },
};

function Meter({
  label,
  pct,
  used,
  limit,
  room,
  invert = false,
}: {
  label: string;
  pct: number;
  used: string;
  limit: string;
  room?: string;
  invert?: boolean;
}) {
  const v = Math.max(0, Math.min(100, pct));
  const color = invert
    ? "var(--success)"
    : v >= 80
      ? "var(--danger)"
      : v >= 50
        ? "var(--warning)"
        : "var(--success)";
  return (
    <div className="min-w-0">
      <div className="flex items-baseline justify-between gap-2">
        <p className="text-xs font-medium text-[var(--fg-muted)]">{label}</p>
        <p className="text-sm font-semibold tabular-nums" style={{ color }}>
          {pct.toFixed(0)}%
        </p>
      </div>
      <div className="mt-2 h-2.5 rounded-full bg-[var(--surface-2)]" role="meter" aria-valuenow={Math.round(v)} aria-valuemin={0} aria-valuemax={100} aria-label={label}>
        <div className="h-full rounded-full transition-[width]" style={{ width: `${Math.max(2, v)}%`, background: color }} />
      </div>
      <p className="mt-1.5 text-xs tabular-nums text-[var(--fg-muted)]">
        {used} of {limit}
        {room ? <span className="text-[var(--fg-subtle)]"> · room {room}</span> : null}
      </p>
    </div>
  );
}

/** XAUUSD: 1 lot = 100 oz, so a $1 move is $100 per lot. */
const GOLD_OZ_PER_LOT = 100;

function TradeCheck({ s, ccy, size }: { s: PropStatus; ccy: string; size: number }) {
  const [open, setOpen] = useState(false);
  const [entry, setEntry] = useState("");
  const [stop, setStop] = useState("");
  const [lots, setLots] = useState("0.10");
  const e = Number(entry);
  const sl = Number(stop);
  const lot = Number(lots);
  const distance = Math.abs(e - sl);
  const ready = e > 0 && sl > 0 && distance > 0 && lot > 0;
  const loss = ready ? distance * GOLD_OZ_PER_LOT * lot : 0;
  const room = Math.min(s.daily_room ?? 0, s.max_room ?? 0);
  const binding = (s.daily_room ?? 0) <= (s.max_room ?? 0) ? "daily loss limit" : "maximum loss limit";
  const share = room > 0 ? loss / room : Infinity;
  const safeLot = ready && room > 0 ? Math.floor(((room * 0.5) / (distance * GOLD_OZ_PER_LOT)) * 100) / 100 : 0;
  const onePct = ready ? Math.floor(((size * 0.01) / (distance * GOLD_OZ_PER_LOT)) * 100) / 100 : 0;
  const verdict = !ready
    ? null
    : share >= 1
      ? { tone: "var(--danger)", title: "This trade can fail your challenge", body: `If the stop is hit you lose about ${fmtMoney(loss, ccy)}, more than the ${fmtMoney(room, ccy)} left before your ${binding}.` }
      : share > 0.5
        ? { tone: "var(--warning)", title: "Risky: one loss uses most of your room", body: `A stop-out costs about ${fmtMoney(loss, ccy)}, ${Math.round(share * 100)}% of the ${fmtMoney(room, ccy)} left before your ${binding}.` }
        : { tone: "var(--success)", title: "Within your limits", body: `A stop-out costs about ${fmtMoney(loss, ccy)}, ${Math.round(share * 100)}% of the ${fmtMoney(room, ccy)} you have left today.` };
  const input = "h-10 w-full rounded-md border border-[var(--border)] bg-[var(--surface)] px-3 text-sm tabular-nums focus:border-[var(--accent)] focus:outline-none";
  return (
    <div className="mt-4 rounded-[var(--radius-os)] border border-[var(--border)]">
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left"
      >
        <span>
          <span className="block text-sm font-semibold text-[var(--fg)]">Check a trade before you take it</span>
          <span className="block text-xs text-[var(--fg-muted)]">See if a stop-out would break your rules, and the lot size that keeps you safe.</span>
        </span>
        <ChevronDown className={cn("size-4 shrink-0 text-[var(--fg-muted)] transition-transform", open && "rotate-180")} aria-hidden />
      </button>
      {open ? (
        <div className="space-y-4 border-t border-[var(--border)] p-4">
          <div className="grid grid-cols-3 gap-3">
            <label className="min-w-0">
              <span className="mb-1 block text-xs text-[var(--fg-muted)]">Entry (XAUUSD)</span>
              <input inputMode="decimal" value={entry} onChange={(x) => setEntry(x.target.value)} placeholder="2410.50" className={input} />
            </label>
            <label className="min-w-0">
              <span className="mb-1 block text-xs text-[var(--fg-muted)]">Stop loss</span>
              <input inputMode="decimal" value={stop} onChange={(x) => setStop(x.target.value)} placeholder="2404.00" className={input} />
            </label>
            <label className="min-w-0">
              <span className="mb-1 block text-xs text-[var(--fg-muted)]">Lots</span>
              <input inputMode="decimal" value={lots} onChange={(x) => setLots(x.target.value)} className={input} />
            </label>
          </div>
          {verdict ? (
            <div className="rounded-md border p-3" style={{ borderColor: verdict.tone }}>
              <p className="text-sm font-semibold" style={{ color: verdict.tone }}>
                {verdict.title}
              </p>
              <p className="mt-1 text-xs leading-relaxed text-[var(--fg-muted)]">{verdict.body}</p>
              <dl className="mt-3 grid grid-cols-2 gap-3 text-xs">
                <div>
                  <dt className="text-[var(--fg-subtle)]">Safer lot (uses half your room)</dt>
                  <dd className="text-sm font-semibold tabular-nums text-[var(--fg)]">{safeLot > 0 ? safeLot.toFixed(2) : "Don't trade today"}</dd>
                </div>
                <div>
                  <dt className="text-[var(--fg-subtle)]">Lot for 1% of the challenge</dt>
                  <dd className="text-sm font-semibold tabular-nums text-[var(--fg)]">{onePct > 0 ? onePct.toFixed(2) : "–"}</dd>
                </div>
              </dl>
            </div>
          ) : (
            <p className="text-xs text-[var(--fg-muted)]">Enter your entry, stop loss and lot size.</p>
          )}
          <p className="text-[11px] text-[var(--fg-subtle)]">
            Gold only: 1 lot = 100 oz. Spread, slippage and commission can make the real loss bigger. Room already includes open trades.
            {ccy !== "USD" ? " Your account is not in USD, so treat amounts as approximate." : ""}
          </p>
        </div>
      ) : null}
    </div>
  );
}

function ChallengeCard({ c }: { c: PropChallenge }) {
  const qc = useQueryClient();
  const ccy = c.account?.currency ?? "USD";
  const s = c.status;
  const remove = useMutation({
    mutationFn: () => connectApi.removeProp(c.id),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ["connect", "prop"] });
    },
  });
  const st = STATE[s.state] ?? STATE.active;
  return (
    <Card>
      <CardContent className="p-4 sm:p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <p className="text-base font-semibold text-[var(--fg)]">{c.name}</p>
            <p className="mt-0.5 text-xs text-[var(--fg-muted)]">
              {c.account ? <AccountChip a={c.account} /> : "Account removed"} · {fmtMoney(c.size, ccy, 0)} · daily {c.daily_loss_pct}% · max{" "}
              {c.max_loss_pct}% {c.drawdown === "trailing" ? "trailing" : "static"}
              {c.target_pct ? ` · target ${c.target_pct}%` : ""}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Badge tone={st.tone}>{st.label}</Badge>
            <Button
              variant="ghost"
              size="sm"
              aria-label={`Stop tracking ${c.name}`}
              onClick={() => {
                if (window.confirm(`Stop tracking "${c.name}"? Your account and trades stay in your journal.`)) remove.mutate();
              }}
            >
              <Trash2 className="h-4 w-4" aria-hidden />
            </Button>
          </div>
        </div>

        {s.state === "waiting" || s.state === "account_removed" ? (
          <p className="mt-4 text-sm text-[var(--fg-muted)]">
            {s.message ?? "Link this account again to keep tracking."}{" "}
            {c.account?.source === "upload" ? "Uploaded reports have no live balance: connect the account with Log in for live tracking." : null}
          </p>
        ) : (
          <>
            <div className="mt-5 grid gap-5 md:grid-cols-3">
              <Meter
                label="Daily loss used"
                pct={s.daily_used_pct ?? 0}
                used={fmtMoney(s.daily_used, ccy)}
                limit={fmtMoney(s.daily_limit, ccy)}
                room={fmtMoney(s.daily_room, ccy)}
              />
              <Meter
                label="Maximum loss used"
                pct={s.max_used_pct ?? 0}
                used={fmtMoney(s.max_used, ccy)}
                limit={fmtMoney(s.max_limit, ccy)}
                room={fmtMoney(s.max_room, ccy)}
              />
              {c.target_pct ? (
                <Meter
                  invert
                  label="Profit target"
                  pct={Math.max(0, s.target_pct_done ?? 0)}
                  used={fmtMoney(s.profit, ccy)}
                  limit={fmtMoney(s.target, ccy)}
                />
              ) : (
                <div className="text-sm text-[var(--fg-muted)]">Funded account: no profit target.</div>
              )}
            </div>
            <dl className="mt-5 grid grid-cols-2 gap-3 border-t border-[var(--border)] pt-4 text-sm sm:grid-cols-4">
              <div>
                <dt className="text-xs text-[var(--fg-subtle)]">Equity</dt>
                <dd className="font-semibold tabular-nums text-[var(--fg)]">{fmtMoney(s.equity, ccy)}</dd>
              </div>
              <div>
                <dt className="text-xs text-[var(--fg-subtle)]">Start of day</dt>
                <dd className="font-semibold tabular-nums text-[var(--fg)]">{fmtMoney(s.day_start_balance, ccy)}</dd>
              </div>
              <div>
                <dt className="text-xs text-[var(--fg-subtle)]">Fails below</dt>
                <dd className="font-semibold tabular-nums text-[var(--danger)]">{fmtMoney(s.max_floor, ccy)}</dd>
              </div>
              <div>
                <dt className="text-xs text-[var(--fg-subtle)]">Trading days</dt>
                <dd className="font-semibold tabular-nums text-[var(--fg)]">
                  {s.trading_days}
                  {s.min_days ? ` of ${s.min_days}` : ""}
                </dd>
              </div>
            </dl>
            {s.state === "active" || s.state === "target_reached_need_days" ? (
              <TradeCheck s={s} ccy={ccy} size={c.size} />
            ) : null}
          </>
        )}
      </CardContent>
    </Card>
  );
}

function NewChallengeDialog({
  open,
  onOpenChange,
  onLinkAccount,
}: {
  open: boolean;
  onOpenChange: (v: boolean) => void;
  onLinkAccount: () => void;
}) {
  const qc = useQueryClient();
  const accounts = useQuery({ queryKey: ["connect", "accounts"], queryFn: connectApi.accounts, enabled: open });
  const presets = useQuery({ queryKey: ["connect", "prop-presets"], queryFn: connectApi.propPresets, enabled: open, staleTime: Infinity });
  const [f, setF] = useState({
    account_id: "",
    preset: "two-step-phase-1",
    name: "Prop challenge",
    size: "100000",
    target_pct: "10",
    daily_loss_pct: "5",
    max_loss_pct: "10",
    drawdown: "static",
    min_days: "4",
    start_date: new Date().toISOString().slice(0, 10),
  });
  const eaAccounts = (accounts.data?.accounts ?? []).filter((a) => a.source === "ea" || a.source === "direct");
  useEffect(() => {
    if (!f.account_id && eaAccounts[0]) setF((x) => ({ ...x, account_id: eaAccounts[0].id }));
  }, [eaAccounts, f.account_id]);
  const applyPreset = (id: string) => {
    const p = presets.data?.presets.find((x) => x.id === id);
    if (!p) return setF((x) => ({ ...x, preset: id }));
    setF((x) => ({
      ...x,
      preset: id,
      name: p.name,
      target_pct: String(p.target_pct),
      daily_loss_pct: String(p.daily_loss_pct),
      max_loss_pct: String(p.max_loss_pct),
      drawdown: p.drawdown,
      min_days: String(p.min_days),
    }));
  };
  const save = useMutation({
    mutationFn: () =>
      connectApi.createProp({
        account_id: f.account_id,
        name: f.name,
        size: Number(f.size),
        target_pct: Number(f.target_pct),
        daily_loss_pct: Number(f.daily_loss_pct),
        max_loss_pct: Number(f.max_loss_pct),
        drawdown: f.drawdown,
        min_days: Number(f.min_days),
        start_date: f.start_date,
      }),
    onSuccess: async () => {
      toast.success("Challenge added. Alerts are on.");
      onOpenChange(false);
      await qc.invalidateQueries({ queryKey: ["connect", "prop"] });
    },
    onError: (e) => toast.error(e instanceof Error ? e.message : "Could not save"),
  });
  const field =
    "h-11 w-full min-w-0 rounded-[var(--radius-sm)] border border-[var(--border-strong)] bg-[var(--surface-2)] px-3 text-base text-[var(--fg)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)] sm:text-sm";
  const num = (k: keyof typeof f, label: string, suffix?: string) => (
    <label className="block min-w-0">
      <span className="mb-1 block text-xs font-medium text-[var(--fg-muted)]">{label}</span>
      <span className="relative block">
        <input type="number" inputMode="decimal" value={f[k]} onChange={(e) => setF((x) => ({ ...x, [k]: e.target.value }))} className={cn(field, suffix && "pr-10")} />
        {suffix ? <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-xs text-[var(--fg-subtle)]">{suffix}</span> : null}
      </span>
    </label>
  );
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-xl">
        <DialogTitle>Track a prop firm challenge</DialogTitle>
        <DialogDescription>
          Enter your firm&apos;s rules. Presets are starting points: always check your firm&apos;s current terms.
        </DialogDescription>
        {accounts.isLoading ? (
          <div className="mt-5 space-y-3" aria-busy="true">
            {[0, 1, 2].map((i) => (
              <div key={i} className="h-11 animate-pulse rounded-[var(--radius-sm)] bg-[var(--surface-2)]" />
            ))}
          </div>
        ) : accounts.isError ? (
          <div className="mt-5 space-y-3 rounded-[var(--radius-os)] border border-[var(--border)] p-4 text-sm text-[var(--fg-muted)]">
            <p>Your linked accounts could not be loaded.</p>
            <Button variant="secondary" className="h-11 w-full" onClick={() => void accounts.refetch()}>
              Try again
            </Button>
          </div>
        ) : eaAccounts.length === 0 ? (
          <div className="mt-5 space-y-4 rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--surface-2)] p-4">
            <p className="text-sm leading-6 text-[var(--fg-muted)]">
              Live tracking reads your prop account every minute, so first connect it with your login and investor password
              (or the QuantForg Connect app). It only reads the account and never places trades.
            </p>
            <Button
              className="h-11 w-full"
              onClick={() => {
                onOpenChange(false);
                onLinkAccount();
              }}
            >
              Link my prop account
            </Button>
          </div>
        ) : (
          <div className="mt-5 grid grid-cols-2 gap-x-3 gap-y-4">
            <label className="col-span-2 block">
              <span className="mb-1 block text-xs font-medium text-[var(--fg-muted)]">Account</span>
              <select value={f.account_id} onChange={(e) => setF((x) => ({ ...x, account_id: e.target.value }))} className={field}>
                {eaAccounts.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.label}
                    {a.login ? ` #${a.login}` : ""}
                  </option>
                ))}
              </select>
            </label>
            <label className="col-span-2 block">
              <span className="mb-1 block text-xs font-medium text-[var(--fg-muted)]">Rules preset</span>
              <select value={f.preset} onChange={(e) => applyPreset(e.target.value)} className={field}>
                {(presets.data?.presets ?? []).map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
                <option value="custom">Custom</option>
              </select>
            </label>
            <label className="col-span-2 block">
              <span className="mb-1 block text-xs font-medium text-[var(--fg-muted)]">Name</span>
              <input value={f.name} maxLength={60} onChange={(e) => setF((x) => ({ ...x, name: e.target.value }))} className={field} />
            </label>
            {num("size", "Starting balance")}
            {num("target_pct", "Profit target", "%")}
            {num("daily_loss_pct", "Daily loss limit", "%")}
            {num("max_loss_pct", "Maximum loss", "%")}
            <label className="col-span-2 block">
              <span className="mb-1 block text-xs font-medium text-[var(--fg-muted)]">Maximum loss type</span>
              <select value={f.drawdown} onChange={(e) => setF((x) => ({ ...x, drawdown: e.target.value }))} className={field}>
                <option value="static">Static (from the start)</option>
                <option value="trailing">Trailing (from the highest balance)</option>
              </select>
            </label>
            {num("min_days", "Min. trading days")}
            <label className="block min-w-0">
              <span className="mb-1 block text-xs font-medium text-[var(--fg-muted)]">Start date</span>
              <input type="date" value={f.start_date} onChange={(e) => setF((x) => ({ ...x, start_date: e.target.value }))} className={field} />
            </label>
            <Button className="col-span-2 mt-2 h-11" onClick={() => save.mutate()} disabled={save.isPending || !f.account_id}>
              {save.isPending ? "Saving…" : "Start tracking"}
            </Button>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}

export default function PropCompanionPage() {
  const [newOpen, setNewOpen] = useState(false);
  const [linkOpen, setLinkOpen] = useState(false);
  const q = useQuery({ queryKey: ["connect", "prop"], queryFn: connectApi.prop, refetchInterval: 30_000 });
  const list = q.data?.challenges ?? [];
  return (
    <PageMotion>
      <PageHeader
        eyebrow="Prop firms"
        title="Prop firm companion"
        description="Watch your daily and maximum loss live, and get an alert on your phone and Telegram at 50%, 80% and 100% of each limit."
        actions={
          <>
            <Button variant="secondary" onClick={() => setLinkOpen(true)}>
              Link an account
            </Button>
            <Button onClick={() => setNewOpen(true)}>
              <Plus className="h-4 w-4" aria-hidden /> Track a challenge
            </Button>
          </>
        }
      />
      <LinkAccountDialog open={linkOpen} onOpenChange={setLinkOpen} />
      <NewChallengeDialog open={newOpen} onOpenChange={setNewOpen} onLinkAccount={() => setLinkOpen(true)} />

      {q.isLoading ? (
        <div className="space-y-4" aria-busy="true">
          {[0, 1].map((i) => (
            <div key={i} className="h-44 animate-pulse rounded-[var(--radius-os)] bg-[var(--surface-2)]" />
          ))}
        </div>
      ) : null}
      {q.isError ? (
        <Card>
          <CardContent className="flex flex-col items-start gap-3 p-5 text-sm text-[var(--fg-muted)] sm:flex-row sm:items-center sm:justify-between">
            <p>Your challenges could not be loaded right now.</p>
            <Button variant="secondary" onClick={() => void q.refetch()}>
              Try again
            </Button>
          </CardContent>
        </Card>
      ) : null}
      {q.isSuccess && list.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center gap-4 px-6 py-12 text-center">
            <span className="flex h-12 w-12 items-center justify-center rounded-full bg-[var(--accent-soft)] text-[var(--accent)]">
              <ShieldCheck className="h-6 w-6" aria-hidden />
            </span>
            <div>
              <p className="text-lg font-semibold text-[var(--fg)]">Never break a challenge rule by surprise</p>
              <p className="mx-auto mt-1 max-w-md text-sm text-[var(--fg-muted)]">
                Link your prop account with QuantForg Connect, enter the rules, and QuantForg watches every minute.
              </p>
            </div>
            <div className="flex flex-wrap justify-center gap-2">
              <Button variant="secondary" onClick={() => setLinkOpen(true)}>
                1. Link the account
              </Button>
              <Button onClick={() => setNewOpen(true)}>2. Enter the rules</Button>
            </div>
            <Link href="/tools/prop-firm" className="text-sm text-[var(--accent)] hover:underline">
              Plan a safe risk per trade first
            </Link>
          </CardContent>
        </Card>
      ) : null}

      <div className="space-y-4">
        {list.map((c) => (
          <ChallengeCard key={c.id} c={c} />
        ))}
      </div>
      {list.length ? (
        <p className="mt-4 text-xs text-[var(--fg-subtle)]">
          Read-only: QuantForg never closes trades for you. Numbers follow your account currency and update with every sync.
          Your firm&apos;s own dashboard is the final word on rule breaks.
        </p>
      ) : null}
    </PageMotion>
  );
}
