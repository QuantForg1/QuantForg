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
import { CopyButton, problem, RequestRow, type Row } from "@/components/wallet/wallet-parts";
import { brokerWalletApi } from "@/lib/api/endpoints";
import { asList, asRecord, num, str } from "@/lib/desk";
import { money } from "@/lib/wallet/wallet-form";

type Decision = { row: Row; action: "start" | "sent" | "credit" | "reject"; value: string };

const DONE: Record<Decision["action"], string> = {
  start: "Marked as being paid. The client can no longer cancel it.",
  sent: "Withdrawal completed.",
  credit: "Deposit credited.",
  reject: "Rejected. The client sees your reason.",
};

export function FinanceDesk() {
  const qc = useQueryClient();
  const q = useQuery({
    queryKey: ["broker-wallet", "desk"],
    queryFn: brokerWalletApi.desk,
    retry: 1,
    refetchInterval: 20_000,
  });
  const decide = useMutation({
    mutationFn: ({ row, action, value }: Decision) => {
      const id = str(row.id);
      if (str(row.kind) === "deposit")
        return action === "credit"
          ? brokerWalletApi.decideDeposit(id, { action, amount: value })
          : brokerWalletApi.decideDeposit(id, { action: "reject", note: value });
      if (action === "sent") return brokerWalletApi.decideWithdrawal(id, { action, txid: value });
      if (action === "reject") return brokerWalletApi.decideWithdrawal(id, { action, note: value });
      return brokerWalletApi.decideWithdrawal(id, { action: "start" });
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
  const recent = asList(data.recent).map(asRecord);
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
                <Decide
                  row={r}
                  busy={decide.isPending}
                  onDecide={(action, value) => decide.mutate({ row: r, action, value })}
                />
              </RequestRow>
            ))}
          </ul>
        )}
      </Card>

      <Card className="overflow-hidden">
        <CardHeader>
          <CardTitle>Recent</CardTitle>
        </CardHeader>
        {recent.length === 0 ? (
          <CardContent className="py-10 text-center text-sm text-[var(--fg-muted)]">Nothing yet.</CardContent>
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

function Decide({
  row,
  busy,
  onDecide,
}: {
  row: Row;
  busy: boolean;
  onDecide: (action: Decision["action"], value: string) => void;
}) {
  const [form, setForm] = useState<"" | "main" | "reject">("");
  const [value, setValue] = useState("");
  const deposit = str(row.kind) === "deposit";
  const paying = str(row.status) === "processing";
  const open = (next: "main" | "reject") => {
    setValue("");
    setForm(next);
  };
  const main = deposit ? "credit" : "sent";
  const label =
    form === "reject" ? "Reason the client will see" : deposit ? "Amount to credit in USD" : "Transaction ID";

  return (
    <div className="w-full space-y-3">
      {deposit ? (
        <p className="text-xs text-[var(--fg-muted)]">
          Requested {str(row.pay_amount, "") || "—"} {str(row.symbol)}, received {str(row.paid_amount, "") || "—"}.
          Provider payment {str(row.provider_payment_id, "") || "—"}. Check it in your provider account before you
          credit it.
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
          className="flex flex-wrap justify-end gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            onDecide(form === "reject" ? "reject" : main, value.trim());
          }}
        >
          <Input
            autoFocus
            required
            minLength={form === "reject" ? 3 : undefined}
            maxLength={form === "reject" ? 300 : 160}
            inputMode={form === "main" && deposit ? "decimal" : undefined}
            value={value}
            onChange={(e) => setValue(e.target.value)}
            placeholder={label}
            aria-label={label}
            className="h-11 min-w-0 basis-full sm:h-9 sm:flex-1 sm:basis-auto"
          />
          <Button type="button" size="sm" variant="ghost" onClick={() => setForm("")}>
            Back
          </Button>
          <Button type="submit" size="sm" variant={form === "reject" ? "danger" : "default"} disabled={busy}>
            {form === "reject" ? "Reject" : deposit ? "Credit client" : "Mark as sent"}
          </Button>
        </form>
      ) : (
        <div className="flex flex-wrap justify-end gap-2">
          <Button size="sm" variant="outline" disabled={busy} onClick={() => open("reject")}>
            Reject
          </Button>
          {deposit || paying ? (
            <Button size="sm" disabled={busy} onClick={() => open("main")}>
              {deposit ? "Credit an amount" : "I have sent it"}
            </Button>
          ) : (
            <Button size="sm" disabled={busy} onClick={() => onDecide("start", "")}>
              Approve and pay
            </Button>
          )}
        </div>
      )}
    </div>
  );
}
