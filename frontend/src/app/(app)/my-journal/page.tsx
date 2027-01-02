"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link2, Loader2, Sparkles, Trash2 } from "lucide-react";
import Link from "next/link";
import { useMemo, useState } from "react";
import { toast } from "sonner";
import { EquityCurve, GroupBars, PnlCalendar } from "@/components/connect/journal-charts";
import { AccountChip } from "@/components/connect/account-chip";
import { ConnectAccountCard } from "@/components/connect/connect-account";
import { PageMotion } from "@/components/desk/motion";
import { PageHeader } from "@/components/layout/page-header";
import { AssistantMarkdown } from "@/components/trading/assistant-message";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { connectHref } from "@/lib/connect/broker-return";
import { connectApi, fmtMoney, isConnected, signed, type ConnectAccount, type JournalTrade } from "@/lib/connect/api";
import { cn } from "@/lib/utils";

const RANGES = [
  { d: 30, l: "30 days" },
  { d: 90, l: "90 days" },
  { d: 365, l: "1 year" },
  { d: 3650, l: "All" },
] as const;

function Stat({ label, value, tone }: { label: string; value: string; tone?: "good" | "bad" }) {
  return (
    <div className="min-w-0 rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-4">
      <p className="text-[11px] font-medium uppercase tracking-wide text-[var(--fg-subtle)]">{label}</p>
      <p className={cn("mt-1 truncate text-lg font-semibold tabular-nums sm:text-xl", tone === "good" ? "text-[var(--success)]" : tone === "bad" ? "text-[var(--danger)]" : "text-[var(--fg)]")}>
        {value}
      </p>
    </div>
  );
}

function TradeRow({ t, ccy }: { t: JournalTrade; ccy?: string | null }) {
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const [note, setNote] = useState(t.note ?? "");
  const [tags, setTags] = useState(t.tags.join(", "));
  const save = useMutation({
    mutationFn: () =>
      connectApi.editTrade(
        t.id,
        note.trim() || null,
        tags.split(",").map((x) => x.trim()).filter(Boolean),
      ),
    onSuccess: async () => {
      toast.success("Saved");
      setOpen(false);
      await qc.invalidateQueries({ queryKey: ["connect", "trades"] });
    },
    onError: () => toast.error("Could not save"),
  });
  return (
    <>
      <tr className="cursor-pointer border-t border-[var(--border)] hover:bg-[var(--surface-2)]" onClick={() => setOpen((v) => !v)}>
        <td className="px-3 py-2.5 tabular-nums text-[var(--fg-muted)]">{t.close_time.slice(0, 16).replace("T", " ")}</td>
        <td className="px-3 py-2.5 font-medium text-[var(--fg)]">{t.symbol}</td>
        <td className="px-3 py-2.5">
          <Badge tone={t.side === "buy" ? "success" : "danger"}>{t.side}</Badge>
        </td>
        <td className="hidden px-3 py-2.5 text-right tabular-nums text-[var(--fg-muted)] sm:table-cell">{t.volume?.toFixed(2)}</td>
        <td className="hidden px-3 py-2.5 text-right tabular-nums text-[var(--fg-muted)] md:table-cell">
          {t.open_price ?? "—"} → {t.close_price ?? "—"}
        </td>
        <td className={cn("px-3 py-2.5 text-right font-semibold tabular-nums", t.net >= 0 ? "text-[var(--success)]" : "text-[var(--danger)]")}>
          {signed(t.net, ccy)}
        </td>
        <td className="hidden px-3 py-2.5 lg:table-cell">
          <span className="flex flex-wrap gap-1">
            {t.tags.map((g) => (
              <Badge key={g}>{g}</Badge>
            ))}
            {t.note ? <span className="text-xs text-[var(--fg-subtle)]">note</span> : null}
          </span>
        </td>
      </tr>
      {open ? (
        <tr className="border-t border-[var(--border)] bg-[var(--surface-2)]">
          <td colSpan={7} className="px-3 py-3">
            <div className="grid gap-3 sm:grid-cols-[1fr_16rem_auto] sm:items-end">
              <label className="block">
                <span className="mb-1 block text-xs text-[var(--fg-muted)]">Note</span>
                <textarea
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  rows={2}
                  maxLength={1000}
                  placeholder="Why did you take it? What would you do differently?"
                  className="w-full rounded-[var(--radius-sm)] border border-[var(--border)] bg-[var(--bg-elevated)] px-3 py-2 text-sm text-[var(--fg)]"
                />
              </label>
              <label className="block">
                <span className="mb-1 block text-xs text-[var(--fg-muted)]">Tags (comma separated)</span>
                <input
                  value={tags}
                  onChange={(e) => setTags(e.target.value)}
                  placeholder="breakout, news, fomo"
                  className="h-10 w-full rounded-[var(--radius-sm)] border border-[var(--border)] bg-[var(--bg-elevated)] px-3 text-sm text-[var(--fg)]"
                />
              </label>
              <Button onClick={() => save.mutate()} disabled={save.isPending}>
                {save.isPending ? "Saving…" : "Save"}
              </Button>
            </div>
            <p className="mt-2 text-xs text-[var(--fg-subtle)]">
              Opened {t.open_time.slice(0, 16).replace("T", " ")} · SL {t.sl ?? "none"} · TP {t.tp ?? "none"} · commission{" "}
              {fmtMoney(t.commission, ccy)} · swap {fmtMoney(t.swap, ccy)} · ticket {t.ticket}
            </p>
          </td>
        </tr>
      ) : null}
    </>
  );
}

