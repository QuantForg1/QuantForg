"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { QRCodeSVG } from "qrcode.react";
import { ArrowRight, Check, Clock3, Loader2, TriangleAlert } from "lucide-react";
import { toast } from "sonner";
import { DeskError, DeskSkeleton } from "@/components/desk/primitives";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import {
  AmountField,
  Empty,
  PayLine,
  StepHeader,
  useRequestKey,
  useWallet,
  WALLET_KEY,
} from "@/components/wallet/wallet-flow";
import { CoinMark, problem, type Row } from "@/components/wallet/wallet-parts";
import { brokerWalletApi } from "@/lib/api/endpoints";
import { asList, asRecord, num, str } from "@/lib/desk";
import { cn } from "@/lib/utils";
import { amountProblem, depositStep, money } from "@/lib/wallet/wallet-form";

const QUICK = ["50", "100", "250", "1000"];

export function DepositPage() {
  // The checkout page adds its own text after ours, so keep only the id.
  const payment = (useSearchParams().get("payment") ?? "").slice(0, 36);
  const [method, setMethod] = useState("");
  const q = useWallet();
  if (payment)
    return (
      <div className="mx-auto w-full max-w-xl">
        <PayDeposit key={payment} id={payment} />
      </div>
    );
  if (q.isLoading) return <DeskSkeleton rows={5} />;
  if (q.isError) return <DeskError message={problem(q.error)} onRetry={() => void q.refetch()} />;
  const data = asRecord(q.data);
  if (data.can_deposit !== true)
    return (
      <div className="mx-auto w-full max-w-xl">
        <StepHeader title="Deposit" back="/funds" />
        <Card>
          <Empty title="Deposits open soon">You will be able to add funds to your wallet here.</Empty>
        </Card>
      </div>
    );
  return !method ? (
    <ChooseMethod data={data} onContinue={setMethod} />
  ) : (
    <div className="mx-auto w-full max-w-xl">
      <AmountStep data={data} method={method} onBack={() => setMethod("")} />
    </div>
  );
}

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
      Coming soon
    </span>
  );
}

function ChooseMethod({ data, onContinue }: { data: Row; onContinue: (method: string) => void }) {
  const ready = new Set(
    asList(data.methods)
      .map(asRecord)
      .filter((m) => m.ready === true)
      .map((m) => str(m.id)),
  );
  const [picked, setPicked] = useState("crypto");
  return (
    <form
      className="mx-auto w-full max-w-3xl"
      onSubmit={(e) => {
        e.preventDefault();
        if (ready.has(picked)) onContinue(picked);
      }}
    >
      <StepHeader title="Choose Payment Method" back="/funds">
        Select your preferred payment method to complete your payment.
      </StepHeader>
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
                  onChange={() => setPicked(m.id)}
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
      <Button
        type="submit"
        className="mt-6 h-14 w-full rounded-2xl text-lg font-bold sm:mt-8 sm:h-16 sm:text-xl"
        disabled={!ready.has(picked)}
      >
        Continue to Pay
        <ArrowRight className="h-5 w-5 sm:h-6 sm:w-6" aria-hidden />
      </Button>
    </form>
  );
}

const STEP: Record<string, { title: string; text: string }> = {
  crypto: { title: "Pay with Crypto", text: "Choose how much to add and the coin you will send." },
  binance_pay: { title: "Pay with Binance", text: "Choose how much to add. You approve it in your Binance app." },
};

