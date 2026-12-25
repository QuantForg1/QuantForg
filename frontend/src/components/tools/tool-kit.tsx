"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import type { ReactNode } from "react";
import { useId } from "react";
import { apiFetch } from "@/lib/api/client";
import type { Rates } from "@/lib/tools/calc";
import { cn } from "@/lib/utils";

export type FxRatesPayload = {
  available: boolean;
  base: string;
  rates: Rates;
  updated?: string;
  source?: string;
};

/** Reference rates (USD base), cached 6 h on the server. */
export function useFxRates() {
  return useQuery({
    queryKey: ["public", "fx-rates"],
    queryFn: () => apiFetch<FxRatesPayload>("/public/market/fx-rates", { auth: false, silent: true }),
    staleTime: 30 * 60_000,
    retry: 1,
  });
}

/** Latest gold price when the public feed has one (null when the market is closed or the feed is down). */
export function useGoldPrice() {
  return useQuery({
    queryKey: ["public", "tools-gold-price"],
    queryFn: async () => {
      const t = await apiFetch<{ tick?: { bid?: number; ask?: number } | null }>(
        "/public/market/tick/XAUUSD",
        { auth: false, silent: true },
      );
      const bid = Number(t?.tick?.bid);
      const ask = Number(t?.tick?.ask);
      if (Number.isFinite(bid) && Number.isFinite(ask) && bid > 0 && ask > 0) return (bid + ask) / 2;
      const c = await apiFetch<{ candles?: { close?: number }[] }>(
        "/public/market/candles/XAUUSD?timeframe=H1&count=2",
        { auth: false, silent: true },
      );
      const last = Number(c?.candles?.at(-1)?.close);
      return Number.isFinite(last) && last > 0 ? last : null;
    },
    staleTime: 60_000,
    retry: 0,
  });
}

export function money(v: number | null | undefined, ccy: string, digits = 2): string {
  if (v == null || !Number.isFinite(v)) return "—";
  try {
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: ccy,
      maximumFractionDigits: digits,
      minimumFractionDigits: Math.min(digits, 2),
    }).format(v);
  } catch {
    return `${v.toFixed(digits)} ${ccy}`;
  }
}

export function num(v: number | null | undefined, digits = 2): string {
  if (v == null || !Number.isFinite(v)) return "—";
  return new Intl.NumberFormat("en-US", { maximumFractionDigits: digits, minimumFractionDigits: 0 }).format(v);
}

const fieldBox =
  "h-11 w-full min-w-0 rounded-[var(--radius-sm)] border border-[var(--border)] bg-[var(--bg-elevated)] px-3 text-base text-[var(--fg)] transition-[border-color,box-shadow] hover:border-[var(--border-strong)] focus-visible:border-[var(--accent)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)] sm:h-10 sm:text-sm";

export function NumField({
  label,
  value,
  onChange,
  suffix,
  hint,
  step = "any",
  min = 0,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  suffix?: string;
  hint?: string;
  step?: string;
  min?: number;
}) {
  const id = useId();
  return (
    <label htmlFor={id} className="flex min-w-0 flex-col gap-1.5">
      <span className="text-xs font-medium text-[var(--fg-muted)]">{label}</span>
      <span className="relative flex items-center">
        <input
          id={id}
          type="number"
          inputMode="decimal"
          step={step}
          min={min}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          className={cn(fieldBox, suffix && "pr-14")}
        />
        {suffix ? (
          <span className="pointer-events-none absolute right-3 text-xs text-[var(--fg-subtle)]">{suffix}</span>
        ) : null}
      </span>
      {hint ? <span className="text-[11px] leading-4 text-[var(--fg-subtle)]">{hint}</span> : null}
    </label>
  );
}

export function SelectField({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  options: { value: string; label: string }[];
}) {
  const id = useId();
  return (
    <label htmlFor={id} className="flex min-w-0 flex-col gap-1.5">
      <span className="text-xs font-medium text-[var(--fg-muted)]">{label}</span>
      <select id={id} value={value} onChange={(e) => onChange(e.target.value)} className={cn(fieldBox, "pr-8")}>
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
    </label>
  );
}

