"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useMemo, useState, type ReactNode } from "react";
import { Check, Clock3, Loader2, TriangleAlert } from "lucide-react";
import { LocalPrice } from "@/components/billing/local-price";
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
import { PricingFooter, PricingHeader } from "@/components/pricing/marketing-chrome";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { StepHeader } from "@/components/wallet/wallet-flow";
import { ApiError } from "@/lib/api/client";
import { billingApi } from "@/lib/api/endpoints";
import { formatUsd, getPlan, type PlanId } from "@/lib/billing/plans";
import { asList, asRecord, str } from "@/lib/desk";
import { cn } from "@/lib/utils";
import { depositStep } from "@/lib/wallet/wallet-form";
import { useAuth } from "@/providers/auth-provider";

function CheckoutInner() {
  const params = useSearchParams();
  const order = (params.get("order") ?? "").split("?")[0]!;
  return order ? (
    <PlanPayment key={order} code={order} />
  ) : (
    <PayForPlan planId={(params.get("plan") || "professional") as PlanId} />
  );
}

function errorText(e: unknown): string {
  if (!(e instanceof ApiError)) return "Checkout failed. Please try again.";
  const code = e.code || str(asRecord(asRecord(e.details).detail).code, "");
  if (code === "PAYMENTS_NOT_OPEN") return "Paid plans open soon. Your broker connection stays saved meanwhile.";
  if (code === "UNKNOWN_PLAN") return "That plan is not available.";
  if (code === "PAYMENT_METHOD_UNAVAILABLE")
    return "This payment method is not available right now. Choose another one.";
  if (code === "PAYMENT_NOT_OPENED")
    return "We could not open this payment. Try another coin, or try again in a minute.";
  if (e.status === 401) return "Your session expired. Sign in again to continue.";
  return e.status >= 500 ? "We could not open the payment just now. Please try again in a minute." : e.message;
}

