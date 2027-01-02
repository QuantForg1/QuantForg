"use client";

import { useEffect, useState, type ReactNode } from "react";
import { QRCodeSVG } from "qrcode.react";
import { ArrowRight, Loader2, TriangleAlert } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { PayLine } from "@/components/wallet/wallet-flow";
import { CoinMark, type Row } from "@/components/wallet/wallet-parts";
import { str } from "@/lib/desk";
import { cn } from "@/lib/utils";

/** Everything a payment looks like, shared by wallet deposits and plan payments. */

function Logo({ src, className }: { src: string; className?: string }) {
  // eslint-disable-next-line @next/next/no-img-element
  return <img src={`/pay/${src}.svg`} alt="" className={className} />;
}

const METHODS: { id: string; title: string; text: string; icon: ReactNode; marks: ReactNode }[] = [
  {
    id: "crypto",
    title: "Crypto",
    text: "Pay with BTC, USDT, ETH, SOL.",
    icon: <Logo src="btc" className="h-8 w-8 sm:h-11 sm:w-11" />,
    marks: ["btc", "usdt", "eth", "sol"].map((c) => <Logo key={c} src={c} className="h-5 w-5 sm:h-9 sm:w-9" />),
  },
  {
    id: "binance_pay",
    title: "Binance Pay",
    text: "Pay with your Binance account.",
    icon: <Logo src="binance" className="h-7 w-7 sm:h-9 sm:w-9" />,
    marks: (
      <span className="inline-flex items-center gap-1 whitespace-nowrap text-[11px] font-bold text-[#f0b90b] sm:gap-1.5 sm:text-base">
        <Logo src="binance" className="h-3.5 w-3.5 sm:h-6 sm:w-6" />
        Binance <span className="text-white">Pay</span>
      </span>
    ),
  },
];

function Soon({ className }: { className: string }) {
  return (
    <span className={cn("rounded-full bg-white/10 px-2.5 py-0.5 text-[11px] font-semibold text-white/80", className)}>
      Not available yet
    </span>
  );
}

