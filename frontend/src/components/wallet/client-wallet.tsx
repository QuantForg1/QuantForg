"use client";

import Link from "next/link";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowDownLeft, ArrowUpRight } from "lucide-react";
import { toast } from "sonner";
import { DeskError, DeskSkeleton } from "@/components/desk/primitives";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useIdentity } from "@/components/identity/use-identity";
import { VerifyFirst } from "@/components/wallet/wallet-gate";
import { Empty, useWallet, WALLET_KEY } from "@/components/wallet/wallet-flow";
import { problem, RequestRow } from "@/components/wallet/wallet-parts";
import { brokerWalletApi } from "@/lib/api/endpoints";
import { asList, asRecord, num, str } from "@/lib/desk";
import { money } from "@/lib/wallet/wallet-form";

export function ClientWallet() {
  const qc = useQueryClient();
  const q = useWallet();
  const who = useIdentity();
  const cancel = useMutation({
    mutationFn: (id: string) => brokerWalletApi.cancel(id),
    onSuccess: () => toast.success("Withdrawal cancelled. The money is available again."),
    onError: (e) => toast.error(problem(e)),
    onSettled: () => void qc.invalidateQueries({ queryKey: WALLET_KEY }),
  });

  if (q.isLoading || who.isLoading) return <DeskSkeleton rows={5} />;
  if (q.isError) return <DeskError message={problem(q.error)} onRetry={() => void q.refetch()} />;
  if (who.isError) return <DeskError message={problem(who.error)} onRetry={() => void who.refetch()} />;
  const data = asRecord(q.data);
  const identity = asRecord(who.data);
  const verified = identity.verified === true;
  const rows = asList(data.requests).map(asRecord);
  const held = num(data.held, 0);

  return (
    <div className="mx-auto w-full max-w-3xl space-y-6">
      {verified ? null : <VerifyFirst identity={identity} depositsOpen={data.can_deposit === true} />}
      {verified || num(data.balance, 0) > 0 ? (
        <section aria-labelledby="wallet-title" className="pt-2 text-center sm:pt-6">
          <h2 id="wallet-title" className="!text-sm !font-medium text-[var(--fg-muted)]">
            Wallet balance
          </h2>
          <p className="mt-2 text-[clamp(2.75rem,13vw,4.5rem)] font-semibold leading-none tracking-tight tabular-nums">
            {money(data.balance)}
          </p>
          <p className="mt-3 text-sm tabular-nums text-[var(--fg-muted)]">
            {money(data.available)} available
            {held > 0 ? ` · ${money(held)} in withdrawals` : ""}
          </p>
          {verified ? (
            <div className="mx-auto mt-6 grid max-w-md grid-cols-2 gap-3">
              <Button asChild className="h-12 rounded-xl text-base sm:h-12">
                <Link href="/funds/deposit">
                  <ArrowDownLeft className="h-5 w-5" aria-hidden />
                  Deposit
                </Link>
              </Button>
              <Button asChild variant="secondary" className="h-12 rounded-xl text-base sm:h-12">
                <Link href="/funds/withdraw">
                  <ArrowUpRight className="h-5 w-5" aria-hidden />
                  Withdraw
                </Link>
              </Button>
            </div>
          ) : null}
        </section>
      ) : null}

      {verified || rows.length > 0 ? (
        <Card className="min-w-0 overflow-hidden">
          <h2 className="border-b border-[var(--border)] px-4 py-4 text-base font-semibold sm:px-6">Activity</h2>
          {rows.length === 0 ? (
            <Empty title="Nothing here yet">Your deposits and withdrawals will be listed here.</Empty>
          ) : (
            <ul className="divide-y divide-[var(--border)]">
              {rows.map((r) => {
                const id = str(r.id);
                const state = str(r.status);
                return (
                  <RequestRow key={id} row={r}>
                    {state === "waiting" && str(r.address, "") ? (
                      <Button asChild size="sm" variant="secondary">
                        <Link href={`/funds/deposit?payment=${id}`}>View payment</Link>
                      </Button>
                    ) : state === "pending" ? (
                      <Button size="sm" variant="outline" disabled={cancel.isPending} onClick={() => cancel.mutate(id)}>
                        Cancel
                      </Button>
                    ) : null}
                  </RequestRow>
                );
              })}
            </ul>
          )}
        </Card>
      ) : null}
      <Licence row={data.licence} />
    </div>
  );
}

function Licence({ row }: { row: unknown }) {
  const l = asRecord(row);
  if (!str(l.licence_number, "")) return null;
  return (
    <p className="text-xs leading-relaxed text-[var(--fg-muted)]">
      {str(l.licensed_entity)} is licensed by {str(l.regulator)}, licence {str(l.licence_number)}.{" "}
      <a className="underline underline-offset-2" href={str(l.register_url)} target="_blank" rel="noreferrer">
        Check the register
      </a>
    </p>
  );
}
