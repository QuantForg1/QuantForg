"use client";

import Link from "next/link";
import { useState, type ReactNode } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowDownLeft, ArrowUpRight, ChevronDown } from "lucide-react";
import { toast } from "sonner";
import { DeskError, DeskSkeleton } from "@/components/desk/primitives";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Empty, StepHeader, useWallet, WALLET_KEY } from "@/components/wallet/wallet-flow";
import { CopyButton, problem, when, type Row } from "@/components/wallet/wallet-parts";
import { brokerWalletApi } from "@/lib/api/endpoints";
import { asList, asRecord, str } from "@/lib/desk";
import { cn } from "@/lib/utils";
import { money, STATUS } from "@/lib/wallet/wallet-form";

/** Tries that never had an address to pay to are not history. */
function real(r: Row): boolean {
  return str(r.provider_status, "") !== "not_created";
}

const TONE = {
  success: "text-[var(--success)]",
  warning: "text-[var(--warning)]",
  danger: "text-[var(--danger)]",
  neutral: "text-[var(--fg-muted)]",
};

/** The last few moves, on the accounts page. */
export function RecentHistory() {
  const q = useWallet();
  const rows = asList(asRecord(q.data).requests).map(asRecord).filter(real);
  if (rows.length === 0) return null;
  return (
    <section aria-labelledby="history-title">
      <div className="mb-3 flex items-center justify-between gap-3">
        <h2 id="history-title" className="text-base font-semibold">
          History
        </h2>
        {rows.length > 3 ? (
          <Link
            href="/funds/history"
            className="inline-flex min-h-9 items-center text-sm font-medium text-[var(--accent)] hover:underline"
          >
            See all
          </Link>
        ) : null}
      </div>
      <HistoryList rows={rows.slice(0, 3)} />
    </section>
  );
}

const FILTERS = [
  ["", "All"],
  ["deposit", "Deposits"],
  ["withdrawal", "Withdrawals"],
] as const;

export function HistoryPage() {
  const [kind, setKind] = useState("");
  const q = useWallet();
  if (q.isLoading) return <DeskSkeleton rows={6} />;
  if (q.isError) return <DeskError message={problem(q.error)} onRetry={() => void q.refetch()} />;
  const rows = asList(asRecord(q.data).requests)
    .map(asRecord)
    .filter((r) => real(r) && (!kind || str(r.kind) === kind));
  const months = new Map<string, Row[]>();
  for (const r of rows) {
    const month = new Date(str(r.created_at)).toLocaleDateString("en-GB", { month: "long", year: "numeric" });
    months.set(month, [...(months.get(month) ?? []), r]);
  }
  return (
    <div className="mx-auto w-full max-w-2xl">
      <StepHeader title="History" back="/funds" />
      <FilterBar options={FILTERS} value={kind} onPick={setKind} />
      {rows.length === 0 ? (
        <Card className="mt-4">
          <Empty title="Nothing here yet">Your deposits and withdrawals will be listed here.</Empty>
        </Card>
      ) : (
        [...months].map(([month, list]) => (
          <section key={month} aria-label={month} className="mt-6">
            <h2 className="mb-2 !text-sm !font-medium text-[var(--fg-muted)]">{month}</h2>
            <HistoryList rows={list} />
          </section>
        ))
      )}
    </div>
  );
}

export function FilterBar({
  options,
  value,
  onPick,
}: {
  options: readonly (readonly [string, string])[];
  value: string;
  onPick: (v: string) => void;
}) {
  return (
    <div role="group" aria-label="Show" className="flex flex-wrap gap-1.5">
      {options.map(([id, label]) => (
        <button
          key={id}
          type="button"
          aria-pressed={value === id}
          onClick={() => onPick(id)}
          className={cn(
            "rounded-lg px-3.5 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)] sm:h-9",
            value === id
              ? "bg-[var(--accent-soft)] text-[var(--accent)]"
              : "text-[var(--fg-muted)] hover:bg-[var(--surface-2)] hover:text-[var(--fg)]",
          )}
        >
          {label}
        </button>
      ))}
    </div>
  );
}

