"use client";

import { ChevronDown, ChevronRight } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";
import { PricingFooter, PricingHeader } from "@/components/pricing/marketing-chrome";
import { toolHref, useToolChrome } from "@/components/tools/tool-chrome";
import { TOOL_ICONS } from "@/components/tools/tool-meta";
import { RobotCta } from "@/components/tools/tool-kit";
import { TOOLS } from "@/lib/tools/catalog";

function Faq({ faq }: { faq: { q: string; a: string }[] }) {
  if (!faq.length) return null;
  return (
    <section className="mt-12" aria-labelledby="tool-faq">
      <h2 id="tool-faq" className="text-lg font-semibold text-[var(--fg)]">
        Questions traders ask
      </h2>
      <div className="mt-4 divide-y divide-[var(--border)] overflow-hidden rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)]">
        {faq.map((f) => (
          <details key={f.q} className="group">
            <summary className="flex cursor-pointer list-none items-center justify-between gap-4 px-5 py-4 text-sm font-medium text-[var(--fg)] marker:hidden hover:bg-[var(--surface-2)] [&::-webkit-details-marker]:hidden">
              <span>{f.q}</span>
              <ChevronDown className="size-4 shrink-0 text-[var(--fg-subtle)] transition-transform group-open:rotate-180" aria-hidden />
            </summary>
            <p className="px-5 pb-4 text-sm leading-6 text-[var(--fg-muted)]">{f.a}</p>
          </details>
        ))}
      </div>
    </section>
  );
}

function Related({ slug }: { slug: string }) {
  const chrome = useToolChrome();
  const related = TOOLS.filter((t) => t.slug !== slug).slice(0, 4);
  return (
    <section className="mt-12" aria-labelledby="tool-related">
      <h2 id="tool-related" className="text-lg font-semibold text-[var(--fg)]">
        More tools
      </h2>
      <div className="mt-4 grid gap-3 sm:grid-cols-2">
        {related.map((t) => {
          const Icon = TOOL_ICONS[t.slug];
          return (
            <Link
              key={t.slug}
              href={toolHref(chrome, t.slug)}
              className="group flex items-center gap-3 rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-4 transition-colors hover:border-[var(--accent)]"
            >
              {Icon ? (
                <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-[var(--accent-soft)] text-[var(--accent)]">
                  <Icon className="size-5" aria-hidden />
                </span>
              ) : null}
              <span className="min-w-0 flex-1">
                <span className="block text-sm font-semibold text-[var(--fg)]">{t.title}</span>
                <span className="mt-0.5 block text-sm leading-5 text-[var(--fg-muted)]">{t.short}</span>
              </span>
              <ChevronRight className="size-4 shrink-0 text-[var(--fg-subtle)] transition-transform group-hover:translate-x-0.5" aria-hidden />
            </Link>
          );
        })}
      </div>
    </section>
  );
}

function Disclaimer() {
  return (
    <p className="mt-10 text-xs leading-5 text-[var(--fg-subtle)]">
      These tools are for education and planning. Trading leveraged products carries a high risk of loss; most retail
      accounts lose money. Results from simulations are not a promise of future results.
    </p>
  );
}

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
  const chrome = useToolChrome();
  const Icon = TOOL_ICONS[slug];
  const ld = faq.length
    ? {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        mainEntity: faq.map((f) => ({ "@type": "Question", name: f.q, acceptedAnswer: { "@type": "Answer", text: f.a } })),
      }
    : null;

  const heading = (
    <>
      <nav aria-label="Breadcrumb" className="mb-4 flex items-center gap-1.5 text-xs text-[var(--fg-subtle)]">
        <Link href={toolHref(chrome)} className="hover:text-[var(--fg)]">
          {chrome === "app" ? "Trading tools" : "Free tools"}
        </Link>
        <ChevronRight className="size-3" aria-hidden />
        <span className="truncate text-[var(--fg-muted)]">{title}</span>
      </nav>
      <div className="flex items-start gap-4">
        {Icon ? (
          <span className="hidden size-12 shrink-0 items-center justify-center rounded-2xl border border-[color-mix(in_srgb,var(--accent)_30%,transparent)] bg-[var(--accent-soft)] text-[var(--accent)] sm:flex">
            <Icon className="size-6" aria-hidden />
          </span>
        ) : null}
        <div className="min-w-0">
          <h1 className="text-[1.75rem] font-semibold leading-tight tracking-tight text-[var(--fg)] sm:text-4xl">{title}</h1>
          <p className="mt-3 max-w-2xl text-[15px] leading-7 text-[var(--fg-muted)] sm:text-base">{intro}</p>
        </div>
      </div>
    </>
  );

  if (chrome === "app") {
    return (
      <div className="mx-auto w-full max-w-5xl pb-16">
        {heading}
        <div className="mt-8 space-y-6">{children}</div>
        <Faq faq={faq} />
        <Related slug={slug} />
        <Disclaimer />
      </div>
    );
  }

  return (
    <div className="min-h-dvh">
      <PricingHeader active="tools" />
      <main className="mx-auto w-full max-w-5xl px-4 pb-20 pt-8 sm:px-6 sm:pt-12">
        {heading}
        <div className="mt-8 space-y-6">{children}</div>
        <Faq faq={faq} />
        <div className="mt-12">
          <RobotCta />
        </div>
        <Related slug={slug} />
        <Disclaimer />
      </main>
      <PricingFooter />
      {ld ? <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(ld) }} /> : null}
    </div>
  );
}
