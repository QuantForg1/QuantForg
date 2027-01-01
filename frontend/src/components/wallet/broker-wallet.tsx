"use client";

import { useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowDownToLine,
  ArrowUpFromLine,
  Bitcoin,
  CreditCard,
  Landmark,
  Loader2,
  Smartphone,
  type LucideIcon,
} from "lucide-react";
import { toast } from "sonner";
import { DeskError, DeskSkeleton } from "@/components/desk/primitives";
import { PageHeader } from "@/components/layout/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ApiError } from "@/lib/api/client";
import { brokerWalletApi } from "@/lib/api/endpoints";
import { asList, asRecord, num, str } from "@/lib/desk";
import { cn } from "@/lib/utils";
import { amountProblem, money, STATUS, type WalletKind } from "@/lib/wallet/wallet-form";

type Row = Record<string, unknown>;

const METHOD_ICON: Record<string, LucideIcon> = {
  mtn_momo: Smartphone,
  airtel_money: Smartphone,
  bank: Landmark,
  card: CreditCard,
  usdt: Bitcoin,
};
const QUICK = ["50", "100", "500", "1000"];

function problem(e: unknown): string {
  const d = e instanceof ApiError ? asRecord(asRecord(e.details).detail) : {};
  return str(d.message, "") || (e instanceof Error ? e.message : "Something went wrong. Try again.");
}

