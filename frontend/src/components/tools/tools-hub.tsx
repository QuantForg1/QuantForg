"use client";

import { ChevronRight } from "lucide-react";
import Link from "next/link";
import { toolHref, useToolChrome } from "@/components/tools/tool-chrome";
import { TOOL_GROUPS, TOOL_ICONS } from "@/components/tools/tool-meta";
import { tool } from "@/lib/tools/catalog";

export function ToolsHubGrid() {
  const chrome = useToolChrome();
  return (
    <div className="space-y-10">
      {TOOL_GROUPS.map((g) => (
        <section key={g.title} aria-labelledby={`grp-${g.hint}`}>
          <div className="mb-4 flex items-baseline justify-between gap-3">
            <h2 id={`grp-${g.hint}`} className="text-lg font-semibold text-[var(--fg)]">
              {g.title}
            </h2>
            <span className="text-xs font-medium uppercase tracking-[0.12em] text-[var(--fg-subtle)]">{g.hint}</span>
          </div>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {g.slugs.map((slug) => {
              const t = tool(slug);
              const Icon = TOOL_ICONS[slug];
              return (
                <Link
                  key={slug}
                  href={toolHref(chrome, slug)}
                  className="group flex items-start gap-3.5 rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-4 transition-[border-color,transform] hover:-translate-y-0.5 hover:border-[var(--accent)] sm:flex-col sm:p-5"
                >
                  <span className="flex size-11 shrink-0 items-center justify-center rounded-xl bg-[var(--accent-soft)] text-[var(--accent)]">
                    {Icon ? <Icon className="size-5" aria-hidden /> : null}
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="block text-[15px] font-semibold text-[var(--fg)]">{t.title}</span>
                    <span className="mt-1 block text-sm leading-6 text-[var(--fg-muted)]">{t.short}</span>
                  </span>
                  <ChevronRight
                    className="mt-3 size-4 shrink-0 text-[var(--fg-subtle)] transition-transform group-hover:translate-x-0.5 sm:hidden"
                    aria-hidden
                  />
                  <span className="mt-auto hidden pt-2 text-sm font-medium text-[var(--accent)] sm:block">Open →</span>
                </Link>
              );
            })}
          </div>
        </section>
      ))}
    </div>
  );
}