function HistoryList({ rows }: { rows: Row[] }) {
  const qc = useQueryClient();
  const cancel = useMutation({
    mutationFn: (id: string) => brokerWalletApi.cancel(id),
    onSuccess: () => toast.success("Withdrawal cancelled. The money is available again."),
    onError: (e) => toast.error(problem(e)),
    onSettled: () => void qc.invalidateQueries({ queryKey: WALLET_KEY }),
  });
  return (
    <Card className="overflow-hidden">
      <ul className="divide-y divide-[var(--border)]">
        {rows.map((r) => {
          const id = str(r.id);
          const state = str(r.status);
          const canPay = state === "waiting" && (str(r.address, "") || str(r.checkout_url, ""));
          return (
            <HistoryItem key={id} row={r}>
              {canPay ? (
                <Button asChild size="sm" variant="secondary">
                  <Link href={`/funds/deposit?payment=${id}`}>Open payment</Link>
                </Button>
              ) : state === "pending" ? (
                <Button size="sm" variant="outline" disabled={cancel.isPending} onClick={() => cancel.mutate(id)}>
                  Cancel withdrawal
                </Button>
              ) : null}
            </HistoryItem>
          );
        })}
      </ul>
    </Card>
  );
}

/** One line; everything else opens under it. Also used on the finance desk. */
export function HistoryItem({ row, children }: { row: Row; children?: ReactNode }) {
  const deposit = str(row.kind) === "deposit";
  const state = str(row.status);
  const done = state === "completed";
  const status = STATUS[state] ?? { label: state, tone: "neutral" as const };
  const Icon = deposit ? ArrowDownLeft : ArrowUpRight;
  const facts = (
    [
      ["Reference", str(row.reference, ""), true],
      ["Method", [str(row.symbol, ""), str(row.network, "")].filter(Boolean).join(" · "), false],
      ["Amount requested", row.credited != null && row.credited !== row.amount ? money(row.amount) : "", false],
      [deposit ? "" : "Sent to", deposit ? "" : str(row.address, ""), true],
      ["Transaction", str(row.txid, ""), true],
      ["Finished", row.decided_at ? when(row.decided_at) : "", false],
      ["Decided by", str(row.decided_by, ""), false],
      ["Note", str(row.note, ""), false],
    ] as const
  ).filter(([label, value]) => label && value);
  return (
    <li>
      <details className="group">
        <summary className="flex cursor-pointer list-none items-center gap-3 px-4 py-3.5 transition-colors hover:bg-[var(--surface-2)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-[var(--ring)] sm:px-5 [&::-webkit-details-marker]:hidden">
          <span
            className={cn(
              "grid h-9 w-9 shrink-0 place-items-center rounded-full bg-[var(--surface-2)]",
              done && deposit ? "text-[var(--success)]" : "text-[var(--fg-muted)]",
            )}
          >
            <Icon className="h-4 w-4" aria-hidden />
          </span>
          <span className="min-w-0 flex-1">
            <span className="block truncate text-sm font-medium">
              {str(row.email, "") || (deposit ? "Deposit" : "Withdrawal")}
            </span>
            <span className="mt-0.5 block truncate text-xs text-[var(--fg-muted)]">
              {row.email ? `${deposit ? "Deposit" : "Withdrawal"} · ` : ""}
              {when(row.created_at)}
            </span>
          </span>
          <span className="shrink-0 text-right">
            <span className={cn("block text-sm font-semibold tabular-nums", !done && "text-[var(--fg-muted)]")}>
              {done ? (deposit ? "+" : "−") : ""}
              {money(row.credited ?? row.amount)}
            </span>
            <span className={cn("mt-0.5 block text-xs", TONE[status.tone])}>{status.label}</span>
          </span>
          <ChevronDown
            className="h-4 w-4 shrink-0 text-[var(--fg-muted)] transition-transform group-open:rotate-180 motion-reduce:transition-none"
            aria-hidden
          />
        </summary>
        <div className="px-4 pb-4 sm:px-5 sm:pl-[4.25rem]">
          <dl className="space-y-2 text-sm">
            {facts.map(([label, value, copy]) => (
              <div key={label} className="flex items-center gap-3">
                <dt className="w-28 shrink-0 text-xs text-[var(--fg-muted)]">{label}</dt>
                <dd className={cn("min-w-0 flex-1 break-words", copy && "break-all font-mono text-xs")}>{value}</dd>
                {copy ? <CopyButton value={value} label={label.toLowerCase()} /> : null}
              </div>
            ))}
          </dl>
          {children ? <div className="mt-4">{children}</div> : null}
        </div>
      </details>
    </li>
  );
}
