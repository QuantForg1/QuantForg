"use client";

import Image from "next/image";
import { PlanPrice } from "@/components/billing/plan-price";
import { LocalPrice } from "@/components/billing/local-price";
import Link from "next/link";
import { SiteFooter } from "@/components/marketing/site-footer";
import { SiteHeader } from "@/components/marketing/site-header";
import { BILLING_PLANS } from "@/lib/billing/plans";

const TELEGRAM_URL = "https://t.me/QuantForgSignals";
const JIMVIO_URL = "https://www.jimvio.com/communities/quantforg/spaces/quantforg-signals-mtiyh5zc";

const CHANNELS = [
  {
    name: "Telegram",
    href: TELEGRAM_URL,
    logo: "/brand/social/telegram.png",
    note: "Instant messages as trades open, move and close.",
  },
  {
    name: "Jimvio",
    href: JIMVIO_URL,
    logo: "/brand/social/jimvio.png",
    note: "Follow the same signals in the QuantForg community on Jimvio.",
  },
] as const;

const STEPS = [
  ["Entry", "A message is posted when the robot opens an XAUUSD position: side, entry, stop loss and take profit."],
  ["Updates", "If the stop is moved to the entry price, or the trade changes, a reply is added to the same message."],
  ["Result", "When the trade closes, a completion message is added to the same thread, win or loss."],
];

export default function GoldSignalsPage() {
  return (
    <div className="min-h-screen overflow-x-hidden bg-[var(--bg)] text-[var(--fg)]">
      <SiteHeader active="signals" />
      <main id="main-content" className="mx-auto max-w-4xl px-4 py-12 sm:px-6" tabIndex={-1}>
        <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[var(--accent)]">Signals</p>
        <h1 className="mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">Gold (XAUUSD) signals from the robot</h1>
        <p className="mt-3 max-w-2xl leading-relaxed text-[var(--fg-muted)]">
          These signals are generated automatically by the QuantForg trading robot. They are the same trades the
          robot takes on its live account, not a person&apos;s opinion, and they are posted whether the trade wins or
          loses.
        </p>

        <section className="mt-10" aria-labelledby="join">
          <h2 id="join" className="text-lg font-semibold">
            Join our channel for free signals
          </h2>
          <ul className="mt-4 grid gap-4 sm:grid-cols-2">
            {CHANNELS.map((c) => (
              <li key={c.name}>
                <a
                  href={c.href}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex h-full items-center gap-4 rounded-xl border border-[var(--border)] bg-[var(--surface-2)] p-5 transition hover:border-[var(--accent)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)]"
                >
                  <Image src={c.logo} alt="" width={48} height={48} className="h-12 w-12 shrink-0 rounded-xl" />
                  <span>
                    <span className="block font-semibold">Join on {c.name}</span>
                    <span className="mt-1 block text-sm text-[var(--fg-muted)]">{c.note}</span>
                  </span>
                </a>
              </li>
            ))}
          </ul>
        </section>

        <section className="mt-12" aria-labelledby="how">
          <h2 id="how" className="text-lg font-semibold">
            What you receive
          </h2>
          <ol className="mt-4 grid gap-4 sm:grid-cols-3">
            {STEPS.map(([t, body], i) => (
              <li key={t} className="rounded-xl border border-[var(--border)] bg-[var(--surface-2)] p-4">
                <p className="text-xs text-[var(--accent)]">Step {i + 1}</p>
                <h3 className="mt-1 font-semibold">{t}</h3>
                <p className="mt-2 text-sm text-[var(--fg-muted)]">{body}</p>
              </li>
            ))}
          </ol>
        </section>

        <section className="mt-12" aria-labelledby="plans">
          <h2 id="plans" className="text-lg font-semibold">
            Get signals in your account with a subscription
          </h2>
          <p className="mt-2 max-w-2xl text-sm text-[var(--fg-muted)]">
            The channels above carry the public signals. A paid plan adds signals inside your QuantForg account,
            together with the dashboard and the robot. Paid with crypto, activated after the payment is verified.
          </p>
          <ul className="mt-4 grid gap-4 sm:grid-cols-3">
            {BILLING_PLANS.map((plan) => (
              <li
                key={plan.id}
                className={`flex flex-col rounded-xl border bg-[var(--surface-2)] p-5 ${
                  plan.highlighted ? "border-[var(--accent)]" : "border-[var(--border)]"
                }`}
              >
                <h3 className="font-semibold">{plan.name}</h3>
                <p className="mt-2">
                  <PlanPrice plan={plan} />
                </p>
                <LocalPrice usd={plan.monthlyPriceUsd} />
                <p className="mt-2 text-sm text-[var(--fg-muted)]">{plan.positioning}</p>
                <Link
                  href={`/register?plan=${plan.id}`}
                  className="mt-4 rounded-lg border border-[var(--border)] px-3 py-2 text-center text-sm hover:border-[var(--accent)]"
                >
                  {plan.ctaLabel}
                </Link>
              </li>
            ))}
          </ul>
          <p className="mt-3 text-xs text-[var(--fg-muted)]">
            See everything included on the{" "}
            <Link href="/pricing" className="underline">
              pricing page
            </Link>
            , and the{" "}
            <Link href="/track-record" className="underline">
              live track record
            </Link>
            .
          </p>
        </section>

        <p className="mt-12 rounded-lg border border-[var(--border)] p-4 text-xs leading-relaxed text-[var(--fg-muted)]">
          Past results do not guarantee future results. Trading gold carries a high risk of loss. Signals are
          information only, not financial advice. Read the{" "}
          <Link href="/risk-disclosure" className="underline">
            risk disclosure
          </Link>
          .
        </p>
      </main>
      <SiteFooter />
    </div>
  );
}
