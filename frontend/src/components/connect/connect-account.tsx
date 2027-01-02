"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import { useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Check } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { connectApi, isConnected } from "@/lib/connect/api";
import { brokerReturn, connectHref, type BrokerReturnKey } from "@/lib/connect/broker-return";

/**
 * QuantForg has one way to connect MT5: the Broker page. Every page that needs
 * an account sends people there, and the connected account then shows up here.
 */
export function ConnectAccountCard({
  from,
  title,
  children,
}: {
  from: BrokerReturnKey;
  title: string;
  children: ReactNode;
}) {
  return (
    <Card>
      <CardContent className="flex flex-col gap-4 p-5 sm:flex-row sm:items-center sm:justify-between sm:p-6">
        <div className="min-w-0">
          <h2 className="text-base font-semibold text-[var(--fg)]">{title}</h2>
          <p className="mt-1 max-w-xl text-sm leading-6 text-[var(--fg-muted)]">{children}</p>
          <p className="mt-2 max-w-xl text-xs leading-5 text-[var(--fg-muted)]">
            You connect once and every QuantForg page uses it. A demo account also starts your free robot trial; you can
            pause the robot at any time.
          </p>
        </div>
        <Button asChild className="shrink-0 self-start sm:self-auto">
          <Link href={connectHref(from)}>
            Connect MT5 account
            <ArrowRight className="h-4 w-4" aria-hidden />
          </Link>
        </Button>
      </CardContent>
    </Card>
  );
}

/** On the Broker page: the way back to where the person came from. */
export function BrokerReturnBar() {
  const back = brokerReturn(useSearchParams().get("from"));
  const q = useQuery({
    queryKey: ["connect", "accounts"],
    queryFn: connectApi.accounts,
    enabled: back !== null,
    refetchInterval: (query) => ((query.state.data?.accounts ?? []).some(isConnected) ? false : 6_000),
  });
  if (!back) return null;
  const ready = (q.data?.accounts ?? []).some(isConnected);
  return (
    <div
      role="status"
      className="mx-auto mb-4 flex w-full max-w-2xl flex-wrap items-center gap-3 rounded-xl border border-[var(--border)] bg-[var(--surface)] px-4 py-3 text-sm"
    >
      {ready ? <Check className="h-4 w-4 shrink-0 text-[var(--success)]" aria-hidden /> : null}
      <p className="min-w-0 flex-1 text-[var(--fg)]">
        {ready ? "Your MT5 account is connected." : `Connect your MT5 account to use ${back.label}.`}
      </p>
      <Button asChild size="sm" variant={ready ? "default" : "ghost"}>
        <Link href={back.href}>{ready ? `Open ${back.label}` : "Back"}</Link>
      </Button>
    </div>
  );
}
