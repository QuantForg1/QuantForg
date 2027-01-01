"use client";

import { useState, type ReactNode } from "react";
import { ArrowDownLeft, ArrowUpRight, Check, Copy } from "lucide-react";
import { toast } from "sonner";
import { Badge } from "@/components/ui/badge";
import { ApiError } from "@/lib/api/client";
import { asRecord, str } from "@/lib/desk";
import { cn } from "@/lib/utils";
import { money, shortAddress, STATUS } from "@/lib/wallet/wallet-form";

export type Row = Record<string, unknown>;

export function problem(e: unknown): string {
  const d = e instanceof ApiError ? asRecord(asRecord(e.details).detail) : {};
  return str(d.message, "") || (e instanceof Error ? e.message : "Something went wrong. Try again.");
}

export function when(v: unknown): string {
  const d = new Date(str(v, ""));
  return Number.isNaN(d.getTime())
    ? "—"
    : d.toLocaleString(undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

const COIN_TONE: Record<string, string> = {
  USDT: "bg-[#1f9d78] text-white",
  BTC: "bg-[#e38b1c] text-[#1b1002]",
  ETH: "bg-[#6475d9] text-white",
  LTC: "bg-[#8fa6bd] text-[#081624]",
};

export function CoinMark({ symbol, className }: { symbol: string; className?: string }) {
  return (
    <span
      aria-hidden
      className={cn(
        "grid h-9 w-9 shrink-0 place-items-center rounded-full text-[10px] font-bold tracking-tight",
        COIN_TONE[symbol] ?? "bg-[var(--surface-3)] text-[var(--fg)]",
        className,
      )}
    >
      {symbol}
    </span>
  );
}

export function CopyButton({ value, label }: { value: string; label: string }) {
  const [done, setDone] = useState(false);
  return (
    <button
      type="button"
      aria-label={`Copy ${label}`}
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(value);
          setDone(true);
          window.setTimeout(() => setDone(false), 1800);
        } catch {
          toast.error("Could not copy. Press and hold the text to copy it.");
        }
      }}
      className={cn(
        "inline-flex h-11 shrink-0 items-center gap-1.5 rounded-[var(--radius-sm)] px-3 text-xs font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)] sm:h-9",
        done
          ? "bg-[var(--success-soft)] text-[var(--success)]"
          : "bg-[var(--accent-soft)] text-[var(--accent)] hover:bg-[var(--surface-3)]",
      )}
    >
      {done ? <Check className="h-4 w-4" aria-hidden /> : <Copy className="h-4 w-4" aria-hidden />}
      <span aria-live="polite">{done ? "Copied" : "Copy"}</span>
    </button>
  );
}

/** One deposit or withdrawal, the same on the client page and the finance desk. */
export function RequestRow({ row, children }: { row: Row; children?: ReactNode }) {
  const deposit = str(row.kind) === "deposit";
  const state = str(row.status);
  const status = STATUS[state] ?? { label: state, tone: "neutral" as const };
  const Icon = deposit ? ArrowDownLeft : ArrowUpRight;
  const address = str(row.address, "");
  const txid = str(row.txid, "");
  return (
    <li className="px-4 py-4 sm:px-6">
      <div className="flex items-start gap-3">
        <span
          className={cn(
            "grid h-9 w-9 shrink-0 place-items-center rounded-full",
            deposit ? "bg-[var(--success-soft)] text-[var(--success)]" : "bg-[var(--surface-3)] text-[var(--fg-muted)]",
          )}
        >
          <Icon className="h-4 w-4" aria-hidden />
        </span>
        <div className="min-w-0 flex-1">
          <p className="text-sm font-medium">
            {deposit ? "Deposit" : "Withdrawal"} <span className="text-[var(--fg-muted)]">{str(row.symbol)}</span>
          </p>
          <p className="mt-0.5 break-words text-xs text-[var(--fg-muted)]">
            {row.email ? <span className="block break-all">{str(row.email)}</span> : null}
            {when(row.created_at)} · {str(row.network)}
          </p>
          {!deposit && address ? (
            <p className="mt-0.5 font-mono text-xs text-[var(--fg-muted)]" title={address}>
              To {shortAddress(address)}
            </p>
          ) : null}
          {txid ? (
            <p className="mt-0.5 break-all font-mono text-xs text-[var(--fg-muted)]">Transaction {txid}</p>
          ) : null}
          {str(row.note, "") ? <p className="mt-1 text-xs text-[var(--fg)]">{str(row.note)}</p> : null}
        </div>
        <div className="shrink-0 text-right">
          <p className={cn("mb-1 text-sm font-semibold tabular-nums", state !== "completed" && "text-[var(--fg-muted)]")}>
            {state !== "completed" ? "" : deposit ? "+" : "−"}
            {money(row.credited ?? row.amount)}
          </p>
          <Badge tone={status.tone}>{status.label}</Badge>
        </div>
      </div>
      {children ? <div className="mt-3 flex flex-wrap justify-end gap-2">{children}</div> : null}
    </li>
  );
}
