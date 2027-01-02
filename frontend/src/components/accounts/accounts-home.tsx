"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronRight, Plus } from "lucide-react";
import { BrokerLogo, Mt5BrandMark } from "@/components/broker/broker-logo";
import { DeskError, DeskSkeleton } from "@/components/desk/primitives";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { RecentHistory } from "@/components/wallet/history";
import { WalletPanel } from "@/components/wallet/wallet-panel";
import { problem, type Row } from "@/components/wallet/wallet-parts";
import { brokersApi, tradingAccountsApi } from "@/lib/api/endpoints";
import { matchBrokerByServer } from "@/lib/broker/mt5-broker-catalog";
import { asList, asRecord, num, str } from "@/lib/desk";
import { money } from "@/lib/wallet/wallet-form";

export const ACCOUNTS_KEY = ["trading-accounts"];

export function useTradingAccounts() {
  return useQuery({ queryKey: ACCOUNTS_KEY, queryFn: tradingAccountsApi.get, retry: 1 });
}

export function AccountsHome() {
  return (
    <div className="mx-auto w-full max-w-3xl space-y-7 sm:space-y-9">
      <h1 className="text-xl font-semibold tracking-tight sm:text-3xl">Accounts & wallet</h1>
      <WalletPanel />
      <TradingAccounts />
      <RecentHistory />
    </div>
  );
}

function TradingAccounts() {
  const opened = useTradingAccounts();
  const linked = useQuery({ queryKey: ["broker-accounts"], queryFn: brokersApi.accounts, staleTime: 15_000, retry: 1 });
  const connected = asList(linked.data)
    .map(asRecord)
    .filter((a) => ["active", "pending"].includes(str(a.status)));
  const logins = new Set(connected.map((a) => str(a.external_account_id)));
  // An account opened here and then connected is one account, shown once.
  const mine = asList(asRecord(opened.data).accounts)
    .map(asRecord)
    .filter((a) => !logins.has(str(a.login)));
  return (
    <section aria-labelledby="accounts-title">
      <div className="mb-3 flex items-center justify-between gap-3">
        <h2 id="accounts-title" className="text-base font-semibold">
          Trading accounts
        </h2>
        <Button asChild size="sm" variant="secondary" className="rounded-lg">
          <Link href="/funds/open">
            <Plus className="h-4 w-4" aria-hidden />
            Open account
          </Link>
        </Button>
      </div>
      {opened.isLoading || linked.isLoading ? (
        <DeskSkeleton rows={2} />
      ) : opened.isError || linked.isError ? (
        <DeskError
          message={problem(opened.error ?? linked.error)}
          onRetry={() => {
            void opened.refetch();
            void linked.refetch();
          }}
        />
      ) : (
        <Card className="overflow-hidden">
          {connected.length + mine.length === 0 ? (
            <p className="px-5 py-6 text-center text-sm text-[var(--fg-muted)]">
              No trading account yet. Open a demo or a real one.
            </p>
          ) : (
            <ul className="divide-y divide-[var(--border)]">
              {connected.map((a) => (
                <ConnectedRow key={str(a.id)} a={a} />
              ))}
              {mine.map((a) => (
                <AccountRow
                  key={str(a.id)}
                  href={`/funds/accounts/${str(a.id)}`}
                  logo={<Mt5BrandMark size={36} />}
                  name={str(a.login)}
                  detail={`${str(a.server)} · from ${money(a.start_balance)} · 1:${num(a.leverage, 0)}`}
                  demo
                  state="Not connected"
                />
              ))}
            </ul>
          )}
          <Link
            href="/broker"
            className="flex min-h-11 items-center justify-center border-t border-[var(--border)] px-5 text-sm font-medium text-[var(--accent)] transition-colors hover:bg-[var(--surface-2)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-[var(--ring)]"
          >
            Connect an account you already have
          </Link>
        </Card>
      )}
    </section>
  );
}

function ConnectedRow({ a }: { a: Row }) {
  const broker = matchBrokerByServer(str(a.server, ""));
  const login = str(a.external_account_id, "");
  return (
    <AccountRow
      href="/broker"
      logo={broker ? <BrokerLogo src={broker.logoSrc} name={broker.name} size={36} /> : <Mt5BrandMark size={36} />}
      name={broker?.name ?? str(a.label, "MT5 account")}
      detail={`••••${login.slice(-4)} · ${str(a.server, "")}`}
      demo={str(a.environment).toLowerCase() === "demo"}
      state={str(a.status) === "active" ? "Connected" : "Connecting"}
      good={str(a.status) === "active"}
    />
  );
}

function AccountRow({
  href,
  logo,
  name,
  detail,
  demo,
  state,
  good = false,
}: {
  href: string;
  logo: ReactNode;
  name: string;
  detail: string;
  demo: boolean;
  state: string;
  good?: boolean;
}) {
  return (
    <li>
      <Link
        href={href}
        className="flex items-center gap-3 px-4 py-3.5 transition-colors hover:bg-[var(--surface-2)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-[var(--ring)] sm:px-5"
      >
        {logo}
        <span className="min-w-0 flex-1">
          <span className="flex items-center gap-2">
            <span className="truncate text-sm font-semibold tabular-nums">{name}</span>
            <Badge tone={demo ? "neutral" : "accent"}>{demo ? "Demo" : "Real"}</Badge>
          </span>
          <span className="mt-0.5 block truncate text-xs text-[var(--fg-muted)]">{detail}</span>
        </span>
        <span className={good ? "text-xs text-[var(--success)]" : "text-xs text-[var(--fg-muted)]"}>{state}</span>
        <ChevronRight className="h-4 w-4 shrink-0 text-[var(--fg-muted)]" aria-hidden />
      </Link>
    </li>
  );
}
