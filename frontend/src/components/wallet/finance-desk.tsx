"use client";

import Link from "next/link";
import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { DeskError, DeskSkeleton } from "@/components/desk/primitives";
import { PageHeader } from "@/components/layout/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { FilterBar, HistoryItem } from "@/components/wallet/history";
import { CopyButton, problem, RequestRow, type Row } from "@/components/wallet/wallet-parts";
import { brokerWalletApi } from "@/lib/api/endpoints";
import { asList, asRecord, num, str } from "@/lib/desk";
import { money } from "@/lib/wallet/wallet-form";

type Action = "start" | "sent" | "paid" | "reject";
type Decision = { row: Row; action: Action; value?: string; amount?: string };

const DONE: Record<Action, string> = {
  start: "Marked as being paid. The client can no longer cancel it.",
  sent: "Withdrawal completed.",
  paid: "Marked as paid. The money is in the client's balance.",
  reject: "Rejected. The client sees your reason.",
};

const FILTERS = [
  ["", "All"],
  ["deposit", "Deposits"],
  ["withdrawal", "Withdrawals"],
] as const;

export function FinanceDesk() {
  const qc = useQueryClient();
  const [kind, setKind] = useState("");
  const [search, setSearch] = useState("");
  const q = useQuery({
    queryKey: ["broker-wallet", "desk"],
    queryFn: brokerWalletApi.desk,
    retry: 1,
    refetchInterval: 20_000,
  });
  const decide = useMutation({
    mutationFn: ({ row, action, value = "", amount }: Decision) => {
      const id = str(row.id);
      if (action === "paid") return brokerWalletApi.decideDeposit(id, { action, amount, txid: value });
      if (action === "start") return brokerWalletApi.decideWithdrawal(id, { action });
      if (action === "sent") return brokerWalletApi.decideWithdrawal(id, { action, txid: value });
      return str(row.kind) === "deposit"
        ? brokerWalletApi.decideDeposit(id, { action, note: value })
        : brokerWalletApi.decideWithdrawal(id, { action, note: value });
    },
    onSuccess: (_d, v) => toast.success(DONE[v.action]),
    onError: (e) => toast.error(problem(e)),
    onSettled: () => qc.invalidateQueries({ queryKey: ["broker-wallet"] }),
  });

  if (q.isLoading) return <DeskSkeleton rows={5} />;
  if (q.isError) return <DeskError message={problem(q.error)} onRetry={() => void q.refetch()} />;
  const data = asRecord(q.data);
  const totals = asRecord(data.totals);
  const pending = asList(data.pending).map(asRecord);
  const find = search.trim().toLowerCase();
  const recent = asList(data.recent)
    .map(asRecord)
    .filter(
      (r) =>
        str(r.provider_status, "") !== "not_created" &&
        (!kind || str(r.kind) === kind) &&
        [r.email, r.reference, r.txid].some((v) => str(v, "").toLowerCase().includes(find)),
    );
  const open = data.public_open === true;

  return (
    <div className="mx-auto w-full max-w-5xl space-y-5">
      <PageHeader
        eyebrow="Broker"
        title="Finance desk"
        description="Client balances, withdrawals to pay and deposits to review."
        actions={
          <Button asChild variant="secondary">
            <Link href="/funds">Open my wallet</Link>
          </Button>
        }
      />
      {open && data.provider_ready === true ? null : (
        <p
          role="note"
          className="rounded-[var(--radius-os)] border border-[var(--warning)]/40 bg-[var(--warning-soft)] px-4 py-3 text-sm"
        >
          {data.provider_ready === true ? (
            <>
              <strong>Closed to clients.</strong> Owners and admins can deposit now, with real crypto. Two locks keep
              clients out: the licence is {data.licence ? "recorded" : "not recorded yet"}, and WALLET_DEPOSITS_OPEN on
              Railway is {data.switch_on === true ? "on" : "off"}.
            </>
          ) : (
            <>
              <strong>Payments are not connected.</strong> The payment provider keys are missing on the server.
            </>
          )}
        </p>
      )}

      {data.binance_keys === true && data.binance_ready !== true ? (
        <p
          role="note"
          className="rounded-[var(--radius-os)] border border-[var(--warning)]/40 bg-[var(--warning-soft)] px-4 py-3 text-sm"
        >
          <strong>Binance Pay is off.</strong> Your keys are saved, but Binance does not let your merchant account look
          up orders, so a payment could not be confirmed. It turns on by itself once Binance allows it.
        </p>
      ) : null}

      <Card>
        <dl className="grid grid-cols-2 gap-4 p-5 text-sm sm:grid-cols-4 sm:p-6">
          {(
            [
              ["Client balances", money(totals.clients)],
              ["In withdrawals", money(totals.held)],
              ["Wallets", String(num(totals.wallets, 0))],
            ] as const
          ).map(([label, value]) => (
            <div key={label}>
              <dt className="text-[var(--fg-muted)]">{label}</dt>
              <dd className="mt-1 text-xl font-semibold tabular-nums">{value}</dd>
            </div>
          ))}
          <div>
            <dt className="text-[var(--fg-muted)]">Books</dt>
            <dd className="mt-1.5">
              <Badge tone={totals.balanced === true ? "success" : "danger"}>
                {totals.balanced === true ? "Balanced" : "Do not match"}
              </Badge>
            </dd>
          </div>
        </dl>
      </Card>

      <Card className="overflow-hidden">
        <CardHeader>
          <CardTitle>To do</CardTitle>
        </CardHeader>
        {pending.length === 0 ? (
          <CardContent className="py-10 text-center text-sm text-[var(--fg-muted)]">
            Nothing is waiting for you.
          </CardContent>
        ) : (
          <ul className="divide-y divide-[var(--border)]">
            {pending.map((r) => (
              <RequestRow key={`${str(r.id)}-${str(r.status)}`} row={r}>
                <Decide row={r} busy={decide.isPending} onDecide={(d) => decide.mutate({ row: r, ...d })} />
              </RequestRow>
            ))}
          </ul>
        )}
      </Card>

      <section aria-labelledby="desk-history">
        <div className="mb-3 flex flex-col gap-3 sm:flex-row sm:items-center">
          <h2 id="desk-history" className="text-base font-semibold sm:mr-2">
            History
          </h2>
          <FilterBar options={FILTERS} value={kind} onPick={setKind} />
          <Input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Email, reference or transaction"
            aria-label="Search history"
            className="sm:ml-auto sm:w-64"
          />
        </div>
        <Card className="overflow-hidden">
          {recent.length === 0 ? (
            <CardContent className="py-10 text-center text-sm text-[var(--fg-muted)]">Nothing to show.</CardContent>
          ) : (
            <ul className="divide-y divide-[var(--border)]">
              {recent.map((r) => (
                <HistoryItem key={`${str(r.id)}-${str(r.status)}`} row={r}>
                  {r.can_mark_paid === true ? (
                    <Decide row={r} busy={decide.isPending} onDecide={(d) => decide.mutate({ row: r, ...d })} />
                  ) : null}
                </HistoryItem>
              ))}
            </ul>
          )}
        </Card>
      </section>
    </div>
  );
}