function PayForPlan({ planId }: { planId: PlanId }) {
  const router = useRouter();
  const { isAuthenticated, loading } = useAuth();
  const basePlan = useMemo(() => getPlan(planId), [planId]);
  const [livePrice, setLivePrice] = useState<number | null>(null);
  const [provider, setProvider] = useState<Record<string, unknown> | null>(null);
  const [picked, setPicked] = useState("crypto");
  const [choosingCoin, setChoosingCoin] = useState(false);
  const [coin, setCoin] = useState(DEFAULT_COIN);
  const [accepted, setAccepted] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    // Show exactly what the server will charge (Admin price changes included).
    billingApi
      .plans()
      .then((value) => {
        const row = asList(asRecord(value).plans)
          .map(asRecord)
          .find((p) => p.id === planId);
        const price = Number(row?.monthly_price_usd);
        if (active && Number.isFinite(price) && price > 0) setLivePrice(price);
      })
      .catch(() => undefined);
    billingApi
      .provider()
      .then((value) => active && setProvider(asRecord(value)))
      .catch(() => active && setProvider({}));
    return () => {
      active = false;
    };
  }, [planId]);

  const plan = useMemo(
    () => (basePlan && livePrice !== null ? { ...basePlan, monthlyPriceUsd: livePrice } : basePlan),
    [basePlan, livePrice],
  );
  if (!plan)
    return (
      <p className="text-center text-sm text-[var(--fg-muted)]">
        Unknown plan. <Link href="/pricing">Back to pricing</Link>
      </p>
    );

  const open = provider?.checkout_open === true;
  const ready = new Set(
    open
      ? asList(provider?.methods)
          .map(asRecord)
          .filter((m) => m.ready === true)
          .map((m) => str(m.id))
      : [],
  );
  const price = formatUsd(plan.monthlyPriceUsd);

  async function pay(method: string) {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const row = asRecord(await billingApi.checkout({ plan_id: planId, method }));
      router.replace(`/billing/checkout?order=${encodeURIComponent(str(row.order_code))}`);
    } catch (e) {
      setError(errorText(e));
      setBusy(false);
    }
  }

  const problemNote = error ? (
    <p role="alert" className="mt-4 rounded-xl bg-[var(--danger-soft)] px-4 py-3 text-sm text-[var(--danger)]">
      {error}
    </p>
  ) : null;

  if (choosingCoin)
    return (
      <form
        className="mx-auto w-full max-w-xl"
        onSubmit={(e) => {
          e.preventDefault();
          void pay(coin);
        }}
      >
        <StepHeader
          title="Pay with Crypto"
          back={() => {
            setError("");
            setChoosingCoin(false);
          }}
        >
          Choose the coin you will send.
        </StepHeader>
        <Card className="space-y-6 p-5 sm:p-8">
          <PlanLine name={plan.name} price={price} />
          <CoinPicker coins={asList(provider?.coins).map(asRecord)} value={coin} onPick={setCoin} />
          <Button type="submit" className="h-14 w-full rounded-xl text-base font-semibold sm:h-14" disabled={busy}>
            {busy ? <Loader2 className="h-5 w-5 animate-spin" aria-hidden /> : null}
            {busy ? "Opening payment" : `Pay ${price}`}
          </Button>
        </Card>
        {problemNote}
      </form>
    );

  const nextPath = `/billing/checkout?plan=${plan.id}`;
  return (
    <form
      className="mx-auto w-full max-w-3xl"
      onSubmit={(e) => {
        e.preventDefault();
        if (picked === "crypto") {
          setError("");
          setChoosingCoin(true);
        } else void pay(picked);
      }}
    >
      <StepHeader title="Choose Payment Method" back="/pricing">
        Select your preferred payment method to complete your payment.
      </StepHeader>
      <div className="mb-3 rounded-2xl border border-[var(--border)] bg-[#061f3e]/80 px-4 py-4 sm:mb-4 sm:rounded-[1.75rem] sm:px-8">
        <PlanLine name={plan.name} price={price}>
          <LocalPrice usd={plan.monthlyPriceUsd} suffix="/ mo" />
        </PlanLine>
      </div>
      {!loading && !isAuthenticated ? (
        <div className="rounded-2xl border border-[var(--border)] bg-[#061f3e]/80 p-5 text-center">
          <p className="text-sm text-[var(--fg-muted)]">Sign in to pay. Your plan stays selected.</p>
          <div className="mt-4 grid grid-cols-2 gap-3">
            <Button asChild className="h-12 rounded-xl sm:h-12">
              <Link href={`/login?next=${encodeURIComponent(nextPath)}`}>Sign in</Link>
            </Button>
            <Button asChild variant="secondary" className="h-12 rounded-xl sm:h-12">
              <Link href={`/register?plan=${plan.id}`}>Create account</Link>
            </Button>
          </div>
        </div>
      ) : (
        <>
          <PaymentMethods ready={ready} picked={picked} onPick={setPicked} />
          {provider && !open ? (
            <p className="mt-4 text-center text-sm text-[var(--fg-muted)]">
              {str(provider.note, "Payments open soon.")}
            </p>
          ) : null}
          <label className="mt-5 flex cursor-pointer items-start gap-3 text-sm leading-relaxed text-[var(--fg-muted)]">
            <input
              type="checkbox"
              className="mt-1 h-4 w-4 accent-[var(--accent)]"
              checked={accepted}
              onChange={(e) => setAccepted(e.target.checked)}
            />
            <span>
              I agree to the{" "}
              <Link href="/terms" className="text-[var(--accent)] underline underline-offset-2">
                Terms
              </Link>
              ,{" "}
              <Link href="/privacy" className="text-[var(--accent)] underline underline-offset-2">
                Privacy Policy
              </Link>{" "}
              and{" "}
              <Link href="/risk-disclosure" className="text-[var(--accent)] underline underline-offset-2">
                Risk Disclosure
              </Link>
              .
            </span>
          </label>
          {problemNote}
          <ContinueToPay disabled={!accepted || loading || !ready.has(picked)} busy={busy} />
        </>
      )}
    </form>
  );
}

function PlanLine({ name, price, children }: { name: string; price: string; children?: ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-4">
      <div>
        <p className="text-base font-bold sm:text-xl">{name}</p>
        <p className="text-[13px] text-[var(--fg-muted)]">One month. It does not renew by itself.</p>
      </div>
      <div className="text-right">
        <p className="text-xl font-bold tabular-nums sm:text-2xl">{price}</p>
        {children}
      </div>
    </div>
  );
}

const WAITING = ["pending_payment", "confirming"];

