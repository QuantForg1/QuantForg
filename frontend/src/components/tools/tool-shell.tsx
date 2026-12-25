"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import { PricingFooter, PricingHeader } from "@/components/pricing/marketing-chrome";
import { RobotCta } from "@/components/tools/tool-kit";
import { TOOLS } from "@/lib/tools/catalog";

export function ToolShell({
  slug,
  title,
  intro,
  children,
  faq = [],
}: {
  slug: string;
  title: string;
  intro: string;
  children: ReactNode;
  faq?: { q: string; a: string }[];
}) {
  const related = TOOLS.filter((t) => t.slug !== slug).slice(0, 4);
  const ld = faq.length
    ? {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        mainEntity: faq.map((f) => ({ "@type": "Question", name: f.q, acceptedAnswer: { "@type": "Answer", text: f.a } })),
      }
    : null;
  return (
    <div className="min-h-dvh">
      <PricingHeader active="tools" />
      <main className="mx-auto w-full max-w-5xl px-4 pb-20 pt-8 sm:px-6 sm:pt-12">
        <nav aria-label="Breadcrumb" className="mb-4 text-xs text-[var(--fg-subtle)]">
          <Link href="/tools" className="hover:text-[var(--fg)]">
            Free tools
          </Link>
          <span className="mx-1.5">/</span>
          <span className="text-[var(--fg-muted)]">{title}</span>
        </nav>
        <h1 className="text-3xl font-semibold tracking-tight text-[var(--fg)] sm:text-4xl">{title}</h1>
        <p className="mt-3 max-w-2xl text-base leading-7 text-[var(--fg-muted)]">{intro}</p>
        <div className="mt-8 space-y-6">{children}</div>

        {faq.length ? (
          <section className="mt-12">
            <h2 className="text-lg font-semibold text-[var(--fg)]">Questions traders ask</h2>
            <div className="mt-4 divide-y divide-[var(--border)] rounded-[var(--radius-os)] border border-[var(--border)]">
              {faq.map((f) => (
                <details key={f.q} className="group px-5 py-4">
                  <summary className="cursor-pointer list-none text-sm font-medium text-[var(--fg)] marker:hidden">
                    {f.q}
                  </summary>
                  <p className="mt-2 text-sm leading-6 text-[var(--fg-muted)]">{f.a}</p>
                </details>
              ))}
            </div>
          </section>
        ) : null}

        <div className="mt-12">
          <RobotCta />
        </div>

        <section className="mt-12">
          <h2 className="text-lg font-semibold text-[var(--fg)]">More free tools</h2>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            {related.map((t) => (
              <Link
                key={t.slug}
                href={`/tools/${t.slug}`}
                className="rounded-[var(--radius-os)] border border-[var(--border)] p-4 transition-colors hover:border-[var(--border-strong)] hover:bg-[var(--surface-2)]"
              >
                <p className="text-sm font-semibold text-[var(--fg)]">{t.title}</p>
                <p className="mt-1 text-sm text-[var(--fg-muted)]">{t.short}</p>
              </Link>
            ))}
          </div>
        </section>
        <p className="mt-10 text-xs leading-5 text-[var(--fg-subtle)]">
          These tools are for education and planning. Trading leveraged products carries a high risk of loss; most
          retail accounts lose money. Results from simulations are not a promise of future results.
        </p>
      </main>
      <PricingFooter />
      {ld ? (
        <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(ld) }} />
      ) : null}
    </div>
  );
}
