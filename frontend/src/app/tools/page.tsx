import type { Metadata } from "next";
import Link from "next/link";
import { PricingFooter, PricingHeader } from "@/components/pricing/marketing-chrome";
import { RobotCta } from "@/components/tools/tool-kit";
import { TOOLS } from "@/lib/tools/catalog";

export const metadata: Metadata = {
  title: "Free trading calculators for gold and forex · QuantForg",
  description:
    "Free tools for traders: lot size, pip value, margin, profit and loss, risk of ruin, prop firm challenge planner, forex market hours and an economic calendar. No account needed.",
  alternates: { canonical: "/tools" },
  robots: { index: true, follow: true },
};

export default function ToolsHub() {
  return (
    <div className="min-h-dvh">
      <PricingHeader active="tools" />
      <main className="mx-auto w-full max-w-5xl px-4 pb-20 pt-10 sm:px-6 sm:pt-14">
        <p className="text-sm font-medium text-[var(--accent)]">Free · no account needed</p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight text-[var(--fg)] sm:text-4xl">
          Trading tools for gold and forex
        </h1>
        <p className="mt-3 max-w-2xl text-base leading-7 text-[var(--fg-muted)]">
          Size every trade correctly, know what a losing streak can cost, plan a prop firm challenge and see the news
          before it hits. Every tool works on your phone.
        </p>
        <div className="mt-10 grid gap-4 sm:grid-cols-2">
          {TOOLS.map((t) => (
            <Link
              key={t.slug}
              href={`/tools/${t.slug}`}
              className="group flex min-h-[7.5rem] flex-col rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-5 transition-colors hover:border-[var(--accent)]"
            >
              <span className="text-base font-semibold text-[var(--fg)]">{t.title}</span>
              <span className="mt-1.5 text-sm leading-6 text-[var(--fg-muted)]">{t.short}</span>
              <span className="mt-auto pt-3 text-sm font-medium text-[var(--accent)] group-hover:underline">Open →</span>
            </Link>
          ))}
        </div>
        <div className="mt-12">
          <RobotCta />
        </div>
      </main>
      <PricingFooter />
    </div>
  );
}