export function Segmented<T extends string>({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: T;
  onChange: (v: T) => void;
  options: { value: T; label: string }[];
}) {
  return (
    <div className="flex min-w-0 flex-col gap-1.5">
      <span className="text-xs font-medium text-[var(--fg-muted)]">{label}</span>
      <div role="radiogroup" aria-label={label} className="grid auto-cols-fr grid-flow-col gap-1 rounded-[var(--radius-sm)] border border-[var(--border)] bg-[var(--bg-elevated)] p-1">
        {options.map((o) => (
          <button
            key={o.value}
            type="button"
            role="radio"
            aria-checked={value === o.value}
            onClick={() => onChange(o.value)}
            className={cn(
              "h-9 rounded-[calc(var(--radius-sm)-2px)] text-sm font-medium transition-colors",
              value === o.value
                ? "bg-[var(--accent)] text-[var(--accent-fg)]"
                : "text-[var(--fg-muted)] hover:bg-[var(--surface-2)] hover:text-[var(--fg)]",
            )}
          >
            {o.label}
          </button>
        ))}
      </div>
    </div>
  );
}

export function Stat({
  label,
  value,
  note,
  tone = "default",
  big = false,
}: {
  label: string;
  value: ReactNode;
  note?: ReactNode;
  tone?: "default" | "good" | "warn" | "bad";
  big?: boolean;
}) {
  const color =
    tone === "good"
      ? "text-[var(--success)]"
      : tone === "warn"
        ? "text-[var(--warning)]"
        : tone === "bad"
          ? "text-[var(--danger)]"
          : "text-[var(--fg)]";
  return (
    <div className="min-w-0 rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--surface-2)] p-4">
      <p className="text-xs font-medium uppercase tracking-wide text-[var(--fg-subtle)]">{label}</p>
      <p className={cn("mt-1 font-semibold tabular-nums", big ? "text-3xl" : "text-xl", color)}>{value}</p>
      {note ? <p className="mt-1 text-xs leading-5 text-[var(--fg-muted)]">{note}</p> : null}
    </div>
  );
}

export function Panel({ title, children, className }: { title?: string; children: ReactNode; className?: string }) {
  return (
    <section
      className={cn(
        "min-w-0 rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-5 sm:p-6",
        className,
      )}
    >
      {title ? <h2 className="mb-4 text-base font-semibold text-[var(--fg)]">{title}</h2> : null}
      {children}
    </section>
  );
}

export function RatesNote({ fx }: { fx: FxRatesPayload | undefined }) {
  if (!fx) return null;
  if (!fx.available)
    return (
      <p className="text-xs text-[var(--fg-subtle)]">
        Reference exchange rates are unavailable right now. USD values are exact; other currencies are not shown.
      </p>
    );
  return (
    <p className="text-xs text-[var(--fg-subtle)]">
      Conversions use daily reference rates from {fx.source}
      {fx.updated ? ` (${fx.updated.replace(" +0000", " UTC")})` : ""}. Your broker&apos;s prices can differ slightly.
    </p>
  );
}

export function RobotCta() {
  return (
    <div className="flex flex-col items-start gap-3 rounded-[var(--radius-os)] border border-[var(--border)] bg-[color-mix(in_srgb,var(--accent)_8%,transparent)] p-5 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <p className="text-sm font-semibold text-[var(--fg)]">Let the robot do the sizing for you</p>
        <p className="mt-1 text-sm text-[var(--fg-muted)]">
          QuantForg sizes every gold trade at your risk %, with a daily stop and a pause after losses.
        </p>
      </div>
      <div className="flex flex-wrap gap-2">
        <Link href="/register" className="qf-btn-primary inline-flex h-10 items-center rounded-[var(--radius-sm)] px-4 text-sm font-medium">
          Create a free account
        </Link>
        <Link
          href="/track-record"
          className="inline-flex h-10 items-center rounded-[var(--radius-sm)] border border-[var(--border)] px-4 text-sm font-medium text-[var(--fg)] hover:bg-[var(--surface-2)]"
        >
          See the track record
        </Link>
      </div>
    </div>
  );
}