function AmountStep({ data, method, onBack }: { data: Row; method: string; onBack: () => void }) {
  const router = useRouter();
  const qc = useQueryClient();
  const coins = asList(data.coins)
    .map(asRecord)
    .filter((c) => str(c.group) === method);
  const crypto = method === "crypto";
  const symbols = [...new Set(coins.map((c) => str(c.symbol)))];
  const limits = asRecord(data.limits);
  const [coin, setCoin] = useState(str((coins.find((c) => str(c.id) === "usdttrc20") ?? coins[0])?.id, ""));
  const [amount, setAmount] = useState("");
  const [touched, setTouched] = useState(false);
  const key = useRequestKey();
  const symbol = str(coins.find((c) => str(c.id) === coin)?.symbol);
  const networks = coins.filter((c) => str(c.symbol) === symbol);
  const issue = amountProblem({
    kind: "deposit",
    amount,
    min: num(limits.min, 20),
    max: num(limits.max, 10_000),
    available: 0,
  });
  const open = useMutation({
    mutationFn: () => brokerWalletApi.deposit({ coin, amount: amount.trim(), idempotency_key: key.get() }),
    onSuccess: (raw) => {
      const row = asRecord(raw);
      const id = str(row.id);
      qc.setQueryData([...WALLET_KEY, "request", id], row);
      void qc.invalidateQueries({ queryKey: WALLET_KEY, exact: true });
      router.replace(`/funds/deposit?payment=${id}`);
    },
    onError: (e) => {
      key.reset();
      toast.error(problem(e));
    },
  });
  const edit = (fn: () => void) => {
    key.reset();
    fn();
  };
  const option = (on: boolean) =>
    cn(
      "cursor-pointer rounded-xl border text-center transition-colors focus-within:ring-2 focus-within:ring-[var(--ring)]",
      on
        ? "border-[var(--accent)] bg-[var(--accent-soft)]"
        : "border-[var(--border)] hover:border-[var(--border-strong)]",
    );
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        setTouched(true);
        if (!issue && !open.isPending) open.mutate();
      }}
    >
      <StepHeader title={STEP[method]?.title ?? "Deposit"} back={onBack}>
        {STEP[method]?.text}
      </StepHeader>
      <Card className="space-y-6 p-5 sm:p-8">
        <AmountField
          id="deposit-amount"
          value={amount}
          issue={touched ? issue : ""}
          help={`From ${money(limits.min)} to ${money(limits.max)}. QuantForg adds no fee.`}
          onChange={(v) => edit(() => setAmount(v))}
        >
          <div className="mt-3 grid grid-cols-4 gap-2">
            {QUICK.map((v) => (
              <Button
                key={v}
                type="button"
                size="sm"
                variant="secondary"
                aria-pressed={amount === v}
                onClick={() => edit(() => setAmount(v))}
              >
                ${Number(v).toLocaleString("en-US")}
              </Button>
            ))}
          </div>
        </AmountField>
        {crypto ? (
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
                    onChange={() => edit(() => setCoin(str(coins.find((c) => str(c.symbol) === s)?.id)))}
                  />
                  <CoinMark symbol={s} />
                  <span className="text-sm font-semibold">{s}</span>
                </label>
              ))}
            </div>
          </fieldset>
        ) : null}
        {crypto && networks.length > 1 ? (
          <fieldset>
            <legend className="mb-2 text-sm font-medium">Network</legend>
            <div className="grid gap-2 sm:grid-cols-3">
              {networks.map((n) => (
                <label
                  key={str(n.id)}
                  className={cn(
                    option(str(n.id) === coin),
                    "grid min-h-11 place-items-center px-2 py-2 text-xs font-medium",
                  )}
                >
                  <input
                    type="radio"
                    name="network"
                    className="sr-only"
                    checked={str(n.id) === coin}
                    onChange={() => edit(() => setCoin(str(n.id)))}
                  />
                  {str(n.network)}
                </label>
              ))}
            </div>
          </fieldset>
        ) : null}
        <Button
          type="submit"
          className="h-14 w-full rounded-xl text-base font-semibold sm:h-14"
          disabled={open.isPending}
        >
          {open.isPending ? <Loader2 className="h-5 w-5 animate-spin" aria-hidden /> : null}
          {open.isPending ? "Opening payment" : amount && !issue ? `Pay ${money(amount)}` : "Continue"}
        </Button>
      </Card>
    </form>
  );
}

function useTimeLeft(until: string): string {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const t = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(t);
  }, []);
  const left = Math.floor((new Date(until).getTime() - now) / 1000);
  if (!Number.isFinite(left) || left <= 0) return "";
  return `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`;
}

