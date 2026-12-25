import type { Metadata } from "next";
import { PricingFooter, PricingHeader } from "@/components/pricing/marketing-chrome";
import { RobotCta } from "@/components/tools/tool-kit";
import { ToolsHubGrid } from "@/components/tools/tools-hub";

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
        <p className="inline-flex items-center gap-2 rounded-full border border-[color-mix(in_srgb,var(--accent)_35%,transparent)] bg-[var(--accent-soft)] px-3 py-1 text-xs font-semibold text-[var(--accent)]">10 free tools · no account needed</p>
        <h1 className="mt-4 text-3xl font-semibold tracking-tight text-[var(--fg)] sm:text-4xl">
          Trading tools for gold and forex
        </h1>
        <p className="mt-3 max-w-2xl text-base leading-7 text-[var(--fg-muted)]">
          Size every trade correctly, know what a losing streak can cost, plan a prop firm challenge and see the news
          before it hits. Every tool works on your phone.
        </p>
        <div className="mt-10">
          <ToolsHubGrid />
        </div>
        <div className="mt-12">
          <RobotCta />
        </div>
      </main>
      <PricingFooter />
    </div>
  );
}
