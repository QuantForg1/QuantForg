"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ChevronRight, Link2, Plus } from "lucide-react";
import { DeskError, DeskSkeleton } from "@/components/desk/primitives";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Mt5BrandMark } from "@/components/broker/broker-logo";
import { WalletSection } from "@/components/wallet/client-wallet";
import { problem } from "@/components/wallet/wallet-parts";
import { tradingAccountsApi } from "@/lib/api/endpoints";
import { asList, asRecord, num, str } from "@/lib/desk";
import { money } from "@/lib/wallet/wallet-form";

export const ACCOUNTS_KEY = ["trading-accounts"];

export function useTradingAccounts() {
  return useQuery({ queryKey: ACCOUNTS_KEY, queryFn: tradingAccountsApi.get, retry: 1 });
}

export function AccountsHome() {
  return (
    <div className="mx-auto w-full max-w-3xl space-y-8">
      <section aria-labelledby="accounts-title">
        <h1 id="accounts-title" className="text-2xl font-bold tracking-tight sm:text-4xl">
          Trading accounts
        </h1>
        <p className="mt-2 text-sm text-[var(--fg)]/80 sm:text-base">
          Open a MetaTrader 5 account, practise or trade for real, and let the robot trade it.
        </p>
        <div className="mt-5 grid gap-3 sm:grid-cols-2">
          <Button asChild className="h-12 rounded-xl text-base sm:h-12">
            <Link href="/funds/open">
              <Plus className="h-5 w-5" aria-hidden />
              Open an account
            </Link>
          </Button>
          <Button asChild variant="secondary" className="h-12 rounded-xl text-base sm:h-12">
            <Link href="/broker">
              <Link2 className="h-5 w-5" aria-hidden />
              Connect one I have
            </Link>
          </Button>
        </div>
        <AccountList />
      </section>
      <section aria-labelledby="wallet-section" className="border-t border-[var(--border)] pt-8">
        <h2 id="wallet-section" className="mb-4 text-xl font-semibold tracking-tight">
          Wallet
        </h2>
        <WalletSection />
      </section>
    </div>
  );
}

function AccountList() {
  const q = useTradingAccounts();
  if (q.isLoading) return <DeskSkeleton rows={2} />;
  if (q.isError) return <DeskError message={problem(q.error)} onRetry={() => void q.refetch()} />;
  const rows = asList(asRecord(q.data).accounts).map(asRecord);
  if (rows.length === 0) return null;
  return (
    <Card className="mt-5 overflow-hidden">
      <ul className="divide-y divide-[var(--border)]">
        {rows.map((a) => (
          <li key={str(a.id)}>
            <Link
              href={`/funds/accounts/${str(a.id)}`}
              className="flex items-center gap-4 px-4 py-4 transition-colors hover:bg-[var(--surface-2)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-[var(--ring)] sm:px-6"
            >
              <Mt5BrandMark size={40} />
              <span className="min-w-0 flex-1">
                <span className="flex items-center gap-2">
                  <span className="font-semibold tabular-nums">{str(a.login)}</span>
                  <Badge tone="neutral">Demo</Badge>
                </span>
                <span className="mt-0.5 block truncate text-xs text-[var(--fg-muted)]">
                  {str(a.server)} · started with {money(a.start_balance)} · 1:{num(a.leverage, 0)}
                </span>
              </span>
              <ChevronRight className="h-5 w-5 shrink-0 text-[var(--fg-muted)]" aria-hidden />
            </Link>
          </li>
        ))}
      </ul>
    </Card>
  );
}