/** Connected, and its first read has not come back yet. */
function isReading(a: ConnectAccount): boolean {
  return isConnected(a) && !a.last_sync_at && (a.sync_status === "connecting" || !a.sync_status);
}

function AccountState({ a }: { a: ConnectAccount }) {
  if (isReading(a))
    return (
      <p className="mt-1 flex items-center gap-2 text-xs text-[var(--fg-muted)]" role="status">
        <Loader2 className="h-3.5 w-3.5 animate-spin motion-reduce:animate-none" aria-hidden />
        Reading your trade history. This takes a minute or two.
      </p>
    );
  const broker = a.company ?? a.server ?? "MT5";
  const at = a.last_sync_at ? new Date(a.last_sync_at).toLocaleString([], { dateStyle: "medium", timeStyle: "short" }) : null;
  const text = !isConnected(a)
    ? a.source === "upload"
      ? "Imported from a report"
      : "Disconnected. Your past trades stay here."
    : a.sync_error && a.sync_status !== "ok"
      ? a.sync_error
      : `${broker}${at ? `, updated ${at}` : ""}`;
  return (
    <p className={cn("mt-1 text-xs", a.sync_error && a.sync_status !== "ok" ? "text-[var(--warning)]" : "text-[var(--fg-muted)]")}>{text}</p>
  );
}