function when(v: unknown): string {
  const d = new Date(str(v, ""));
  return Number.isNaN(d.getTime())
    ? "—"
    : d.toLocaleString(undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

export function BrokerWallet() {
  const [view, setView] = useState<"client" | "desk">("client");
  return (
    <div className="mx-auto w-full max-w-5xl space-y-5">
      <PageHeader
        eyebrow="Broker"
        title="Wallet"
        description="Deposits, withdrawals and balance, as your clients would see them."
      />
      <p
        role="note"
        className="rounded-[var(--radius-os)] border border-[var(--warning)]/40 bg-[var(--warning-soft)] px-4 py-3 text-sm text-[var(--fg)]"
      >
        <strong>Practice money.</strong> Only admins see this page. No payment provider is connected, so
        nothing here can take or send real funds.
      </p>
      <div role="group" aria-label="Wallet view" className="inline-flex rounded-[var(--radius-sm)] border border-[var(--border)] p-1">
        {(
          [
            ["client", "Client view"],
            ["desk", "Finance desk"],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            aria-pressed={view === id}
            onClick={() => setView(id)}
            className={cn(
              "h-10 rounded-[var(--radius-sm)] px-4 text-sm font-medium focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)] sm:h-8",
              view === id ? "bg-[var(--surface-3)] text-[var(--fg)]" : "text-[var(--fg-muted)] hover:text-[var(--fg)]",
            )}
          >
            {label}
          </button>
        ))}
      </div>
      {view === "client" ? <ClientWallet /> : <FinanceDesk />}
    </div>
  );
}

function ClientWallet() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["broker-wallet"], queryFn: brokerWalletApi.get, retry: 1, refetchInterval: 20_000 });
  const refresh = () => qc.invalidateQueries({ queryKey: ["broker-wallet"] });
  const cancel = useMutation({
    mutationFn: (id: string) => brokerWalletApi.cancel(id),
    onSuccess: () => toast.success("Withdrawal cancelled. The money is available again."),
    onError: (e) => toast.error(problem(e)),
    onSettled: refresh,
  });

  if (q.isLoading) return <DeskSkeleton rows={4} />;
  if (q.isError) return <DeskError message={problem(q.error)} onRetry={() => void q.refetch()} />;
  const data = asRecord(q.data);
  const currency = str(data.currency, "USD");
  const rows = asList(data.requests).map(asRecord);

  return (
    <div className="grid items-start gap-5 lg:grid-cols-[1.1fr_1fr]">
      <Card>
        <CardContent className="space-y-5 p-5 sm:p-6">
          <div>
            <p className="text-sm text-[var(--fg-muted)]">Balance</p>
            <p className="mt-1 text-4xl font-semibold tabular-nums tracking-tight">{money(data.balance, currency)}</p>
          </div>
          <dl className="grid grid-cols-2 gap-4 border-t border-[var(--border)] pt-4 text-sm">
            <div>
              <dt className="text-[var(--fg-muted)]">Available</dt>
              <dd className="mt-0.5 font-medium tabular-nums">{money(data.available, currency)}</dd>
            </div>
            <div>
              <dt className="text-[var(--fg-muted)]">Withdrawals in review</dt>
              <dd className="mt-0.5 font-medium tabular-nums">{money(data.held, currency)}</dd>
            </div>
          </dl>
        </CardContent>
      </Card>

      <MoveMoney data={data} onDone={refresh} />

      <Card className="lg:col-span-2">
        <CardHeader>
          <CardTitle>History</CardTitle>
        </CardHeader>
        {rows.length === 0 ? (
          <CardContent className="py-10 text-center text-sm text-[var(--fg-muted)]">
            No transactions yet. Make a deposit to see it here.
          </CardContent>
        ) : (
          <ul className="divide-y divide-[var(--border)]">
            {rows.map((r) => (
              <RequestRow key={str(r.id)} row={r}>
                {str(r.status) === "pending" ? (
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={cancel.isPending}
                    onClick={() => cancel.mutate(str(r.id))}
                  >
                    Cancel
                  </Button>
                ) : null}
              </RequestRow>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}

function MoveMoney({ data, onDone }: { data: Row; onDone: () => void }) {
  const [kind, setKind] = useState<WalletKind>("deposit");
  const [method, setMethod] = useState("mtn_momo");
  const [amount, setAmount] = useState("");
  const [touched, setTouched] = useState(false);
  // Same key while retrying the same request, so it can never count twice.
  const key = useRef("");
  const limits = asRecord(data.limits);
  const methods = asList(data.methods).map(asRecord);
  const usable = kind === "deposit" ? methods : methods.filter((m) => m.can_withdraw === true);
  const chosen = usable.some((m) => str(m.id) === method) ? method : str(usable[0]?.id, "");
  const issue = amountProblem({
    kind,
    amount,
    min: num(limits.min, 10),
    max: num(limits.max, 10_000),
    available: num(data.available, 0),
  });

  const send = useMutation({
    mutationFn: () => {
      key.current ||= crypto.randomUUID();
      return brokerWalletApi.request({
        kind,
        method: chosen,
        amount: amount.trim(),
        idempotency_key: key.current,
      });
    },
    onSuccess: () => {
      toast.success(
        kind === "deposit" ? "Practice deposit added to your balance." : "Withdrawal sent for review.",
      );
      key.current = "";
      setAmount("");
      setTouched(false);
    },
    onError: (e) => toast.error(problem(e)),
    onSettled: onDone,
  });
  const change = (fn: () => void) => {
    key.current = "";
    fn();
  };

  return (
    <Card>
      <CardContent className="p-5 sm:p-6">
        <div role="group" aria-label="Deposit or withdraw" className="grid grid-cols-2 gap-2">
          {(
            [
              ["deposit", "Deposit", ArrowDownToLine],
              ["withdrawal", "Withdraw", ArrowUpFromLine],
            ] as const
          ).map(([id, label, Icon]) => (
            <Button
              key={id}
              type="button"
              variant={kind === id ? "default" : "outline"}
              aria-pressed={kind === id}
              disabled={send.isPending}
              onClick={() => change(() => setKind(id))}
            >
              <Icon className="h-4 w-4" aria-hidden />
              {label}
            </Button>
          ))}
        </div>

        {usable.length === 0 ? (
          <p className="py-10 text-center text-sm text-[var(--fg-muted)]">
            Withdrawals go back to a method you deposited with. Make a deposit first.
          </p>
        ) : (
          <form
            className="mt-5 space-y-5"
            onSubmit={(e) => {
              e.preventDefault();
              setTouched(true);
              if (!issue && !send.isPending) send.mutate();
            }}
          >
            <fieldset disabled={send.isPending}>
              <legend className="mb-2 text-sm font-medium">{kind === "deposit" ? "Pay with" : "Withdraw to"}</legend>
              <div className="grid grid-cols-2 gap-2">
                {usable.map((m) => {
                  const id = str(m.id);
                  const Icon = METHOD_ICON[id] ?? Landmark;
                  return (
                    <label
                      key={id}
                      className={cn(
                        "flex min-h-11 cursor-pointer items-center gap-2 rounded-[var(--radius-sm)] border px-3 py-2 text-sm focus-within:ring-2 focus-within:ring-[var(--ring)]",
                        chosen === id
                          ? "border-[var(--accent)] bg-[var(--accent-soft)]"
                          : "border-[var(--border)] hover:border-[var(--border-strong)]",
                      )}
                    >
                      <input
                        type="radio"
                        name="wallet-method"
                        className="sr-only"
                        checked={chosen === id}
                        onChange={() => change(() => setMethod(id))}
                      />
                      <Icon className="h-4 w-4 shrink-0 text-[var(--fg-muted)]" aria-hidden />
                      <span>{str(m.label)}</span>
                    </label>
                  );
                })}
              </div>
            </fieldset>

            <div>
              <Label htmlFor="wallet-amount">Amount (USD)</Label>
              <Input
                id="wallet-amount"
                inputMode="decimal"
                autoComplete="off"
                placeholder="0.00"
                className="mt-2 h-12 text-lg tabular-nums"
                value={amount}
                disabled={send.isPending}
                aria-invalid={touched && Boolean(issue)}
                aria-describedby="wallet-amount-help"
                onChange={(e) => change(() => setAmount(e.target.value))}
                onBlur={() => amount && setTouched(true)}
              />
              <p
                id="wallet-amount-help"
                className={cn("mt-2 text-xs", touched && issue ? "text-[var(--danger)]" : "text-[var(--fg-muted)]")}
              >
                {touched && issue
                  ? issue
                  : kind === "deposit"
                    ? `From ${money(limits.min)} to ${money(limits.max)}. No fee.`
                    : `Available: ${money(data.available)}. No fee. Reviewed by the finance desk.`}
              </p>
              <div className="mt-3 flex flex-wrap gap-2">
                {kind === "deposit" ? (
                  QUICK.map((v) => (
                    <Button key={v} type="button" size="sm" variant="secondary" onClick={() => change(() => setAmount(v))}>
                      ${Number(v).toLocaleString("en-US")}
                    </Button>
                  ))
                ) : (
                  <Button
                    type="button"
                    size="sm"
                    variant="secondary"
                    disabled={num(data.available, 0) <= 0}
                    onClick={() => change(() => setAmount(str(data.available, "")))}
                  >
                    Withdraw all
                  </Button>
                )}
              </div>
            </div>

            <Button type="submit" size="lg" className="w-full" disabled={send.isPending}>
              {send.isPending ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : null}
              {kind === "deposit" ? "Deposit practice money" : "Request withdrawal"}
            </Button>
          </form>
        )}
      </CardContent>
    </Card>
  );
}

function RequestRow({ row, children }: { row: Row; children?: React.ReactNode }) {
  const deposit = str(row.kind) === "deposit";
  const status = STATUS[str(row.status)] ?? { label: str(row.status), tone: "neutral" as const };
  const Icon = deposit ? ArrowDownToLine : ArrowUpFromLine;
  return (
    <li className="flex flex-wrap items-center gap-x-3 gap-y-2 px-4 py-3">
      <Icon className={cn("h-4 w-4 shrink-0", deposit ? "text-[var(--success)]" : "text-[var(--fg-muted)]")} aria-hidden />
      <div className="min-w-0 flex-1">
        <p className="text-sm font-medium">
          {deposit ? "Deposit" : "Withdrawal"} · {str(row.method_label)}
        </p>
        <p className="break-words text-xs text-[var(--fg-muted)]">
          {row.email ? `${str(row.email)} · ` : ""}
          {when(row.created_at)} · {str(row.reference)}
        </p>
        {str(row.note, "") ? <p className="text-xs text-[var(--fg-muted)]">Note: {str(row.note)}</p> : null}
      </div>
      <div className="text-right">
        <p className="text-sm font-semibold tabular-nums">
          {deposit ? "+" : "−"}
          {money(row.amount)}
        </p>
        <Badge tone={status.tone}>{status.label}</Badge>
      </div>
      {children ? <div className="flex w-full justify-end gap-2 sm:w-auto">{children}</div> : null}
    </li>
  );
}

function FinanceDesk() {
  const qc = useQueryClient();
  const [rejecting, setRejecting] = useState("");
  const [note, setNote] = useState("");
  const q = useQuery({
    queryKey: ["broker-wallet", "desk"],
    queryFn: brokerWalletApi.desk,
    retry: 1,
    refetchInterval: 15_000,
  });
  const decide = useMutation({
    mutationFn: (v: { id: string; action: "approve" | "reject"; note: string }) =>
      brokerWalletApi.decide(v.id, { action: v.action, note: v.note }),
    onSuccess: (_d, v) => {
      toast.success(v.action === "approve" ? "Withdrawal approved." : "Withdrawal rejected. The money went back to the client.");
      setRejecting("");
      setNote("");
    },
    onError: (e) => toast.error(problem(e)),
    onSettled: () => qc.invalidateQueries({ queryKey: ["broker-wallet"] }),
  });

  if (q.isLoading) return <DeskSkeleton rows={4} />;
  if (q.isError) return <DeskError message={problem(q.error)} onRetry={() => void q.refetch()} />;
  const data = asRecord(q.data);
  const totals = asRecord(data.totals);
  const pending = asList(data.pending).map(asRecord);
  const recent = asList(data.recent).map(asRecord);

  return (
    <div className="space-y-5">
      <Card>
        <dl className="grid grid-cols-2 gap-4 p-5 text-sm sm:grid-cols-4">
          {(
            [
              ["Client balances", money(totals.clients)],
              ["Withdrawals in review", money(totals.held)],
              ["Wallets", String(num(totals.wallets, 0))],
            ] as const
          ).map(([label, value]) => (
            <div key={label}>
              <dt className="text-[var(--fg-muted)]">{label}</dt>
              <dd className="mt-0.5 text-lg font-semibold tabular-nums">{value}</dd>
            </div>
          ))}
          <div>
            <dt className="text-[var(--fg-muted)]">Books</dt>
            <dd className="mt-1">
              <Badge tone={totals.balanced === true ? "success" : "danger"}>
                {totals.balanced === true ? "Balanced" : "Do not match"}
              </Badge>
            </dd>
          </div>
        </dl>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Waiting for approval</CardTitle>
        </CardHeader>
        {pending.length === 0 ? (
          <CardContent className="py-8 text-center text-sm text-[var(--fg-muted)]">No withdrawals are waiting.</CardContent>
        ) : (
          <ul className="divide-y divide-[var(--border)]">
            {pending.map((r) => {
              const id = str(r.id);
              return (
                <RequestRow key={id} row={r}>
                  {rejecting === id ? (
                    <form
                      className="flex w-full flex-wrap justify-end gap-2"
                      onSubmit={(e) => {
                        e.preventDefault();
                        decide.mutate({ id, action: "reject", note: note.trim() });
                      }}
                    >
                      <Input
                        autoFocus
                        required
                        minLength={3}
                        maxLength={300}
                        value={note}
                        onChange={(e) => setNote(e.target.value)}
                        placeholder="Reason the client will see"
                        aria-label="Reason the client will see"
                        className="h-10 min-w-0 flex-1 sm:h-8 sm:w-56"
                      />
                      <Button type="submit" size="sm" variant="danger" disabled={decide.isPending}>
                        Reject
                      </Button>
                      <Button type="button" size="sm" variant="ghost" onClick={() => setRejecting("")}>
                        Back
                      </Button>
                    </form>
                  ) : (
                    <>
                      <Button
                        size="sm"
                        variant="outline"
                        disabled={decide.isPending}
                        onClick={() => {
                          setNote("");
                          setRejecting(id);
                        }}
                      >
                        Reject
                      </Button>
                      <Button size="sm" disabled={decide.isPending} onClick={() => decide.mutate({ id, action: "approve", note: "" })}>
                        Approve
                      </Button>
                    </>
                  )}
                </RequestRow>
              );
            })}
          </ul>
        )}
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Recent</CardTitle>
        </CardHeader>
        {recent.length === 0 ? (
          <CardContent className="py-8 text-center text-sm text-[var(--fg-muted)]">Nothing yet.</CardContent>
        ) : (
          <ul className="divide-y divide-[var(--border)]">
            {recent.map((r) => (
              <RequestRow key={str(r.id)} row={r} />
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
