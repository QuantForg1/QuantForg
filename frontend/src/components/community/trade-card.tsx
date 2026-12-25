import { BadgeCheck, TrendingDown, TrendingUp } from "lucide-react";
import { cn } from "@/lib/utils";

export type SharedTrade = {
  id?: string;
  symbol?: string | null;
  side?: string;
  volume?: number | null;
  open_time?: string | null;
  close_time?: string | null;
  open_price?: number | null;
  close_price?: number | null;
  sl?: number | null;
  tp?: number | null;
  result_pct?: number | null;
  r_multiple?: number | null;
  outcome?: "win" | "loss" | "breakeven";
  account_type?: string;
  verified?: boolean;
};

function fmtPrice(v?: number | null) {
  return v == null ? "–" : v.toLocaleString(undefined, { maximumFractionDigits: 2 });
}

function fmtDate(iso?: string | null) {
  const d = iso ? new Date(iso) : null;
  return d && !Number.isNaN(d.getTime()) ? d.toLocaleDateString(undefined, { month: "short", day: "numeric" }) : "";
}

/** A closed trade shared from the member's journal (percent and R, never money). */
export function TradeCard({ t, compact = false }: { t: SharedTrade; compact?: boolean }) {
  const buy = t.side === "buy";
  const tone = t.outcome === "win" ? "var(--success)" : t.outcome === "loss" ? "var(--danger)" : "var(--fg-muted)";
  const Arrow = buy ? TrendingUp : TrendingDown;
  return (
    <div className="rounded-lg border border-[var(--border)] bg-[var(--bg)]/40 p-3">
      <div className="flex items-center justify-between gap-2">
        <span className="flex min-w-0 items-center gap-2">
          <span
            className={cn(
              "grid size-7 shrink-0 place-items-center rounded-md",
              buy ? "bg-[var(--success)]/15 text-[var(--success)]" : "bg-[var(--danger)]/15 text-[var(--danger)]",
            )}
          >
            <Arrow className="size-4" aria-hidden />
          </span>
          <span className="min-w-0 text-sm">
            <span className="font-semibold text-[var(--fg)]">
              {buy ? "Buy" : "Sell"} {t.symbol ?? ""}
            </span>
            <span className="ml-1.5 text-xs text-[var(--fg-muted)]">
              {t.volume ?? ""} lot · {fmtDate(t.close_time)}
            </span>
          </span>
        </span>
        <span className="shrink-0 text-right">
          <span className="block text-sm font-semibold tabular-nums" style={{ color: tone }}>
            {t.result_pct != null ? `${t.result_pct > 0 ? "+" : ""}${t.result_pct.toFixed(2)}%` : t.outcome}
          </span>
          {t.r_multiple != null ? (
            <span className="text-[11px] tabular-nums text-[var(--fg-muted)]">
              {t.r_multiple > 0 ? "+" : ""}
              {t.r_multiple.toFixed(2)}R
            </span>
          ) : null}
        </span>
      </div>
      {compact ? null : (
        <div className="mt-2.5 grid grid-cols-4 gap-2 text-[11px]">
          {[
            ["Entry", t.open_price],
            ["Exit", t.close_price],
            ["Stop", t.sl],
            ["Target", t.tp],
          ].map(([label, v]) => (
            <span key={String(label)} className="min-w-0">
              <span className="block text-[var(--fg-subtle)]">{label}</span>
              <span className="block truncate tabular-nums text-[var(--fg)]">{fmtPrice(v as number | null)}</span>
            </span>
          ))}
        </div>
      )}
      <p className="mt-2 flex items-center gap-1 text-[10px] text-[var(--fg-subtle)]">
        {t.verified ? (
          <>
            <BadgeCheck className="size-3 text-[var(--accent)]" aria-hidden /> Verified from the broker · {t.account_type} account
          </>
        ) : (
          <>From the member&apos;s journal · not broker-verified</>
        )}
      </p>
    </div>
  );
}