type Choice = Omit<Decision, "row">;

function Decide({ row, busy, onDecide }: { row: Row; busy: boolean; onDecide: (d: Choice) => void }) {
  const [form, setForm] = useState<"" | "paid" | "sent" | "reject">("");
  const [value, setValue] = useState("");
  const [amount, setAmount] = useState(str(row.amount, ""));
  const deposit = str(row.kind) === "deposit";
  const state = str(row.status);
  const paying = state === "processing";
  const label = form === "reject" ? "Reason the client will see" : "Transaction ID";
  const received = str(row.paid_amount, "");

  return (
    <div className="w-full space-y-3">
      {deposit ? (
        <p className="text-xs leading-relaxed text-[var(--fg-muted)]">
          Asked for {str(row.pay_amount, "") || "—"} {str(row.symbol)}
          {received && received !== "0" ? `, received ${received}` : ""}. Provider payment{" "}
          <span className="break-all">{str(row.provider_payment_id, "") || "—"}</span>.
        </p>
      ) : paying ? (
        <div className="flex items-center gap-2 rounded-[var(--radius-sm)] border border-[var(--border)] px-3 py-2">
          <p className="min-w-0 flex-1 text-xs text-[var(--fg-muted)]">
            Send {money(row.amount)} in {str(row.symbol)} on {str(row.network)} to
            <span className="block break-all font-mono text-[var(--fg)]">{str(row.address)}</span>
          </p>
          <CopyButton value={str(row.address)} label="address" />
        </div>
      ) : null}
      {form ? (
        <form
          className="space-y-3"
          onSubmit={(e) => {
            e.preventDefault();
            onDecide({ action: form, value: value.trim(), amount: amount.trim() });
          }}
        >
          {form === "paid" ? (
            <>
              <p className="text-xs leading-relaxed">
                Do this only after you have seen the money in your NOWPayments or Binance account. It goes into the
                client&apos;s balance at once and cannot be undone here.
              </p>
              <label className="block text-xs text-[var(--fg-muted)]">
                Amount to add in USD
                <Input
                  required
                  inputMode="decimal"
                  pattern="\d+(\.\d{1,2})?"
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                  className="mt-1"
                />
              </label>
            </>
          ) : null}
          <label className="block text-xs text-[var(--fg-muted)]">
            {label}
            <Input
              autoFocus
              required
              minLength={form === "reject" ? 3 : form === "paid" ? 6 : undefined}
              maxLength={form === "reject" ? 300 : 160}
              value={value}
              onChange={(e) => setValue(e.target.value)}
              className="mt-1"
            />
          </label>
          <div className="flex justify-end gap-2">
            <Button type="button" size="sm" variant="ghost" onClick={() => setForm("")}>
              Back
            </Button>
            <Button type="submit" size="sm" variant={form === "reject" ? "danger" : "default"} disabled={busy}>
              {form === "reject" ? "Reject" : form === "paid" ? `Add ${money(amount)}` : "Mark as sent"}
            </Button>
          </div>
        </form>
      ) : (
        <div className="flex flex-wrap justify-end gap-2">
          {!deposit || state === "review" ? (
            <Button
              size="sm"
              variant="outline"
              disabled={busy}
              onClick={() => {
                setValue("");
                setForm("reject");
              }}
            >
              Reject
            </Button>
          ) : null}
          {!deposit && !paying ? (
            <Button size="sm" disabled={busy} onClick={() => onDecide({ action: "start" })}>
              Approve and pay
            </Button>
          ) : deposit && row.can_mark_paid !== true ? null : (
            <Button
              size="sm"
              disabled={busy}
              onClick={() => {
                setValue("");
                setForm(deposit ? "paid" : "sent");
              }}
            >
              {deposit ? "Mark as paid" : "I have sent it"}
            </Button>
          )}
        </div>
      )}
    </div>
  );
}
