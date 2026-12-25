import type { Metadata } from "next";
import Link from "next/link";
import { CompetitionRules, CompetitionSummary, Leaderboard } from "@/components/growth/leaderboard";
import { PricingFooter, pricingBtnPrimary, pricingBtnSecondary } from "@/components/pricing/marketing-chrome";
import { SiteHeader } from "@/components/marketing/site-header";
import { fetchPublicCompetition, monthLabel } from "@/lib/growth/api";

export const revalidate = 300;

export const metadata: Metadata = {
  title: "Monthly demo trading competition · QuantForg",
  description:
    "A free monthly trading competition on demo accounts. Link any MT5 demo account, trade for the month and climb the live leaderboard. No deposit needed.",
  alternates: { canonical: "/competition" },
  robots: { index: true, follow: true },
};

export default async function CompetitionPage() {
  const c = await fetchPublicCompetition();
  return (
    <div className="min-h-dvh">
      <SiteHeader active="competition" />
      <main className="mx-auto w-full max-w-5xl px-4 pb-20 pt-10 sm:px-6 sm:pt-14">
        <p className="text-sm font-medium text-[var(--accent)]">Free · demo accounts only</p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight text-[var(--fg)] sm:text-4xl">
          Monthly demo trading competition
        </h1>
        <p className="mt-3 max-w-2xl text-base leading-7 text-[var(--fg-muted)]">
          Trade a demo account for one month and see how you rank against other traders. No money at risk, no
          deposit, any MT5 broker. The best traders each month win free months of QuantForg.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Link href="/competitions" className={pricingBtnPrimary}>
            {c && !c.open_for_entries && c.live ? "Get ready for next month" : "Join this month"}
          </Link>
          <Link href="/tools" className={pricingBtnSecondary}>
            Free trading tools
          </Link>
        </div>

        {c && !c.open_for_entries && c.live ? (
          <p className="mt-6 rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] px-4 py-3 text-sm text-[var(--fg-muted)]">
            Entries for {monthLabel(c.month)} are closed. The next competition opens on the 1st: link a demo account now
            so you are ready.
          </p>
        ) : null}
        {c ? (
          <>
            <section className="mt-10" aria-labelledby="board">
              <h2 id="board" className="sr-only">
                Leaderboard for {monthLabel(c.month)}
              </h2>
              <CompetitionSummary c={c} />
              <div className="mt-4">
                <Leaderboard c={c} />
              </div>
            </section>
            <section className="mt-12 grid gap-8 lg:grid-cols-2" aria-labelledby="rules">
              <div>
                <h2 id="rules" className="text-xl font-semibold text-[var(--fg)]">
                  Rules
                </h2>
                <div className="mt-4">
                  <CompetitionRules c={c} />
                </div>
              </div>
              <div>
                <h2 className="text-xl font-semibold text-[var(--fg)]">How to join</h2>
                <ol className="mt-4 space-y-3 text-sm leading-6 text-[var(--fg-muted)]">
                  <li>
                    <span className="font-semibold text-[var(--fg)]">1. Create a free account.</span> Sign up on
                    QuantForg. It takes a minute.
                  </li>
                  <li>
                    <span className="font-semibold text-[var(--fg)]">2. Link a demo account.</span> Open My journal,
                    choose Link account and add the read-only QuantForg Connect app to your MT5 demo account.
                  </li>
                  <li>
                    <span className="font-semibold text-[var(--fg)]">3. Join and trade.</span> Pick a display name on
                    the Competition page and trade as you normally would. The board updates every few minutes.
                  </li>
                </ol>
                <p className="mt-4 text-xs leading-5 text-[var(--fg-subtle)]">
                  Demo results do not predict real trading results. Only your display name, return, number of trades
                  and drawdown are shown publicly.
                </p>
              </div>
            </section>
          </>
        ) : (
          <p className="mt-10 rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-6 text-sm text-[var(--fg-muted)]">
            The leaderboard is loading slowly right now. Please refresh in a minute.
          </p>
        )}
      </main>
      <PricingFooter />
    </div>
  );
}
