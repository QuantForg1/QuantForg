"use client";

import { CourseCatalog } from "@/components/courses/course-catalog";
import { SiteFooter } from "@/components/marketing/site-footer";
import { SiteHeader } from "@/components/marketing/site-header";

export default function CoursesPage() {
  return (
    <div className="min-h-screen overflow-x-hidden bg-[var(--bg)] text-[var(--fg)]">
      <SiteHeader active="courses" />
      <main id="main-content" className="mx-auto max-w-6xl px-4 py-12 sm:px-6" tabIndex={-1}>
        <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[var(--accent)]">QuantForg Academy</p>
        <h1 className="mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">The Forex Trading Academy</h1>
        <p className="mt-3 max-w-2xl text-base leading-relaxed text-[var(--fg-muted)]">
          A complete path from your first currency pair to professional risk management, gold and automated trading.
          Every lesson has clear explanations, original diagrams, worked examples and practice, with a quiz after each
          lesson and a final exam for your certificate. Free. Education only, not financial advice.
        </p>

        <CourseCatalog />
      </main>
      <SiteFooter />
    </div>
  );
}
