"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Eye, EyeOff } from "lucide-react";
import { ACCOUNTS_KEY } from "@/components/accounts/accounts-home";
import { GetMt5 } from "@/components/accounts/get-mt5";
import { DeskError, DeskSkeleton } from "@/components/desk/primitives";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { PayLine, StepHeader } from "@/components/wallet/wallet-flow";
import { CopyButton, problem } from "@/components/wallet/wallet-parts";
import { tradingAccountsApi } from "@/lib/api/endpoints";
import { asRecord, num, str } from "@/lib/desk";
import { money } from "@/lib/wallet/wallet-form";

export function AccountDetails() {
  const id = String(useParams<{ id: string }>()?.id ?? "");
  const q = useQuery({
    queryKey: [...ACCOUNTS_KEY, id],
    queryFn: () => tradingAccountsApi.one(id),
    retry: 1,
    // Passwords do not stay in memory after the page is closed.
    gcTime: 0,
  });
  if (q.isLoading) return <DeskSkeleton rows={6} />;
  if (q.isError) return <DeskError message={problem(q.error)} onRetry={() => void q.refetch()} />;
  const a = asRecord(q.data);
  return (
    <div className="mx-auto w-full max-w-xl">
      <StepHeader title="Your demo account" back="/funds">
        Use these details to log in to MetaTrader 5.
      </StepHeader>
      <Card className="p-2 sm:p-4">
        <div className="flex items-center justify-between gap-3 px-3 py-3">
          <p className="text-sm text-[var(--fg-muted)]">
            {money(a.start_balance)} virtual money · 1:{num(a.leverage, 0)}
          </p>
          <Badge tone="neutral">Demo</Badge>
        </div>
        <dl className="divide-y divide-[var(--border)] border-t border-[var(--border)]">
          <PayLine label="Login" copy={str(a.login)}>
            <span className="text-lg font-semibold tabular-nums">{str(a.login)}</span>
          </PayLine>
          <Secret label="Password" value={str(a.password, "")} />
          <PayLine label="Server" copy={str(a.server)}>
            <span className="break-all font-semibold">{str(a.server)}</span>
          </PayLine>
          {str(a.investor_password, "") ? (
            <Secret label="Investor password (view only)" value={str(a.investor_password)} />
          ) : null}
          <PayLine label="Broker company">{str(a.company)}</PayLine>
        </dl>
      </Card>

      <Button asChild className="mt-5 h-14 w-full rounded-xl text-base font-semibold sm:h-14">
        <Link href="/broker">
          Connect it to the robot
          <ArrowRight className="h-5 w-5" aria-hidden />
        </Link>
      </Button>

      <Card className="mt-5 p-5 sm:p-6">
        <h2 className="text-base font-semibold">Open it in MT5</h2>
        <ol className="mt-3 list-decimal space-y-2 pl-5 text-sm leading-relaxed text-[var(--fg-muted)]">
          <li>
            Get the MetaTrader 5 app. <GetMt5 />
          </li>
          <li>Open the accounts page, add an account, and search for the server above.</li>
          <li>Log in to an existing account with the login and password.</li>
        </ol>
      </Card>
    </div>
  );
}

function Secret({ label, value }: { label: string; value: string }) {
  const [shown, setShown] = useState(false);
  const Icon = shown ? EyeOff : Eye;
  return (
    <div className="flex items-center gap-2 px-3 py-3">
      <div className="min-w-0 flex-1">
        <dt className="text-xs text-[var(--fg-muted)]">{label}</dt>
        <dd className="mt-0.5 break-all font-mono text-sm font-semibold">{shown ? value : "••••••••"}</dd>
      </div>
      <Button
        type="button"
        variant="ghost"
        size="icon"
        aria-label={`${shown ? "Hide" : "Show"} ${label.toLowerCase()}`}
        onClick={() => setShown(!shown)}
      >
        <Icon className="h-5 w-5" aria-hidden />
      </Button>
      <CopyButton value={value} label={label.toLowerCase()} />
    </div>
  );
}