export default function MyJournalPage() {
  const qc = useQueryClient();
  const [accountId, setAccountId] = useState<string | null>(null);
  const [days, setDays] = useState<number>(90);
  const [shown, setShown] = useState(50);

  const accounts = useQuery({ queryKey: ["connect", "accounts"], queryFn: connectApi.accounts,
    // Quick while the history is being read for the first time.
    refetchInterval: (query) => ((query.state.data?.accounts ?? []).some(isReading) ? 8_000 : 60_000),
  });
  const reading = (accounts.data?.accounts ?? []).some(isReading);
  const trades = useQuery({
    queryKey: ["connect", "trades", accountId, days],
    queryFn: () => connectApi.trades(accountId, days),
    refetchInterval: reading ? 8_000 : 60_000,
  });
  const coach = useMutation({ mutationFn: () => connectApi.coach(accountId, Math.min(days, 365)) });
  const remove = useMutation({
    mutationFn: (id: string) => connectApi.remove(id),
    onError: (e) => toast.error(e instanceof Error ? e.message : "Could not remove it"),
    onSuccess: async () => {
      toast.success("Account removed with its trades");
      setAccountId(null);
      await qc.invalidateQueries({ queryKey: ["connect"] });
    },
  });

  const list = accounts.data?.accounts ?? [];
  const only = list.length === 1 ? list[0] : undefined;
  const current = list.find((a) => a.id === accountId) ?? only ?? null;
  const ccy = current?.currency ?? list.find((a) => a.currency)?.currency ?? "USD";
  const s = trades.data?.stats;
  const rows = trades.data?.trades ?? [];
  const has = s && "net" in s && s.trades > 0 ? s : null;
  const longShort = useMemo(() => has?.long ?? [], [has]);

  return (
    <PageMotion>
      <PageHeader
        eyebrow="Journal"
        title="My trading journal"
        description="Every trade you close in MT5 is recorded here. See what works and what costs you money."
      />

      {accounts.isLoading ? <p className="text-sm text-[var(--fg-muted)]">Loading your accounts…</p> : null}

      {accounts.isError && !accounts.data ? (
        <Card>
          <CardContent className="flex flex-col items-start gap-3 p-6">
            <p className="text-sm text-[var(--fg-muted)]">Your journal could not be loaded. Please try again.</p>
            <Button variant="secondary" size="sm" onClick={() => void accounts.refetch()} disabled={accounts.isFetching}>
              Try again
            </Button>
          </CardContent>
        </Card>
      ) : null}

      {accounts.isSuccess && !list.some(isConnected) ? (
        <div className={list.length ? "mb-5" : undefined}>
          <ConnectAccountCard from="journal" title="Connect your MT5 account">
            Your journal fills itself with up to a year of closed trades, and each new trade after that.
          </ConnectAccountCard>
        </div>
      ) : null}

      {list.length > 0 ? (
        <div className="space-y-5">
          <div className="flex flex-wrap items-center gap-2">
            {list.length > 1 ? (
            <div className="flex min-w-0 flex-1 gap-1 overflow-x-auto rounded-[var(--radius-sm)] border border-[var(--border)] p-1">
              <button
                type="button"
                onClick={() => setAccountId(null)}
                className={cn("h-9 shrink-0 rounded-[calc(var(--radius-sm)-2px)] px-3 text-sm", !accountId ? "bg-[var(--accent)] font-medium text-[var(--accent-fg)]" : "text-[var(--fg-muted)] hover:text-[var(--fg)]")}
              >
                All accounts
              </button>
              {list.map((a) => (
                <button
                  key={a.id}
                  type="button"
                  onClick={() => setAccountId(a.id)}
                  className={cn("h-9 shrink-0 rounded-[calc(var(--radius-sm)-2px)] px-3 text-sm", accountId === a.id ? "bg-[var(--accent)] font-medium text-[var(--accent-fg)]" : "text-[var(--fg-muted)] hover:text-[var(--fg)]")}
                >
                  <AccountChip a={a} />
                </button>
              ))}
            </div>
            ) : (
              <div className="flex-1" />
            )}
            <select
              aria-label="Period"
              value={days}
              onChange={(e) => setDays(Number(e.target.value))}
              className="h-10 rounded-[var(--radius-sm)] border border-[var(--border)] bg-[var(--bg-elevated)] px-3 text-sm text-[var(--fg)]"
            >
              {RANGES.map((r) => (
                <option key={r.d} value={r.d}>
                  {r.l}
                </option>
              ))}
            </select>
          </div>

          {current ? (
            <Card>
              <CardContent className="flex flex-wrap items-center justify-between gap-3 p-4 text-sm">
                <div className="min-w-0">
                  <p className="font-medium text-[var(--fg)]">
                    {current.label}
                    {current.login ? <span className="ml-2 text-[var(--fg-subtle)]">#{current.login}</span> : null}
                  </p>
                  <AccountState a={current} />
                </div>
                <div className="flex items-center gap-4">
                  {current.balance != null ? (
                    <div className="text-right">
                      <p className="text-[11px] uppercase text-[var(--fg-subtle)]">Equity</p>
                      <p className="font-semibold tabular-nums text-[var(--fg)]">{fmtMoney(current.equity, current.currency)}</p>
                    </div>
                  ) : null}
                  {current.source === "broker" && isConnected(current) ? (
                    <Button asChild variant="ghost" size="sm">
                      <Link href={connectHref("journal")}>
                        <Link2 className="h-4 w-4" aria-hidden />
                        Manage
                      </Link>
                    </Button>
                  ) : (
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => {
                      if (window.confirm(`Remove "${current.label}" and its trades from QuantForg? Your MT5 account is not affected.`)) remove.mutate(current.id);
                    }}
                    aria-label="Remove account"
                  >
                    <Trash2 className="h-4 w-4" aria-hidden />
                  </Button>
                  )}
                </div>
              </CardContent>
            </Card>
          ) : null}

          {trades.isLoading ? <p className="text-sm text-[var(--fg-muted)]">Loading your trades…</p> : null}

          {s && s.trades === 0 && !trades.isLoading && !reading ? (
            <Card>
              <CardContent className="p-6 text-sm text-[var(--fg-muted)]">
                No closed trades in this period yet. New trades appear a few minutes after they close in MT5.
              </CardContent>
            </Card>
          ) : null}

          {has ? (
            <>
              <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
                <Stat label="Net result" value={signed(has.net, ccy)} tone={has.net >= 0 ? "good" : "bad"} />
                <Stat label="Win rate" value={`${has.win_rate}% of ${has.trades}`} />
                <Stat label="Profit factor" value={has.profit_factor == null ? "No losses" : has.profit_factor.toFixed(2)} tone={has.profit_factor == null || has.profit_factor >= 1 ? "good" : "bad"} />
                <Stat label="Average trade" value={signed(has.expectancy, ccy)} tone={has.expectancy >= 0 ? "good" : "bad"} />
                <Stat label="Average win" value={fmtMoney(has.avg_win, ccy)} tone="good" />
                <Stat label="Average loss" value={fmtMoney(has.avg_loss, ccy)} tone="bad" />
                <Stat label="Max drawdown" value={fmtMoney(-has.max_drawdown, ccy)} tone="bad" />
                <Stat label="Worst losing streak" value={`${has.worst_losing_streak} in a row`} />
              </div>

              <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
                <Card>
                  <CardContent className="p-4 sm:p-5">
                    <p className="mb-2 text-sm font-semibold text-[var(--fg)]">Cumulative result</p>
                    <EquityCurve points={has.curve} ccy={ccy} />
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="p-4 sm:p-5">
                    <PnlCalendar daily={has.daily} ccy={ccy} />
                  </CardContent>
                </Card>
              </div>

              <div className="grid items-start gap-5 md:grid-cols-2">
                <Card>
                  <CardContent className="space-y-5 p-4 sm:p-5">
                    <div>
                      <p className="mb-3 text-sm font-semibold text-[var(--fg)]">By symbol</p>
                      <GroupBars rows={has.by_symbol} ccy={ccy} />
                    </div>
                    <div>
                      <p className="mb-3 text-sm font-semibold text-[var(--fg)]">Buy vs sell</p>
                      <GroupBars rows={longShort} ccy={ccy} />
                    </div>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="space-y-5 p-4 sm:p-5">
                    <div>
                      <p className="mb-1 text-sm font-semibold text-[var(--fg)]">By session</p>
                      <p className="mb-3 text-xs text-[var(--fg-subtle)]">Opening hour in broker server time.</p>
                      <GroupBars rows={has.by_session} ccy={ccy} />
                    </div>
                    <div>
                      <p className="mb-3 text-sm font-semibold text-[var(--fg)]">By weekday</p>
                      <GroupBars rows={has.by_weekday} ccy={ccy} />
                    </div>
                  </CardContent>
                </Card>
              </div>

              <Card>
                <CardContent className="p-4 sm:p-5">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <p className="text-sm font-semibold text-[var(--fg)]">AI coach</p>
                      <p className="text-xs text-[var(--fg-muted)]">QuantForg AI reviews up to your last 150 trades in this view.</p>
                    </div>
                    <Button variant="secondary" onClick={() => coach.mutate()} disabled={coach.isPending || has.trades < 5}>
                      <Sparkles className="h-4 w-4" aria-hidden />
                      {coach.isPending ? "Reviewing…" : has.trades < 5 ? "Needs 5 trades" : "Review my trades"}
                    </Button>
                  </div>
                  {coach.data ? (
                    <div className="mt-4 border-t border-[var(--border)] pt-4">
                      <AssistantMarkdown text={coach.data.review} />
                    </div>
                  ) : null}
                  {coach.isError ? (
                    <p className="mt-3 text-sm text-[var(--danger)]">
                      {coach.error instanceof Error ? coach.error.message : "The review is not available right now."}
                    </p>
                  ) : null}
                </CardContent>
              </Card>

              <Card>
                <CardContent className="p-0">
                  <div className="flex items-center justify-between px-4 py-3 sm:px-5">
                    <p className="text-sm font-semibold text-[var(--fg)]">Trades</p>
                    <p className="text-xs text-[var(--fg-subtle)]">Tap a trade to add a note or tags</p>
                  </div>
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead className="bg-[var(--surface-2)] text-left text-xs text-[var(--fg-muted)]">
                        <tr>
                          <th className="px-3 py-2 font-medium">Closed</th>
                          <th className="px-3 py-2 font-medium">Symbol</th>
                          <th className="px-3 py-2 font-medium">Side</th>
                          <th className="hidden px-3 py-2 text-right font-medium sm:table-cell">Lots</th>
                          <th className="hidden px-3 py-2 text-right font-medium md:table-cell">Price</th>
                          <th className="px-3 py-2 text-right font-medium">Net</th>
                          <th className="hidden px-3 py-2 font-medium lg:table-cell">Tags</th>
                        </tr>
                      </thead>
                      <tbody>
                        {rows.slice(0, shown).map((t) => (
                          <TradeRow key={t.id} t={t} ccy={ccy} />
                        ))}
                      </tbody>
                    </table>
                  </div>
                  {rows.length > shown ? (
                    <div className="border-t border-[var(--border)] p-3 text-center">
                      <Button variant="ghost" size="sm" onClick={() => setShown((n) => n + 100)}>
                        Show more ({rows.length - shown} left)
                      </Button>
                    </div>
                  ) : null}
                </CardContent>
              </Card>
            </>
          ) : null}
        </div>
      ) : null}
    </PageMotion>
  );
}
