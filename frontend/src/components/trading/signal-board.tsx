"use client";

import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  ArrowDownRight,
  ArrowUpRight,
  CheckCircle2,
  Clock,
  Crosshair,
  Info,
  RefreshCw,
  ShieldAlert,
  Target,
  TrendingDown,
  TrendingUp,
  XCircle,
} from "lucide-react";
import { signalBoardApi } from "@/lib/api/endpoints";
import { cn } from "@/lib/utils";
import {
  asBoard,
  price,
  progressPosition,
  signedPips,
  signedR,
  timeAgo,
  type BoardSignal,
  type SignalBoard,
} from "@/lib/trading/signal-board";

const POLL_MS = 15_000;

function tone(v: number | null | undefined): string {
  if (v == null || v === 0) return "text-[var(--fg)]";
  return v > 0 ? "text-[var(--success)]" : "text-[var(--danger)]";
}

function SideBadge({ side, size = "sm" }: { side: "BUY" | "SELL"; size?: "sm" | "lg" }) {
  const buy = side === "BUY";
  const Icon = buy ? ArrowUpRight : ArrowDownRight;
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full font-semibold tracking-wide",
        size === "lg" ? "px-3 py-1 text-sm" : "px-2 py-0.5 text-[11px]",
        buy
          ? "bg-[color-mix(in_srgb,var(--success)_16%,transparent)] text-[var(--success)]"
          : "bg-[color-mix(in_srgb,var(--danger)_16%,transparent)] text-[var(--danger)]",
      )}
    >
      <Icon className={size === "lg" ? "h-4 w-4" : "h-3 w-3"} aria-hidden />
      {side}
    </span>
  );
}

function StatusChip({ status }: { status: BoardSignal["status"] }) {
  const map = {
    RUNNING: {
      label: "Running",
      Icon: Activity,
      cls: "bg-[var(--accent-soft)] text-[var(--accent)]",
    },
    WIN: {
      label: "Target hit",
      Icon: CheckCircle2,
      cls: "bg-[color-mix(in_srgb,var(--success)_14%,transparent)] text-[var(--success)]",
    },
    LOSS: {
      label: "Stopped",
      Icon: XCircle,
      cls: "bg-[color-mix(in_srgb,var(--danger)_14%,transparent)] text-[var(--danger)]",
    },
  }[status];
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium",
        map.cls,
      )}
    >
      <map.Icon className="h-3 w-3" aria-hidden />
      {map.label}
    </span>
  );
}

function Level({ label, value, accent }: { label: string; value: string; accent?: string }) {
  return (
    <div className="min-w-0 rounded-xl bg-[var(--surface-2)] px-3 py-2.5">
      <div className="text-[11px] uppercase tracking-wider text-[var(--fg-muted)]">{label}</div>
      <div className={cn("mt-0.5 truncate font-mono text-[15px] font-semibold", accent)}>
        {value}
      </div>
    </div>
  );
}

function ProgressRail({ sig }: { sig: BoardSignal }) {
  const pos = progressPosition(sig);
  const entryPos = progressPosition({ ...sig, current_price: sig.entry });
  return (
    <div className="mt-4">
      <div className="relative h-2 rounded-full bg-[var(--surface-3)]">
        <div
          className="absolute inset-y-0 left-0 rounded-l-full bg-[color-mix(in_srgb,var(--danger)_45%,transparent)]"
          style={{ width: `${entryPos * 100}%` }}
        />
        <div
          className="absolute inset-y-0 right-0 rounded-r-full bg-[color-mix(in_srgb,var(--success)_45%,transparent)]"
          style={{ width: `${(1 - entryPos) * 100}%` }}
        />
        <div
          className="absolute top-1/2 h-4 w-0.5 -translate-y-1/2 bg-[var(--fg-muted)]"
          style={{ left: `${entryPos * 100}%` }}
          aria-hidden
        />
        <div
          className="absolute top-1/2 h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-[var(--bg)] bg-[var(--fg)] shadow"
          style={{ left: `${pos * 100}%` }}
          aria-label="Current price"
        />
      </div>
      <div className="mt-1.5 flex justify-between text-[11px] text-[var(--fg-muted)]">
        <span>Stop {price(sig.stop_loss)}</span>
        <span>Entry</span>
        <span>Target {price(sig.take_profit)}</span>
      </div>
    </div>
  );
}

