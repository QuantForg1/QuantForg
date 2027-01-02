"use client";

import Link from "next/link";
import { ArrowDownLeft, ArrowUpRight, BadgeCheck, ShieldCheck } from "lucide-react";
import { DeskError, DeskSkeleton } from "@/components/desk/primitives";
import { useIdentity } from "@/components/identity/use-identity";
import { Button } from "@/components/ui/button";
import { verifyText } from "@/components/wallet/wallet-gate";
import { useWallet } from "@/components/wallet/wallet-flow";
import { problem } from "@/components/wallet/wallet-parts";
import { asRecord, num, str } from "@/lib/desk";
import { money } from "@/lib/wallet/wallet-form";

/** The balance, and the two things to do with it. */
export function WalletPanel() {
  const q = useWallet();
  const who = useIdentity();
  if (q.isLoading || who.isLoading) return <DeskSkeleton rows={3} />;
  if (q.isError) return <DeskError message={problem(q.error)} onRetry={() => void q.refetch()} />;
  if (who.isError) return <DeskError message={problem(who.error)} onRetry={() => void who.refetch()} />;
  const data = asRecord(q.data);
  const identity = asRecord(who.data);
  const verified = identity.verified === true;
  const held = num(data.held, 0);
  const verify = verifyText(identity);
  const licence = asRecord(data.licence);
  return (
    <section
      aria-labelledby="wallet-title"
      className="overflow-hidden rounded-2xl border border-[var(--border)] bg-[var(--surface)]"
    >
      <div className="flex flex-col gap-5 p-5 sm:flex-row sm:items-end sm:justify-between sm:p-7">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <h2 id="wallet-title" className="!text-sm !font-medium text-[var(--fg-muted)]">
              Wallet balance
            </h2>
            {verified ? (
              <span className="inline-flex items-center gap-1 text-xs font-medium text-[var(--success)]">
                <BadgeCheck className="h-4 w-4" aria-hidden />
                Verified
              </span>
            ) : null}
          </div>
          <p className="mt-1.5 text-4xl font-semibold leading-none tracking-tight tabular-nums sm:text-5xl">
            {money(data.balance)}
          </p>
          {held > 0 ? (
            <p className="mt-2.5 text-sm tabular-nums text-[var(--fg-muted)]">
              {money(data.available)} available, {money(held)} being withdrawn
            </p>
          ) : null}
        </div>
        {verified ? (
          <div className="flex shrink-0 gap-2">
            <Button asChild className="rounded-lg">
              <Link href="/funds/deposit">
                <ArrowDownLeft className="h-4 w-4" aria-hidden />
                Deposit
              </Link>
            </Button>
            <Button asChild variant="secondary" className="rounded-lg">
              <Link href="/funds/withdraw">
                <ArrowUpRight className="h-4 w-4" aria-hidden />
                Withdraw
              </Link>
            </Button>
          </div>
        ) : null}
      </div>
      {verified ? null : (
        <div className="flex flex-col gap-4 border-t border-[var(--border)] bg-[var(--accent-soft)] p-5 sm:flex-row sm:items-center sm:px-7">
          <ShieldCheck className="hidden h-6 w-6 shrink-0 text-[var(--accent)] sm:block" aria-hidden />
          <div className="min-w-0 flex-1">
            <h3 className="text-sm font-semibold">{verify.title}</h3>
            <p className="mt-0.5 text-sm leading-relaxed text-[var(--fg)]/80">
              {verify.text}
              {data.can_deposit === true ? "" : " Deposits are not open yet."}
            </p>
          </div>
          {verify.action ? (
            <Button asChild className="self-start rounded-lg sm:self-auto">
              <Link href="/verification">{verify.action}</Link>
            </Button>
          ) : null}
        </div>
      )}
      {str(licence.licence_number, "") ? (
        <p className="border-t border-[var(--border)] px-5 py-3 text-xs leading-relaxed text-[var(--fg-muted)] sm:px-7">
          {str(licence.licensed_entity)} is licensed by {str(licence.regulator)}, licence {str(licence.licence_number)}.{" "}
          <a className="underline underline-offset-2" href={str(licence.register_url)} target="_blank" rel="noreferrer">
            Check the register
          </a>
        </p>
      ) : null}
    </section>
  );
}
