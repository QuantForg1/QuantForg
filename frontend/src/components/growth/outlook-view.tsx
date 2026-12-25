"use client";

import { useState } from "react";
import { cn } from "@/lib/utils";

export type OutlookPart = {
  summary: string;
  levels?: { label: string; price: number | string }[];
  scenarios?: string[];
  events?: string[];
  risk?: string;
};
export type Outlook = { week: string; generated_at: string; price: number | null; en: OutlookPart; rw: OutlookPart | null };

export function OutlookView({ o, compact = false }: { o: Outlook; compact?: boolean }) {
  const [lang, setLang] = useState<"en" | "rw">("en");
  const p = lang === "rw" && o.rw ? o.rw : o.en;
  return (
    <article className="rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-5 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs font-medium uppercase tracking-[0.12em] text-[var(--accent)]">Week of {o.week}</p>
          {o.price ? <p className="mt-1 text-sm text-[var(--fg-muted)]">Gold at writing: {Number(o.price).toFixed(2)}</p> : null}
        </div>
        {o.rw ? (
          <div role="radiogroup" aria-label="Language" className="flex rounded-full border border-[var(--border)] p-0.5 text-xs">
            {(["en", "rw"] as const).map((l) => (
              <button
                key={l}
                role="radio"
                aria-checked={lang === l}
                onClick={() => setLang(l)}
                className={cn(
                  "h-8 rounded-full px-3 font-medium",
                  lang === l ? "bg-[var(--accent)] text-[var(--accent-fg)]" : "text-[var(--fg-muted)]",
                )}
              >
                {l === "en" ? "English" : "Kinyarwanda"}
              </button>
            ))}
          </div>
        ) : null}
      </div>
      <p className="mt-4 text-base leading-7 text-[var(--fg)]">{p.summary}</p>
      <div className={cn("mt-5 grid gap-5", !compact && "md:grid-cols-2")}>
        {p.levels?.length ? (
          <section>
            <h3 className="text-sm font-semibold text-[var(--fg)]">{lang === "rw" ? "Ibiciro by'ingenzi" : "Key levels"}</h3>
            <ul className="mt-2 divide-y divide-[var(--border)] rounded-[var(--radius-sm)] border border-[var(--border)]">
              {p.levels.map((lv) => (
                <li key={`${lv.label}-${lv.price}`} className="flex items-center justify-between px-3 py-2 text-sm">
                  <span className="text-[var(--fg-muted)]">{lv.label}</span>
                  <span className="font-semibold tabular-nums text-[var(--fg)]">{lv.price}</span>
                </li>
              ))}
            </ul>
          </section>
        ) : null}
        {p.scenarios?.length ? (
          <section>
            <h3 className="text-sm font-semibold text-[var(--fg)]">{lang === "rw" ? "Ibishoboka" : "Scenarios"}</h3>
            <ul className="mt-2 space-y-2 text-sm leading-6 text-[var(--fg-muted)]">
              {p.scenarios.map((s) => (
                <li key={s} className="flex gap-2">
                  <span className="mt-2 size-1.5 shrink-0 rounded-full bg-[var(--accent)]" aria-hidden />
                  {s}
                </li>
              ))}
            </ul>
          </section>
        ) : null}
        {p.events?.length ? (
          <section>
            <h3 className="text-sm font-semibold text-[var(--fg)]">{lang === "rw" ? "Amakuru y'iki cyumweru" : "This week's events"}</h3>
            <ul className="mt-2 space-y-1.5 text-sm text-[var(--fg-muted)]">
              {p.events.map((e) => (
                <li key={e}>• {e}</li>
              ))}
            </ul>
          </section>
        ) : null}
        {p.risk ? (
          <section className="rounded-[var(--radius-sm)] border border-[color-mix(in_srgb,var(--warning)_40%,transparent)] bg-[var(--warning-soft)] p-3 text-sm leading-6 text-[var(--fg)]">
            {p.risk}
          </section>
        ) : null}
      </div>
    </article>
  );
}