function CurrentSignal({ board }: { board: SignalBoard }) {
  const sig = board.current;
  if (!sig) {
    const trend = board.h1_trend;
    const TrendIcon = trend === "DOWN" ? TrendingDown : TrendingUp;
    return (
      <section className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-5 sm:p-6">
        <div className="flex items-center gap-2 text-xs uppercase tracking-[0.18em] text-[var(--fg-muted)]">
          <Clock className="h-3.5 w-3.5" aria-hidden /> No open signal
        </div>
        <div className="mt-3 text-2xl font-semibold text-[var(--fg)]">Waiting for a setup</div>
        <p className="mt-2 text-sm leading-relaxed text-[var(--fg-muted)]">
          {trend === "UP" || trend === "DOWN" ? (
            <>
              <TrendIcon className="mr-1 inline h-4 w-4 align-[-2px]" aria-hidden />
              Gold is in an H1 {trend === "UP" ? "up" : "down"}-trend. A signal is published
              when a closed bar breaks out in the trend direction.
            </>
          ) : (
            "No clear H1 trend. The strategy waits instead of trading a range."
          )}
        </p>
      </section>
    );
  }
  const buy = sig.side === "BUY";
  return (
    <section
      className={cn(
        "relative overflow-hidden rounded-2xl border bg-[var(--surface)] p-5 sm:p-6",
        buy
          ? "border-[color-mix(in_srgb,var(--success)_40%,var(--border))]"
          : "border-[color-mix(in_srgb,var(--danger)_40%,var(--border))]",
      )}
    >
      <div className="flex flex-wrap items-center gap-2">
        <SideBadge side={sig.side} size="lg" />
        <StatusChip status="RUNNING" />
        <span className="rounded-full bg-[var(--surface-2)] px-2 py-0.5 text-[11px] text-[var(--fg-muted)]">
          {sig.timeframe}
        </span>
        <span className="ml-auto text-xs text-[var(--fg-muted)]">
          Entered {timeAgo(sig.published_at)}
        </span>
      </div>

      <div className="mt-5 flex items-end justify-between gap-4">
        <div>
          <div className="text-xs uppercase tracking-wider text-[var(--fg-muted)]">Live result</div>
          <div className={cn("mt-1 font-mono text-4xl font-bold leading-none", tone(sig.floating_pips))}>
            {signedPips(sig.floating_pips)}
            <span className="ml-1 text-base font-medium text-[var(--fg-muted)]">pips</span>
          </div>
          <div className={cn("mt-1 font-mono text-sm", tone(sig.floating_r))}>
            {signedR(sig.floating_r)}
          </div>
        </div>
        <div className="text-right">
          <div className="text-xs uppercase tracking-wider text-[var(--fg-muted)]">Price</div>
          <div className="mt-1 font-mono text-xl font-semibold text-[var(--fg)]">
            {price(sig.current_price ?? board.price)}
          </div>
        </div>
      </div>

      <ProgressRail sig={sig} />

      <div className="mt-5 grid grid-cols-3 gap-2">
        <Level label="Entry" value={price(sig.entry)} />
        <Level label="Stop" value={price(sig.stop_loss)} accent="text-[var(--danger)]" />
        <Level label="Target" value={price(sig.take_profit)} accent="text-[var(--success)]" />
      </div>
      <div className="mt-2 grid grid-cols-2 gap-2">
        <Level label="Risk" value={`${sig.risk_pips.toFixed(1)} pips`} />
        <Level label="Reward" value={`${sig.target_pips.toFixed(1)} pips · ${board.target_r}R`} />
      </div>
    </section>
  );
}

function StatCard({ label, value, cls }: { label: string; value: string; cls?: string }) {
  return (
    <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] px-3 py-3">
      <div className="text-[11px] uppercase tracking-wider text-[var(--fg-muted)]">{label}</div>
      <div className={cn("mt-1 font-mono text-lg font-semibold text-[var(--fg)]", cls)}>{value}</div>
    </div>
  );
}

function Stats({ board }: { board: SignalBoard }) {
  const s = board.stats;
  return (
    <section>
      <h2 className="mb-2 text-sm font-semibold text-[var(--fg)]">Track record</h2>
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        <StatCard label="Win rate" value={s.win_rate == null ? "—" : `${s.win_rate}%`} />
        <StatCard label="Net pips" value={signedPips(s.net_pips)} cls={tone(s.net_pips)} />
        <StatCard label="Net R" value={signedR(s.net_r)} cls={tone(s.net_r)} />
        <StatCard
          label="Profit factor"
          value={s.profit_factor == null ? "—" : s.profit_factor.toFixed(2)}
        />
      </div>
      <p className="mt-2 text-xs text-[var(--fg-muted)]">
        {s.closed} closed ({s.wins} won, {s.losses} lost) · {s.running} running · last{" "}
        {s.signals} signals
      </p>
    </section>
  );
}