function PayDeposit({ id }: { id: string }) {
  const qc = useQueryClient();
  const q = useQuery({
    queryKey: [...WALLET_KEY, "request", id],
    queryFn: () => brokerWalletApi.one(id),
    retry: 1,
    refetchInterval: (query) => (str(asRecord(query.state.data).status) === "waiting" ? 10_000 : false),
  });
  const row = asRecord(q.data);
  const state = str(row.status);
  const seen = useRef(state);
  useEffect(() => {
    if (seen.current === state) return;
    seen.current = state;
    void qc.invalidateQueries({ queryKey: WALLET_KEY, exact: true });
  }, [state, qc]);
  const left = useTimeLeft(str(row.expires_at, ""));
  const step = depositStep(state, str(row.provider_status, ""));
  const symbol = str(row.symbol);
  const address = str(row.address, "");
  const extra = str(row.extra_id, "");

  if (q.isLoading) return <DeskSkeleton rows={5} />;
  if (q.isError) return <DeskError message={problem(q.error)} onRetry={() => void q.refetch()} />;
  if (state !== "waiting") {
    const done = state === "completed";
    const review = state === "review";
    return (
      <Card className="p-6 text-center sm:p-10" role="status">
        <span
          className={cn(
            "mx-auto grid h-16 w-16 place-items-center rounded-full",
            done ? "bg-[var(--success-soft)] text-[var(--success)]" : "bg-[var(--warning-soft)] text-[var(--warning)]",
          )}
        >
          {done ? (
            <Check className="h-8 w-8" aria-hidden />
          ) : review ? (
            <Clock3 className="h-8 w-8" aria-hidden />
          ) : (
            <TriangleAlert className="h-8 w-8" aria-hidden />
          )}
        </span>
        <h1 className="mt-4 text-2xl font-semibold">
          {done ? `${money(row.credited)} added` : review ? "Payment in review" : "Payment not completed"}
        </h1>
        <p className="mx-auto mt-2 max-w-xs text-sm text-[var(--fg-muted)]">
          {done
            ? "It is in your wallet balance now."
            : review
              ? "The amount we received is different from the amount requested. Our team will check it and credit what arrived."
              : str(row.note, "") ||
                `This payment was closed. If you already sent the money, contact support with reference ${str(row.reference)}.`}
        </p>
        <Button asChild className="mt-6 h-12 w-full rounded-xl text-base sm:h-12">
          <Link href="/funds">Go to my wallet</Link>
        </Button>
      </Card>
    );
  }

  const checkout = str(row.checkout_url, "");
  if (checkout)
    return (
      <>
        <StepHeader title="Pay with Binance" back="/funds" />
        <Card className="p-5 text-center sm:p-8">
          <p className="text-sm text-[var(--fg-muted)]">You pay</p>
          <p className="mt-1 text-4xl font-semibold tabular-nums tracking-tight sm:text-5xl">
            {str(row.pay_amount)} USDT
          </p>
          <p className="mt-2 text-sm text-[var(--fg-muted)]">{money(row.amount)} goes into your wallet</p>
          <Button asChild className="mt-6 h-14 w-full rounded-xl text-lg font-bold sm:h-14">
            <a href={checkout}>
              Pay now
              <ArrowRight className="h-5 w-5" aria-hidden />
            </a>
          </Button>
          <p className="mt-4 text-xs leading-relaxed text-[var(--fg-muted)]">
            You finish the payment in Binance and come back here. Your balance updates by itself.{" "}
            <span className="whitespace-nowrap">Reference {str(row.reference)}</span>
          </p>
        </Card>
      </>
    );

  return (
    <>
      <StepHeader title={`Send ${symbol}`} back="/funds">
        {left && step === 0 ? (
          <span className="inline-flex items-center gap-1.5 tabular-nums">
            <Clock3 className="h-4 w-4" aria-hidden />
            Price held for {left}
          </span>
        ) : (
          `${money(row.amount)} deposit`
        )}
      </StepHeader>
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
          {["Waiting for transfer", "Confirming", "Added to wallet"].map((label, i) => (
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
          You can close this page. The deposit is added by itself.{" "}
          <span className="whitespace-nowrap">Reference {str(row.reference)}</span>
        </p>
      </Card>
    </>
  );
}
