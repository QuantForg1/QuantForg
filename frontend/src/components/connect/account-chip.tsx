"use client";

import type { ConnectAccount } from "@/lib/connect/api";
import { cn } from "@/lib/utils";

export function AccountChip({ a }: { a: ConnectAccount }) {
  return (
    <span className="inline-flex items-center gap-1.5">
      {a.source === "ea" || a.source === "direct" ? (
        <span aria-label={a.online ? "Syncing" : "Offline"} className={cn("h-2 w-2 rounded-full", a.online ? "bg-[var(--success)]" : "bg-[var(--fg-subtle)]")} />
      ) : null}
      {a.label}
      {a.trade_mode ? <span className="text-[10px] uppercase text-[var(--fg-subtle)]">{a.trade_mode}</span> : null}
    </span>
  );
}

