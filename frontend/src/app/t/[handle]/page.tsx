import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { SiteHeader } from "@/components/marketing/site-header";
import { PricingFooter, pricingBtnPrimary } from "@/components/pricing/marketing-chrome";
import { TraderProfileView } from "@/components/traders/trader-profile-view";
import { fetchPublicTrader, pctText } from "@/lib/traders/api";

export const revalidate = 120;

export async function generateMetadata({ params }: { params: Promise<{ handle: string }> }): Promise<Metadata> {
  const { handle } = await params;
  const t = await fetchPublicTrader(handle);
  if (!t) return { title: "Trader not found · QuantForg", robots: { index: false } };
  const name = t.name || `@${t.handle}`;
  const desc = `${name} on QuantForg: ${pctText(t.stats.return_pct)} over ${t.window_days} days, ${t.stats.trades} trades${t.account.verified ? ", verified from MT5" : ""}.`;
  return {
    title: `${name} (@${t.handle}) · QuantForg trader`,
    description: desc,
    alternates: { canonical: `/t/${t.handle}` },
    openGraph: { title: `${name} · QuantForg`, description: desc, url: `/t/${t.handle}` },
    robots: { index: true, follow: true },
  };
}

export default async function TraderPage({ params }: { params: Promise<{ handle: string }> }) {
  const { handle } = await params;
  const t = await fetchPublicTrader(handle);
  if (!t) notFound();
  return (
    <div className="min-h-dvh">
      <SiteHeader />
      <main className="mx-auto w-full max-w-5xl px-4 pb-20 pt-8 sm:px-6 sm:pt-12">
        <TraderProfileView t={t} />
        <div className="mt-10 flex flex-col items-start gap-3 rounded-[var(--radius-os)] border border-[var(--border)] bg-[color-mix(in_srgb,var(--accent)_8%,transparent)] p-5 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-sm font-semibold text-[var(--fg)]">Track your own trading like this</p>
            <p className="mt-1 text-sm text-[var(--fg-muted)]">Free journal, discipline score and AI coach for any MT5 account.</p>
          </div>
          <Link href="/register" className={pricingBtnPrimary}>
            Create a free account
          </Link>
        </div>
      </main>
      <PricingFooter />
    </div>
  );
}
