import type { Metadata } from "next";
import Link from "next/link";
import { OutlookView, type Outlook } from "@/components/growth/outlook-view";
import { SiteHeader } from "@/components/marketing/site-header";
import { PricingFooter, pricingBtnPrimary } from "@/components/pricing/marketing-chrome";
import { getRuntimeApiBaseUrl } from "@/lib/env";

export const revalidate = 600;

export const metadata: Metadata = {
  title: "Weekly gold outlook (XAUUSD) · QuantForg",
  description:
    "Every Monday: key gold levels, the week's high-impact news and two clear scenarios, in English and Kinyarwanda. Free and education only.",
  alternates: { canonical: "/weekly-outlook" },
  robots: { index: true, follow: true },
};

async function load(): Promise<Outlook[]> {
  try {
    const r = await fetch(`${getRuntimeApiBaseUrl()}/outlook`, { next: { revalidate: 600 } });
    if (!r.ok) return [];
    return ((await r.json()) as { outlooks: Outlook[] }).outlooks ?? [];
  } catch {
    return [];
  }
}

export default async function WeeklyOutlookPage() {
  const list = await load();
  const [latest, ...older] = list;
  return (
    <div className="min-h-dvh">
      <SiteHeader />
      <main className="mx-auto w-full max-w-4xl px-4 pb-20 pt-10 sm:px-6 sm:pt-14">
        <p className="text-sm font-medium text-[var(--accent)]">Every Monday · free</p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight text-[var(--fg)] sm:text-4xl">Weekly gold outlook</h1>
        <p className="mt-3 max-w-2xl text-base leading-7 text-[var(--fg-muted)]">
          The levels that matter for XAUUSD this week, the news that can move it, and what to watch either way. Written from
          measured market data. Education only, never a signal.
        </p>
        <div className="mt-8 space-y-6">
          {latest ? (
            <OutlookView o={latest} />
          ) : (
            <p className="rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-6 text-sm text-[var(--fg-muted)]">
              The first outlook is published on Monday morning. Connect Telegram in QuantForg to get it there too.
            </p>
          )}
          {older.length ? (
            <details className="rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-4">
              <summary className="cursor-pointer text-sm font-medium text-[var(--fg)]">Earlier weeks ({older.length})</summary>
              <div className="mt-4 space-y-4">
                {older.map((o) => (
                  <OutlookView key={o.week} o={o} compact />
                ))}
              </div>
            </details>
          ) : null}
        </div>
        <div className="mt-10 flex flex-col items-start gap-3 rounded-[var(--radius-os)] border border-[var(--border)] bg-[color-mix(in_srgb,var(--accent)_8%,transparent)] p-5 sm:flex-row sm:items-center sm:justify-between">
          <p className="text-sm text-[var(--fg)]">Get it on Telegram every Monday, with your own daily trading report.</p>
          <Link href="/register" className={pricingBtnPrimary}>
            Create a free account
          </Link>
        </div>
      </main>
      <PricingFooter />
    </div>
  );
}
