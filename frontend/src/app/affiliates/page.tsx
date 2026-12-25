import type { Metadata } from "next";
import Link from "next/link";
import { PricingFooter, pricingBtnPrimary, pricingBtnSecondary } from "@/components/pricing/marketing-chrome";
import { SiteHeader } from "@/components/marketing/site-header";

export const metadata: Metadata = {
  title: "Affiliate program · QuantForg",
  description:
    "Earn a share of every payment made by traders you refer to QuantForg. Paid in USDT or Payoneer. Free to join.",
  alternates: { canonical: "/affiliates" },
  robots: { index: true, follow: true },
};

const STEPS = [
  { t: "Join for free", d: "Create a QuantForg account, open Affiliate program and add the wallet or Payoneer email where you want to be paid." },
  { t: "Share your link", d: "Post your personal link in your Telegram group, on YouTube, TikTok or anywhere traders meet." },
  { t: "Earn on every payment", d: "When a trader you referred pays, you earn a share of the payment. Every renewal counts too." },
  { t: "Get paid", d: "Commissions become available after 14 days. Request a payout from $50 in USDT (TRC20 or BEP20) or Payoneer." },
];

export default function AffiliatesPage() {
  return (
    <div className="min-h-dvh">
      <SiteHeader />
      <main className="mx-auto w-full max-w-5xl px-4 pb-20 pt-10 sm:px-6 sm:pt-14">
        <p className="text-sm font-medium text-[var(--accent)]">Partners</p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight text-[var(--fg)] sm:text-4xl">QuantForg affiliate program</h1>
        <p className="mt-3 max-w-2xl text-base leading-7 text-[var(--fg-muted)]">
          Trading educators, signal groups and community leaders: recommend QuantForg and earn a share of every payment
          your traders make, for as long as they stay.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Link href="/affiliate" className={pricingBtnPrimary}>
            Become an affiliate
          </Link>
          <Link href="/pricing" className={pricingBtnSecondary}>
            See the plans
          </Link>
        </div>
        <ol className="mt-12 grid gap-4 sm:grid-cols-2">
          {STEPS.map((s, i) => (
            <li key={s.t} className="rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-5">
              <span className="text-sm font-semibold text-[var(--accent)]">{i + 1}</span>
              <p className="mt-1 text-base font-semibold text-[var(--fg)]">{s.t}</p>
              <p className="mt-1.5 text-sm leading-6 text-[var(--fg-muted)]">{s.d}</p>
            </li>
          ))}
        </ol>
        <section className="mt-12 rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-6">
          <h2 className="text-lg font-semibold text-[var(--fg)]">Promote honestly</h2>
          <p className="mt-2 text-sm leading-6 text-[var(--fg-muted)]">
            Trading carries risk. Do not promise profits and do not show results you cannot prove. Payouts are
            reviewed by the QuantForg team, and payouts linked to misleading promotion can be declined.
          </p>
        </section>
      </main>
      <PricingFooter />
    </div>
  );
}
