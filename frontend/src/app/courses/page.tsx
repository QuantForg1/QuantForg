"use client";

import { CourseCatalog } from "@/components/courses/course-catalog";
import { SiteFooter } from "@/components/marketing/site-footer";
import { SiteHeader } from "@/components/marketing/site-header";

export default function CoursesPage() {
  return (
    <div className="min-h-screen overflow-x-hidden bg-[var(--bg)] text-[var(--fg)]">
      <SiteHeader active="courses" />
      <main id="main-content" className="mx-auto max-w-5xl px-4 py-12 sm:px-6" tabIndex={-1}>
        <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[var(--accent)]">QuantForg Academy</p>
        <h1 className="mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">Learn gold trading, step by step</h1>
        <p className="mt-3 max-w-2xl text-base leading-relaxed text-[var(--fg-muted)]">
          Free, short lessons on risk, gold, trading psychology, prop firm challenges and avoiding scams, with a quiz
          after each lesson and a certificate at the end. Education only: nothing here is financial advice or a
          promise of profit.
        </p>

        <div className="mt-8">
          <CourseCatalog />
        </div>
      </main>
      <SiteFooter />
    </div>
  );
}
