"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Clock3, Loader2, TriangleAlert } from "lucide-react";
import { toast } from "sonner";
import { DeskError, DeskSkeleton } from "@/components/desk/primitives";
import {
  BinancePaymentCard,
  CoinPaymentCard,
  CoinPicker,
  ContinueToPay,
  DEFAULT_COIN,
  PaymentMethods,
  useTimeLeft,
} from "@/components/payments/payment-ui";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { WalletGate } from "@/components/wallet/wallet-gate";
import { AmountField, Empty, StepHeader, useRequestKey, useWallet, WALLET_KEY } from "@/components/wallet/wallet-flow";
import { problem, type Row } from "@/components/wallet/wallet-parts";
import { brokerWalletApi } from "@/lib/api/endpoints";
import { asList, asRecord, num, str } from "@/lib/desk";
import { cn } from "@/lib/utils";
import { amountProblem, depositStep, money } from "@/lib/wallet/wallet-form";

const QUICK = ["50", "100", "250", "1000"];

export function DepositPage() {
  // The checkout page adds its own text after ours, so keep only the id.
  const payment = (useSearchParams().get("payment") ?? "").slice(0, 36);
  if (payment)
    return (
      <div className="mx-auto w-full max-w-xl">
        <PayDeposit key={payment} id={payment} />
      </div>
    );
  return (
    <WalletGate>
      <NewDeposit />
    </WalletGate>
  );
}

function NewDeposit() {
  const [method, setMethod] = useState("");
  const q = useWallet();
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
      <PaymentMethods ready={ready} picked={picked} onPick={setPicked} />
      <ContinueToPay disabled={!ready.has(picked)} />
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
  const limits = asRecord(data.limits);
  const [coin, setCoin] = useState(str((coins.find((c) => str(c.id) === DEFAULT_COIN) ?? coins[0])?.id, ""));
  const [amount, setAmount] = useState("");
  const [touched, setTouched] = useState(false);
  const key = useRequestKey();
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
        {crypto ? <CoinPicker coins={coins} value={coin} onPick={(id) => edit(() => setCoin(id))} /> : null}
        <Button
          type="submit"
          className="h-11 w-full rounded-xl text-sm font-semibold sm:h-11"
          disabled={open.isPending}
        >
          {open.isPending ? <Loader2 className="h-5 w-5 animate-spin" aria-hidden /> : null}
          {open.isPending ? "Opening payment" : amount && !issue ? `Pay ${money(amount)}` : "Continue"}
        </Button>
      </Card>
    </form>
  );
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
        <Button asChild className="mt-6 h-11 w-full rounded-xl text-sm font-semibold sm:h-11">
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
        <BinancePaymentCard row={row} result={`${money(row.amount)} goes into your wallet`} />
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
      <CoinPaymentCard
        row={row}
        step={step}
        doneLabel="Added to wallet"
        note="You can close this page. The deposit is added by itself."
      />
    </>
  );
}
