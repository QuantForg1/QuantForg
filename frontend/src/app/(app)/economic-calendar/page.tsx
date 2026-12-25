"use client";

import { Calendar } from "lucide-react";
import { EconomicCalendarView } from "@/components/tools/sessions-calendar";

export default function EconomicCalendarPage() {
  return (
    <div className="qf-desk mx-auto w-full min-w-0 max-w-6xl">
      <header className="mb-6 flex items-start gap-3">
        <span className="mt-1 inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-[var(--radius-sm)] bg-[var(--surface-2)] text-[var(--accent)]">
          <Calendar className="h-5 w-5" aria-hidden />
        </span>
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-[var(--fg)]">Economic calendar</h1>
          <p className="mt-1 text-sm text-[var(--fg-muted)]">
            This week&apos;s scheduled releases in your time zone. High-impact events can move gold fast and widen spreads.
          </p>
        </div>
      </header>
      <div className="rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-4 sm:p-6">
        <EconomicCalendarView showAlertsLink />
      </div>
    </div>
  );
}
