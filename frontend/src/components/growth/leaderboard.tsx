import { Trophy } from "lucide-react";
import { cn } from "@/lib/utils";
import { type Competition, type CompetitionRow, monthLabel, pct } from "@/lib/growth/api";

const STATUS: Record<CompetitionRow["status"], string> = {
  ranked: "",
  needs_trades: "Needs more trades",
  disqualified_drawdown: "Out · drawdown limit",
  not_demo: "Out · not a demo account",
  account_removed: "Out · account removed",
};

function medal(rank: number | null): string | null {
  if (rank === 1) return "#d4a017";
  if (rank === 2) return "#a8b0b8";
  if (rank === 3) return "#b8733d";
  return null;
}

export function CompetitionSummary({ c }: { c: Competition }) {
  const end = new Date(c.ends_at);
  const days = Math.max(0, Math.ceil((end.getTime() - Date.now()) / 86_400_000));
  const items = [
    { k: "Month", v: monthLabel(c.month) },
    { k: "Traders", v: String(c.entries) },
    { k: c.live ? "Ends in" : "Status", v: c.live ? `${days} day${days === 1 ? "" : "s"}` : "Final results" },
    { k: "Entries", v: c.open_for_entries ? "Open" : "Closed" },
  ];
  return (
    <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
      {items.map((i) => (
        <div key={i.k} className="rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] px-4 py-3">
          <dt className="text-xs font-medium text-[var(--fg-muted)]">{i.k}</dt>
          <dd className="mt-1 text-base font-semibold text-[var(--fg)]">{i.v}</dd>
        </div>
      ))}
    </dl>
  );
}

export function Leaderboard({ c, highlight }: { c: Competition; highlight?: string | null }) {
  if (c.rows.length === 0) {
    return (
      <div className="flex flex-col items-center rounded-[var(--radius-os)] border border-dashed border-[var(--border)] px-6 py-12 text-center">
        <Trophy className="size-8 text-[var(--fg-subtle)]" aria-hidden />
        <p className="mt-3 text-base font-semibold text-[var(--fg)]">No traders yet this month</p>
        <p className="mt-1 max-w-sm text-sm leading-6 text-[var(--fg-muted)]">
          Be the first on the board. Join with a demo account and the table fills in as you trade.
        </p>
      </div>
    );
  }
  return (
    <div className="overflow-hidden rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)]">
      <div className="hidden grid-cols-[3.5rem_minmax(0,1fr)_7rem_5rem_7rem] gap-3 border-b border-[var(--border)] px-4 py-2.5 text-xs font-medium text-[var(--fg-muted)] sm:grid">
        <span>Rank</span>
        <span>Trader</span>
        <span className="text-right">Return</span>
        <span className="text-right">Trades</span>
        <span className="text-right">Max drawdown</span>
      </div>
      <ol>
        {c.rows.map((r, i) => {
          const m = medal(r.rank);
          const mine = highlight && r.display_name === highlight;
          return (
            <li
              key={`${r.display_name}-${i}`}
              className={cn(
                "grid grid-cols-[2.75rem_minmax(0,1fr)_auto] items-center gap-x-3 gap-y-1 border-b border-[var(--border)] px-4 py-3 last:border-b-0 sm:grid-cols-[3.5rem_minmax(0,1fr)_7rem_5rem_7rem]",
                mine && "bg-[color-mix(in_srgb,var(--accent)_10%,transparent)]",
                r.status !== "ranked" && "opacity-70",
              )}
            >
              <span
                className="flex size-8 items-center justify-center rounded-full text-sm font-semibold tabular-nums"
                style={m ? { background: `color-mix(in srgb, ${m} 22%, transparent)`, color: m } : undefined}
              >
                {r.rank ?? "–"}
              </span>
              <span className="min-w-0">
                <span className="block truncate text-sm font-semibold text-[var(--fg)]">
                  {r.display_name}
                  {mine ? <span className="ml-2 text-xs font-medium text-[var(--accent)]">You</span> : null}
                </span>
                <span className="block text-xs text-[var(--fg-muted)] sm:hidden">
                  {r.trades} trades · max drawdown {r.max_drawdown_pct.toFixed(1)}%
                </span>
                {STATUS[r.status] ? (
                  <span className="block text-xs text-[var(--warning)]">{STATUS[r.status]}</span>
                ) : null}
              </span>
              <span
                className="text-right text-sm font-semibold tabular-nums"
                style={{ color: r.return_pct >= 0 ? "var(--success)" : "var(--danger)" }}
              >
                {pct(r.return_pct)}
              </span>
              <span className="hidden text-right text-sm tabular-nums text-[var(--fg-muted)] sm:block">{r.trades}</span>
              <span className="hidden text-right text-sm tabular-nums text-[var(--fg-muted)] sm:block">
                {r.max_drawdown_pct.toFixed(1)}%
              </span>
            </li>
          );
        })}
      </ol>
    </div>
  );
}

export function CompetitionRules({ c }: { c: Competition }) {
  const rules = [
    "Free to enter. Use a demo or contest account from any MT5 broker, linked with the QuantForg Connect app.",
    "Your score is the percent gain on your account from the moment you join. Closed trades plus open profit count; deposits and withdrawals do not.",
    `Make at least ${c.rules.min_trades} closed trades to be ranked.`,
    `A drawdown of more than ${c.rules.max_drawdown_pct}% takes you out for the month. Protect the account.`,
    `Entries close ${c.rules.join_closes_days_before_end} days before the month ends. The table freezes at the end of the month.`,
    "Ties go to the trader with the smaller drawdown. Winners are announced on this page and contacted by email.",
  ];
  return (
    <ul className="space-y-2.5">
      {rules.map((r) => (
        <li key={r} className="flex gap-3 text-sm leading-6 text-[var(--fg-muted)]">
          <span className="mt-2 size-1.5 shrink-0 rounded-full bg-[var(--accent)]" aria-hidden />
          <span>{r}</span>
        </li>
      ))}
    </ul>
  );
}