/** The choice of Crypto or Binance Pay. A method that is not ready cannot be picked. */
export function PaymentMethods({
  ready,
  picked,
  onPick,
}: {
  ready: Set<string>;
  picked: string;
  onPick: (id: string) => void;
}) {
  return (
    <fieldset>
      <legend className="sr-only">Payment method</legend>
      <div className="grid gap-3">
        {METHODS.map((m) => {
          const can = ready.has(m.id);
          const on = can && picked === m.id;
          return (
            <label
              key={m.id}
              className={cn(
                "grid grid-cols-[auto_auto_minmax(0,1fr)] items-center gap-x-3 rounded-2xl border px-4 py-4 transition-[border-color,box-shadow,background-color] duration-200 focus-within:ring-2 focus-within:ring-[var(--ring)] sm:grid-cols-[auto_auto_minmax(0,1fr)_auto] sm:gap-x-7 sm:rounded-[1.75rem] sm:px-8 sm:py-4",
                on
                  ? "border-[var(--accent)] bg-[#06305f]/80 shadow-[0_0_0_1px_var(--accent),0_0_22px_var(--accent-glow)]"
                  : "border-[#4f9fc4]/45 bg-[#061f3e]/80",
                can ? "cursor-pointer hover:border-[var(--accent)]" : "cursor-not-allowed",
              )}
            >
              <input
                type="radio"
                name="method"
                className="sr-only"
                disabled={!can}
                checked={on}
                onChange={() => onPick(m.id)}
              />
              <span
                aria-hidden
                className={cn(
                  "h-5 w-5 rounded-full sm:h-8 sm:w-8",
                  on
                    ? "border-[6px] border-[var(--accent)] sm:border-[9px]"
                    : "border-2 border-white/70 sm:border-[3px]",
                  can ? "" : "opacity-50",
                )}
              />
              <span className="grid h-12 w-12 place-items-center rounded-xl bg-[#0f4470]/70 sm:h-16 sm:w-16 sm:rounded-2xl">
                {m.icon}
              </span>
              <span className="min-w-0 sm:border-l sm:border-white/40 sm:py-2 sm:pl-7">
                <span className="flex items-center justify-between gap-2 sm:justify-start sm:gap-3">
                  <span className="text-base font-bold leading-tight tracking-tight sm:text-2xl">{m.title}</span>
                  {can ? null : <Soon className="hidden sm:inline" />}
                  <span aria-hidden className="flex shrink-0 items-center gap-1 sm:hidden">
                    {m.marks}
                  </span>
                </span>
                <span className="mt-1 block text-[13px] leading-snug text-white/80 sm:text-base">{m.text}</span>
                {can ? null : <Soon className="mt-2 inline-block sm:hidden" />}
              </span>
              <span aria-hidden className="hidden items-center gap-2.5 sm:flex">
                {m.marks}
              </span>
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}

export function ContinueToPay({ disabled, busy = false }: { disabled: boolean; busy?: boolean }) {
  return (
    <Button
      type="submit"
      className="mt-6 h-12 w-full rounded-xl text-base font-semibold sm:mt-8 sm:h-12"
      disabled={disabled || busy}
    >
      {busy ? "Opening payment" : "Continue to Pay"}
      {busy ? (
        <Loader2 className="h-5 w-5 animate-spin" aria-hidden />
      ) : (
        <ArrowRight className="h-5 w-5 sm:h-6 sm:w-6" aria-hidden />
      )}
    </Button>
  );
}

const option = (on: boolean) =>
  cn(
    "cursor-pointer rounded-xl border text-center transition-colors focus-within:ring-2 focus-within:ring-[var(--ring)]",
    on
      ? "border-[var(--accent)] bg-[var(--accent-soft)]"
      : "border-[var(--border)] hover:border-[var(--border-strong)]",
  );

export const DEFAULT_COIN = "usdttrc20";

/** Coin first, then its network when there is more than one. */
export function CoinPicker({ coins, value, onPick }: { coins: Row[]; value: string; onPick: (id: string) => void }) {
  const symbols = [...new Set(coins.map((c) => str(c.symbol)))];
  const symbol = str(coins.find((c) => str(c.id) === value)?.symbol);
  const networks = coins.filter((c) => str(c.symbol) === symbol);
  return (
    <>
      <fieldset>
        <legend className="mb-2 text-sm font-medium">Coin</legend>
        <div className="grid grid-cols-4 gap-2">
          {symbols.map((s) => (
            <label key={s} className={cn(option(s === symbol), "flex flex-col items-center gap-2 px-1 py-3")}>
              <input
                type="radio"
                name="coin"
                className="sr-only"
                checked={s === symbol}
                onChange={() => onPick(s === "USDT" ? DEFAULT_COIN : str(coins.find((c) => str(c.symbol) === s)?.id))}
              />
              <CoinMark symbol={s} />
              <span className="text-sm font-semibold">{s}</span>
            </label>
          ))}
        </div>
      </fieldset>
      {networks.length > 1 ? (
        <fieldset>
          <legend className="mb-2 text-sm font-medium">Network</legend>
          <div className="grid gap-2 sm:grid-cols-3">
            {networks.map((n) => (
              <label
                key={str(n.id)}
                className={cn(
                  option(str(n.id) === value),
                  "grid min-h-11 place-items-center px-2 py-2 text-xs font-medium",
                )}
              >
                <input
                  type="radio"
                  name="network"
                  className="sr-only"
                  checked={str(n.id) === value}
                  onChange={() => onPick(str(n.id))}
                />
                {str(n.network)}
              </label>
            ))}
          </div>
        </fieldset>
      ) : null}
    </>
  );
}

export function useTimeLeft(until: string): string {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const t = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(t);
  }, []);
  const left = Math.floor((new Date(until).getTime() - now) / 1000);
  if (!Number.isFinite(left) || left <= 0) return "";
  return `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`;
}

/** Address, QR code and progress of a coin payment. */
export function CoinPaymentCard({
  row,
  step,
  doneLabel,
  note,
}: {
  row: Row;
  step: 0 | 1 | 2;
  doneLabel: string;
  note: string;
}) {
  const symbol = str(row.symbol);
  const address = str(row.address, "");
  const extra = str(row.extra_id, "");
  return (
    <Card className="p-5 sm:p-8">
      <div className="mx-auto w-fit rounded-2xl bg-white p-4">
        <QRCodeSVG value={address} size={184} level="M" title={`${symbol} address`} />
      </div>

      <dl className="mt-5 divide-y divide-[var(--border)] rounded-[var(--radius-sm)] border border-[var(--border)]">
        <PayLine label="Exact amount" copy={str(row.pay_amount)}>
          <span className="text-lg font-semibold tabular-nums">
            {str(row.pay_amount)} {symbol}
          </span>
        </PayLine>
        <PayLine label="Address" copy={address}>
          <span className="break-all font-mono text-[13px] leading-snug">{address}</span>
        </PayLine>
        {extra ? (
          <PayLine label="Memo (required)" copy={extra}>
            <span className="break-all font-mono text-[13px]">{extra}</span>
          </PayLine>
        ) : null}
        <PayLine label="Network">{str(row.network)}</PayLine>
      </dl>

      <p className="mt-4 flex gap-2 rounded-[var(--radius-sm)] bg-[var(--warning-soft)] px-3 py-2.5 text-xs leading-relaxed">
        <TriangleAlert className="mt-0.5 h-4 w-4 shrink-0 text-[var(--warning)]" aria-hidden />
        <span>
          Send only {symbol} on {str(row.network)}. Another coin or network can be lost. Make sure the full amount
          arrives after your wallet&apos;s fee.
        </span>
      </p>

      <ol className="mt-5 grid grid-cols-3 gap-2 text-center text-xs" aria-label="Payment progress">
        {["Waiting for transfer", "Confirming", doneLabel].map((label, i) => (
          <li
            key={label}
            aria-current={i === step ? "step" : undefined}
            className={i <= step ? "text-[var(--fg)]" : "text-[var(--fg-muted)]"}
          >
            <span
              className={cn(
                "mb-2 block h-1 rounded-full",
                i < step
                  ? "bg-[var(--success)]"
                  : i === step
                    ? "animate-pulse bg-[var(--accent)] motion-reduce:animate-none"
                    : "bg-[var(--surface-3)]",
              )}
            />
            {label}
          </li>
        ))}
      </ol>
      <p className="mt-4 text-center text-xs text-[var(--fg-muted)]">
        {note} <span className="whitespace-nowrap">Reference {str(row.reference)}</span>
      </p>
    </Card>
  );
}

export function BinancePaymentCard({ row, result }: { row: Row; result: string }) {
  const checkout = str(row.checkout_url, "");
  return (
    <Card className="p-5 text-center sm:p-8">
      <p className="text-sm text-[var(--fg-muted)]">You pay</p>
      <p className="mt-1 text-4xl font-semibold tabular-nums tracking-tight sm:text-5xl">{str(row.pay_amount)} USDT</p>
      <p className="mt-2 text-sm text-[var(--fg-muted)]">{result}</p>
      <Button asChild className="mt-6 h-12 w-full rounded-xl text-base font-semibold sm:h-12">
        <a href={checkout}>
          Pay now
          <ArrowRight className="h-5 w-5" aria-hidden />
        </a>
      </Button>
      <p className="mt-4 text-xs leading-relaxed text-[var(--fg-muted)]">
        You finish the payment in Binance and come back here. This page updates by itself.{" "}
        <span className="whitespace-nowrap">Reference {str(row.reference)}</span>
      </p>
    </Card>
  );
}