function PlanPayment({ code }: { code: string }) {
  const { isAuthenticated, loading } = useAuth();
  const [row, setRow] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState("");
  const [round, setRound] = useState(0);
  useEffect(() => {
    if (loading || !isAuthenticated) return;
    let stop = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    async function load() {
      let wait = 10_000;
      try {
        const next = asRecord(await billingApi.payment(code));
        if (stop) return;
        setRow(next);
        setError("");
        if (!WAITING.includes(str(next.status))) return;
      } catch (e) {
        if (stop) return;
        setError(
          e instanceof ApiError && e.status === 404
            ? "We could not find this payment."
            : "Could not reach the server. Trying again.",
        );
        if (e instanceof ApiError && e.status === 404) return;
        wait = 20_000;
      }
      timer = setTimeout(() => void load(), wait);
    }
    void load();
    return () => {
      stop = true;
      if (timer) clearTimeout(timer);
    };
  }, [code, isAuthenticated, loading, round]);
  const left = useTimeLeft(str(row?.expires_at, ""));

  if (!loading && !isAuthenticated)
    return (
      <div className="mx-auto max-w-xl text-center">
        <StepHeader title="Sign in to see your payment" back="/pricing" />
        <Button asChild className="h-12 w-full rounded-xl sm:h-12">
          <Link href={`/login?next=${encodeURIComponent(`/billing/checkout?order=${code}`)}`}>Sign in</Link>
        </Button>
      </div>
    );
  if (!row)
    return error ? (
      <DeskError message={error} onRetry={() => setRound((n) => n + 1)} />
    ) : (
      <div className="mx-auto max-w-xl">
        <DeskSkeleton rows={5} />
      </div>
    );

  const status = str(row.status);
  const plan = getPlan(str(row.plan_id) as PlanId)?.name ?? "Your plan";
  const back = `/billing/checkout?plan=${str(row.plan_id)}`;
  if (!WAITING.includes(status)) {
    const done = status === "active";
    const partial = status === "partially_paid";
    const Icon = done ? Check : partial ? Clock3 : TriangleAlert;
    return (
      <Card className="mx-auto max-w-xl p-6 text-center sm:p-10" role="status">
        <span
          className={cn(
            "mx-auto grid h-16 w-16 place-items-center rounded-full",
            done ? "bg-[var(--success-soft)] text-[var(--success)]" : "bg-[var(--warning-soft)] text-[var(--warning)]",
          )}
        >
          <Icon className="h-8 w-8" aria-hidden />
        </span>
        <h1 className="mt-4 text-2xl font-semibold">
          {done ? `${plan} is active` : partial ? "Part of the payment arrived" : "Payment not completed"}
        </h1>
        <p className="mx-auto mt-2 max-w-sm text-sm text-[var(--fg-muted)]">
          {done
            ? "Your payment is confirmed. Thank you for choosing QuantForg."
            : partial
              ? `We received less than the full amount. Contact support with reference ${code} and we will fix it with you.`
              : `This payment was closed. If you already sent the money, contact support with reference ${code}.`}
        </p>
        <Button asChild className="mt-6 h-12 w-full rounded-xl text-base sm:h-12">
          {done ? (
            <Link href="/dashboard">Open QuantForg</Link>
          ) : partial ? (
            <Link href="/contact">Contact support</Link>
          ) : (
            <Link href={back}>Try again</Link>
          )}
        </Button>
      </Card>
    );
  }
  const step = status === "confirming" ? 1 : depositStep("waiting", str(row.provider_status, ""));
  const binance = str(row.checkout_url, "") !== "";
  return (
    <div className="mx-auto w-full max-w-xl">
      <StepHeader title={binance ? "Pay with Binance" : `Send ${str(row.symbol)}`} back={back}>
        {!binance && left && step === 0 ? `${plan} plan. Price held for ${left}` : `${plan} plan, $${str(row.amount)}`}
      </StepHeader>
      {binance ? (
        <BinancePaymentCard row={row} result={`${plan} plan for one month`} />
      ) : (
        <CoinPaymentCard
          row={row}
          step={step}
          doneLabel="Plan active"
          note="You can close this page. Your plan starts by itself."
        />
      )}
      {error ? (
        <p role="status" className="mt-3 text-center text-xs text-[var(--fg-muted)]">
          {error}
        </p>
      ) : null}
    </div>
  );
}

export default function BillingCheckoutPage() {
  return (
    <div className="min-h-screen overflow-x-clip">
      <PricingHeader />
      <main id="main-content" className="mx-auto w-full max-w-6xl px-4 pb-20 pt-8 sm:px-6" tabIndex={-1}>
        <Suspense fallback={<p className="text-center text-sm text-[var(--fg-muted)]">Loading…</p>}>
          <CheckoutInner />
        </Suspense>
      </main>
      <PricingFooter />
    </div>
  );
}