function HistoryRow({ sig }: { sig: BoardSignal }) {
  const result = sig.status === "RUNNING" ? sig.floating_pips : sig.result_pips;
  return (
    <li className="flex items-center gap-3 px-4 py-3">
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-1.5">
          <SideBadge side={sig.side} />
          <span className="text-[11px] text-[var(--fg-muted)]">{sig.timeframe}</span>
          <StatusChip status={sig.status} />
        </div>
        <div className="mt-1 truncate font-mono text-xs text-[var(--fg-muted)]">
          {price(sig.entry)} → {sig.exit_price != null ? price(sig.exit_price) : price(sig.current_price)}
          <span className="ml-2 font-sans">{timeAgo(sig.published_at)}</span>
        </div>
      </div>
      <div className="text-right">
        <div className={cn("font-mono text-sm font-semibold", tone(result))}>
          {signedPips(result)}
        </div>
        <div className="font-mono text-[11px] text-[var(--fg-muted)]">
          {signedR(sig.status === "RUNNING" ? sig.floating_r : sig.result_r)}
        </div>
      </div>
    </li>
  );
}

export function SignalBoardView() {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 30_000);
    return () => clearInterval(t);
  }, []);
  const q = useQuery({
    queryKey: ["signal-board"],
    queryFn: () => signalBoardApi.board(),
    refetchInterval: POLL_MS,
    retry: 1,
    placeholderData: (prev) => prev,
  });
  const board = asBoard(q.data);
  void now;

  return (
    <div className="mx-auto w-full max-w-3xl min-w-0 space-y-5">
      <header className="flex items-start justify-between gap-3">
        <div className="flex min-w-0 items-center gap-3">
          <span className="inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-[var(--accent-soft)] text-[var(--accent)]">
            <Crosshair className="h-5 w-5" aria-hidden />
          </span>
          <div className="min-w-0">
            <h1 className="text-2xl font-semibold leading-tight tracking-tight text-[var(--fg)]">
              Signal
            </h1>
            <p className="text-sm text-[var(--fg-muted)]">
              XAUUSD · Gold trend strategy · free
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => void q.refetch()}
          className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-[var(--border)] text-[var(--fg-muted)] hover:text-[var(--fg)]"
          aria-label="Refresh"
        >
          <RefreshCw className={cn("h-4 w-4", q.isFetching && "animate-spin")} aria-hidden />
        </button>
      </header>

      {board ? (
        <>
          <div className="flex flex-wrap items-center gap-2 text-xs text-[var(--fg-muted)]">
            <span className="inline-flex items-center gap-1.5">
              <span
                className={cn(
                  "h-2 w-2 rounded-full",
                  board.data_ok === false ? "bg-[var(--danger)]" : "bg-[var(--success)]",
                )}
              />
              {board.data_ok === false ? "Market data delayed" : "Live"}
            </span>
            <span>· Gold {price(board.price)}</span>
            <span>· H1 trend {board.h1_trend === "NONE" ? "none" : board.h1_trend.toLowerCase()}</span>
            <span>· updated {timeAgo(board.as_of)}</span>
          </div>

          <CurrentSignal board={board} />
          {board.running.length > 1 && (
            <p className="text-xs text-[var(--fg-muted)]">
              {board.running.length - 1} more signal{board.running.length > 2 ? "s" : ""} running
              — see history below.
            </p>
          )}

          <Stats board={board} />

          <section>
            <h2 className="mb-2 text-sm font-semibold text-[var(--fg)]">Signal history</h2>
            {board.history.length ? (
              <ul className="divide-y divide-[var(--border)] overflow-hidden rounded-2xl border border-[var(--border)] bg-[var(--surface)]">
                {board.history.map((sig) => (
                  <HistoryRow key={sig.id} sig={sig} />
                ))}
              </ul>
            ) : (
              <p className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-4 text-sm text-[var(--fg-muted)]">
                No signals in the last days yet.
              </p>
            )}
          </section>

          <section className="space-y-2 rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-4 text-xs leading-relaxed text-[var(--fg-muted)]">
            <div className="flex gap-2">
              <Target className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden />
              <span>{board.method} 1 pip = $0.10 on gold.</span>
            </div>
            <div className="flex gap-2">
              <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden />
              <span>{board.disclaimer}</span>
            </div>
          </section>
        </>
      ) : q.isError ? (
        <div className="flex gap-2 rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-5 text-sm text-[var(--fg-muted)]">
          <Info className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
          The signal is temporarily unavailable. It refreshes on its own.
        </div>
      ) : (
        <div className="space-y-3" aria-busy>
          <div className="h-64 animate-pulse rounded-2xl bg-[var(--surface-2)]" />
          <div className="h-20 animate-pulse rounded-2xl bg-[var(--surface-2)]" />
          <div className="h-40 animate-pulse rounded-2xl bg-[var(--surface-2)]" />
        </div>
      )}
    </div>
  );
}
