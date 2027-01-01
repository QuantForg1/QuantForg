"use client";

import Link from "next/link";
import { useRef, type ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { CopyButton } from "@/components/wallet/wallet-parts";
import { brokerWalletApi } from "@/lib/api/endpoints";
import { cn } from "@/lib/utils";

export const WALLET_KEY = ["broker-wallet"];

export function useWallet() {
  return useQuery({ queryKey: WALLET_KEY, queryFn: brokerWalletApi.get, retry: 1, refetchInterval: 30_000 });
}

/** Title and a way back, the same on every step of a deposit or withdrawal. */
export function StepHeader({
  title,
  back,
  children,
}: {
  title: string;
  back: string | (() => void);
  children?: ReactNode;
}) {
  const icon = <ArrowLeft className="h-5 w-5" aria-hidden />;
  return (
    <header className="relative mb-6 px-12 text-center sm:mb-8">
      {typeof back === "string" ? (
        <Button asChild variant="ghost" size="icon" className="absolute left-0 top-0">
          <Link href={back} aria-label="Back">
            {icon}
          </Link>
        </Button>
      ) : (
        <Button
          type="button"
          variant="ghost"
          size="icon"
          className="absolute left-0 top-0"
          aria-label="Back"
          onClick={back}
        >
          {icon}
        </Button>
      )}
      <h1 className="text-balance text-2xl font-bold tracking-tight sm:text-4xl">{title}</h1>
      {children ? (
        <p className="mx-auto mt-2 max-w-xl text-pretty text-sm text-[var(--fg)]/80 sm:text-base">{children}</p>
      ) : null}
    </header>
  );
}

export function Empty({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="px-6 py-12 text-center">
      <p className="font-medium">{title}</p>
      <p className="mx-auto mt-1 max-w-xs text-sm text-[var(--fg-muted)]">{children}</p>
    </div>
  );
}

export function AmountField({
  id,
  value,
  help,
  issue,
  onChange,
  children,
}: {
  id: string;
  value: string;
  help: string;
  issue: string;
  onChange: (v: string) => void;
  children?: ReactNode;
}) {
  return (
    <div>
      <Label htmlFor={id}>Amount in US dollars</Label>
      <div className="relative mt-2">
        <span aria-hidden className="absolute left-4 top-1/2 -translate-y-1/2 text-xl text-[var(--fg-muted)]">
          $
        </span>
        <Input
          id={id}
          inputMode="decimal"
          autoComplete="off"
          placeholder="0.00"
          className="h-14 pl-9 text-2xl font-semibold tabular-nums sm:h-14"
          value={value}
          aria-invalid={Boolean(issue)}
          aria-describedby={`${id}-help`}
          onChange={(e) => onChange(e.target.value)}
        />
      </div>
      <p
        id={`${id}-help`}
        role={issue ? "alert" : undefined}
        className={cn("mt-2 text-xs", issue ? "text-[var(--danger)]" : "text-[var(--fg-muted)]")}
      >
        {issue || help}
      </p>
      {children}
    </div>
  );
}

/** Same key while the same request is retried, so it can never count twice. */
export function useRequestKey() {
  const key = useRef("");
  return {
    get: () => (key.current ||= crypto.randomUUID()),
    reset: () => {
      key.current = "";
    },
  };
}

export function PayLine({ label, copy, children }: { label: string; copy?: string; children: ReactNode }) {
  return (
    <div className="flex items-center gap-3 px-3 py-3">
      <div className="min-w-0 flex-1">
        <dt className="text-xs text-[var(--fg-muted)]">{label}</dt>
        <dd className="mt-0.5 text-sm">{children}</dd>
      </div>
      {copy ? <CopyButton value={copy} label={label.toLowerCase()} /> : null}
    </div>
  );
}
