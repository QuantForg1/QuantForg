"use client";

import Link from "next/link";
import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  PricingFooter,
  PricingHeader,
  pricingBtnPrimary,
  pricingBtnSecondary,
} from "@/components/pricing/marketing-chrome";
import { billingApi } from "@/lib/api/endpoints";
import { asList, asRecord, str } from "@/lib/desk";
import { formatUsd, PAYMENT_METHOD_LABEL } from "@/lib/billing/plans";
import { Check, CheckCircle2, Loader2, XCircle } from "lucide-react";
import { useAuth } from "@/providers/auth-provider";

type Step = { id: string; label: string; hint: string };

const STEPS: Step[] = [
  { id: "created", label: "Invoice created", hint: "Your order is saved." },
  { id: "paid", label: "Payment sent", hint: "The network confirms your crypto transfer." },
  { id: "verified", label: "Verified by QuantForg", hint: "We check the amount and the payment signature." },
  { id: "active", label: "Plan active", hint: "Your paid features are unlocked." },
];

function stepIndex(state: string, orderStatus: string): number {
  if (state === "active" || orderStatus === "active") return 3;
  if (orderStatus === "confirming" || orderStatus === "partially_paid") return 1;
  return 0;
}

function ReturnInner() {
  const params = useSearchParams();
  const status = params.get("status") || "return";
  const { isAuthenticated, loading } = useAuth();
  const [state, setState] = useState<string>("loading");
  const [order, setOrder] = useState<Record<string, unknown> | null>(null);
  const [failed, setFailed] = useState(false);
  const [checkedAt, setCheckedAt] = useState<Date | null>(null);

  useEffect(() => {
    if (loading || !isAuthenticated) return;
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    async function load() {
      try {
        const me = asRecord(await billingApi.me());
        const sub = asRecord(me.subscription);
        const list = asList(me.invoices ?? me.orders).map(asRecord);
        if (cancelled) return;
        const s = str(sub.state, "none");
        setState(s);
        setOrder(list[0] ?? null);
        setFailed(false);
        setCheckedAt(new Date());
        // Crypto confirmations take minutes: keep checking until active.
        if (s !== "active") timer = setTimeout(load, 15_000);
      } catch {
        if (cancelled) return;
        setFailed(true);
        timer = setTimeout(load, 30_000);
      }
    }
    void load();
    return () => {
      cancelled = true;
      if (timer) clearTimeout(timer);
    };
  }, [isAuthenticated, loading]);

  const orderStatus = str(order?.status, "");
  const active = state === "active";
  const failedPayment = ["payment_failed", "expired", "refunded"].includes(orderStatus);
  const idx = stepIndex(state, orderStatus);
  const invoiceUrl = str(order?.invoice_url, "");
  const amount = typeof order?.amount_usd === "number" ? formatUsd(order.amount_usd as number) : null;

  const title =
    status === "cancel" && !active
      ? "Payment not finished"
      : active
        ? "You're all set"
        : failedPayment
          ? "Payment did not go through"
          : "Waiting for your payment";
  const lead = !isAuthenticated && !loading
    ? `Sign in to see the status of your ${PAYMENT_METHOD_LABEL}.`
    : active
      ? "Your payment is verified and your plan is active. Thank you for choosing QuantForg."
      : failedPayment
        ? "The invoice expired or the payment failed. No money is taken for an expired invoice. You can start a new one any time."
        : status === "cancel"
          ? "You left the payment page before paying. Your invoice stays open for a short time, so you can go back and finish."
          : "Crypto payments usually confirm in 5 to 30 minutes, depending on the coin. This page updates by itself, so you can leave it open.";

  return (
    <div className="mx-auto max-w-xl space-y-6">
      <div className="text-center">
        <span
          className={`mx-auto grid size-14 place-items-center rounded-full ${
            active ? "bg-[var(--success)]/15 text-[var(--success)]" : failedPayment ? "bg-[var(--danger)]/15 text-[var(--danger)]" : "bg-[var(--accent)]/15 text-[var(--accent)]"
          }`}
        >
          {active ? <CheckCircle2 className="size-7" aria-hidden /> : failedPayment ? <XCircle className="size-7" aria-hidden /> : <Loader2 className="size-7 animate-spin" aria-hidden />}
        </span>
        <h1 className="mt-4 font-[family-name:var(--font-display)] text-3xl font-semibold tracking-tight">{title}</h1>
        <p className="mt-2 text-sm leading-relaxed text-[var(--fg-muted)]">{lead}</p>
      </div>

      {isAuthenticated && order ? (
        <article className="qf-glass-card space-y-4 p-5 sm:p-6">
          <div className="flex items-baseline justify-between gap-3 text-sm">
            <span className="font-medium">{str(order.invoice_number || order.order_code)}</span>
            <span className="text-[var(--fg-muted)]">
              {str(order.plan_id).replace(/^./, (c) => c.toUpperCase())}
              {amount ? ` · ${amount} USD` : ""}
            </span>
          </div>
          <ol className="space-y-3" aria-label="Payment progress">
            {STEPS.map((step, i) => {
              const done = i < idx || active;
              const current = i === idx && !active && !failedPayment;
              return (
                <li key={step.id} className="flex items-start gap-3">
                  <span
                    className={`mt-0.5 grid size-6 shrink-0 place-items-center rounded-full border text-[11px] font-semibold ${
                      done
                        ? "border-[var(--success)] bg-[var(--success)] text-white"
                        : current
                          ? "border-[var(--accent)] text-[var(--accent)]"
                          : "border-[var(--border)] text-[var(--fg-subtle)]"
                    }`}
                  >
                    {done ? <Check className="size-3.5" aria-hidden /> : i + 1}
                  </span>
                  <span className="min-w-0">
                    <span className={`block text-sm font-medium ${done || current ? "text-[var(--fg)]" : "text-[var(--fg-subtle)]"}`}>
                      {step.label}
                      {current ? <span className="ml-2 text-xs font-normal text-[var(--accent)]">in progress</span> : null}
                    </span>
                    <span className="text-xs text-[var(--fg-muted)]">{step.hint}</span>
                  </span>
                </li>
              );
            })}
          </ol>
          {checkedAt && !active ? (
            <p className="text-[11px] text-[var(--fg-subtle)]" aria-live="polite">
              {failed ? "Couldn't reach the server, retrying…" : `Last checked ${checkedAt.toLocaleTimeString()} · checking every 15 seconds`}
            </p>
          ) : null}
        </article>
      ) : null}

      <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap">
        {active ? (
          <Link href="/dashboard" className={`${pricingBtnPrimary} justify-center`}>
            Go to my dashboard
          </Link>
        ) : invoiceUrl && !failedPayment && orderStatus === "pending_payment" ? (
          <a href={invoiceUrl} className={`${pricingBtnPrimary} justify-center`} rel="noopener noreferrer">
            Open my payment page
          </a>
        ) : failedPayment ? (
          <Link href="/pricing" className={`${pricingBtnPrimary} justify-center`}>
            Start a new payment
          </Link>
        ) : null}
        {!isAuthenticated && !loading ? (
          <Link href="/login?next=/billing/return" className={`${pricingBtnPrimary} justify-center`}>
            Sign in
          </Link>
        ) : null}
        <Link href="/billing/invoices" className={`${pricingBtnSecondary} justify-center`}>
          My invoices
        </Link>
        <Link href="/support" className={`${pricingBtnSecondary} justify-center`}>
          Need help?
        </Link>
      </div>
      <p className="text-center text-xs text-[var(--fg-subtle)]">
        Access is granted only after QuantForg verifies a completed payment, never from a browser redirect alone.
      </p>
    </div>
  );
}

export default function BillingReturnPage() {
  return (
    <div className="min-h-screen overflow-x-clip">
      <PricingHeader />
      <main
        id="main-content"
        className="mx-auto w-full max-w-6xl px-4 pb-20 pt-8 sm:px-6"
        tabIndex={-1}
      >
        <Suspense fallback={<p className="text-sm text-[var(--fg-muted)]">Loading…</p>}>
          <ReturnInner />
        </Suspense>
      </main>
      <PricingFooter />
    </div>
  );
}
