"use client";

import type { LucideIcon } from "lucide-react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { cn } from "@/lib/utils";

export type HubTab = { id: string; label: string; icon: LucideIcon };

/** Tabs kept in ?tab= so each tab has its own link and the back button works. */
export function useHubTab(tabs: HubTab[]): [string, (id: string) => void] {
  const params = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();
  const raw = params.get("tab");
  const current = tabs.some((t) => t.id === raw) ? (raw as string) : tabs[0].id;
  const set = (id: string) => {
    const q = id === tabs[0].id ? "" : `?tab=${id}`;
    router.replace(`${pathname}${q}`, { scroll: false });
  };
  return [current, set];
}

export function HubTabs({ tabs, current, onChange }: { tabs: HubTab[]; current: string; onChange: (id: string) => void }) {
  return (
    <div
      role="tablist"
      aria-label="Sections"
      className="sticky top-0 z-10 -mx-1 flex w-full gap-1 overflow-x-auto sm:w-fit rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-solid)] p-1 backdrop-blur-xl [scrollbar-width:none]"
    >
      {tabs.map((t) => {
        const on = t.id === current;
        return (
          <button
            key={t.id}
            role="tab"
            aria-selected={on}
            onClick={() => onChange(t.id)}
            className={cn(
              "inline-flex h-11 min-w-max flex-1 sm:flex-none items-center justify-center gap-2 rounded-[calc(var(--radius-os)-4px)] px-4 text-sm font-medium transition-colors",
              on ? "bg-[var(--accent)] text-[var(--accent-fg)]" : "text-[var(--fg-muted)] hover:bg-[var(--surface-2)] hover:text-[var(--fg)]",
            )}
          >
            <t.icon className="size-4 shrink-0" aria-hidden />
            {t.label}
          </button>
        );
      })}
    </div>
  );
}
