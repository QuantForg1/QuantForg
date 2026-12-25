"use client";

import { ChevronLeft, ChevronRight } from "lucide-react";
import { useMemo, useState } from "react";
import { fmtMoney } from "@/lib/connect/api";
import { cn } from "@/lib/utils";

/** Cumulative net P/L line (account currency). */
export function EquityCurve({ points, ccy }: { points: { t: string; v: number }[]; ccy?: string | null }) {
  const W = 760;
  const H = 220;
  const pad = { l: 8, r: 8, t: 24, b: 22 };
  const data = useMemo(() => [{ t: points[0]?.t ?? "", v: 0 }, ...points], [points]);
  if (points.length < 2) {
    return (
      <div className="flex h-[220px] items-center justify-center text-sm text-[var(--fg-muted)]">
        The curve appears after two closed trades.
      </div>
    );
  }
  const vals = data.map((d) => d.v);
  const lo = Math.min(0, ...vals);
  const hi = Math.max(0, ...vals);
  const span = hi - lo || 1;
  const x = (i: number) => pad.l + (i / (data.length - 1)) * (W - pad.l - pad.r);
  const y = (v: number) => pad.t + (1 - (v - lo) / span) * (H - pad.t - pad.b);
  const line = data.map((d, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(d.v).toFixed(1)}`).join(" ");
  const area = `${line} L${x(data.length - 1).toFixed(1)} ${y(0).toFixed(1)} L${x(0).toFixed(1)} ${y(0).toFixed(1)} Z`;
  const last = data.at(-1)?.v ?? 0;
  const color = last >= 0 ? "var(--success)" : "var(--danger)";
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="h-auto w-full" role="img" aria-label={`Cumulative result ${fmtMoney(last, ccy)}`}>
      <line x1={pad.l} x2={W - pad.r} y1={y(0)} y2={y(0)} stroke="var(--border-strong, var(--border))" strokeDasharray="4 4" />
      <path d={area} fill={color} fillOpacity={0.12} />
      <path d={line} fill="none" stroke={color} strokeWidth={2} strokeLinejoin="round" />
      <text x={pad.l} y={H - 6} fontSize={11} fill="var(--fg-subtle)">
        {data[1]?.t.slice(0, 10)}
      </text>
      <text x={W - pad.r} y={H - 6} fontSize={11} fill="var(--fg-subtle)" textAnchor="end">
        {data.at(-1)?.t.slice(0, 10)}
      </text>
      <text x={W - pad.r} y={12} fontSize={12} fontWeight={600} fill={color} textAnchor="end">
        {fmtMoney(last, ccy)}
      </text>
    </svg>
  );
}

const WEEK = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

/** Month grid of daily net results. */
export function PnlCalendar({ daily, ccy }: { daily: { date: string; net: number }[]; ccy?: string | null }) {
  const byDate = useMemo(() => new Map(daily.map((d) => [d.date, d.net])), [daily]);
  const latest = daily.at(-1)?.date ?? new Date().toISOString().slice(0, 10);
  const [ym, setYm] = useState(latest.slice(0, 7));
  const [y, m] = ym.split("-").map(Number);
  const first = new Date(Date.UTC(y, m - 1, 1));
  const days = new Date(Date.UTC(y, m, 0)).getUTCDate();
  const lead = (first.getUTCDay() + 6) % 7;
  const cells: ({ day: number; date: string; net: number | undefined } | null)[] = [
    ...Array.from({ length: lead }, () => null),
    ...Array.from({ length: days }, (_, i) => {
      const date = `${ym}-${String(i + 1).padStart(2, "0")}`;
      return { day: i + 1, date, net: byDate.get(date) };
    }),
  ];
  const monthNet = cells.reduce((s, c) => s + (c?.net ?? 0), 0);
  const maxAbs = Math.max(1, ...cells.map((c) => Math.abs(c?.net ?? 0)));
  const shift = (k: number) => {
    const d = new Date(Date.UTC(y, m - 1 + k, 1));
    setYm(`${d.getUTCFullYear()}-${String(d.getUTCMonth() + 1).padStart(2, "0")}`);
  };
  const label = first.toLocaleString("en-US", { month: "long", year: "numeric", timeZone: "UTC" });
  return (
    <div>
      <div className="mb-3 flex items-center justify-between gap-2">
        <button type="button" onClick={() => shift(-1)} aria-label="Previous month" className="inline-flex h-9 w-9 items-center justify-center rounded-[var(--radius-sm)] border border-[var(--border)] hover:bg-[var(--surface-2)]">
          <ChevronLeft className="h-4 w-4" aria-hidden />
        </button>
        <div className="text-center">
          <p className="text-sm font-semibold text-[var(--fg)]">{label}</p>
          <p className={cn("text-xs font-medium tabular-nums", monthNet > 0 ? "text-[var(--success)]" : monthNet < 0 ? "text-[var(--danger)]" : "text-[var(--fg-muted)]")}>
            {monthNet ? fmtMoney(monthNet, ccy) : "No trades"}
          </p>
        </div>
        <button type="button" onClick={() => shift(1)} aria-label="Next month" className="inline-flex h-9 w-9 items-center justify-center rounded-[var(--radius-sm)] border border-[var(--border)] hover:bg-[var(--surface-2)]">
          <ChevronRight className="h-4 w-4" aria-hidden />
        </button>
      </div>
      <div className="grid grid-cols-7 gap-1 text-center text-[10px] font-medium uppercase tracking-wide text-[var(--fg-subtle)]">
        {WEEK.map((w) => (
          <div key={w} className="py-1">
            {w}
          </div>
        ))}
      </div>
      <div className="grid grid-cols-7 gap-1">
        {cells.map((c, i) =>
          c ? (
            <div
              key={c.date}
              title={c.net != null ? `${c.date}: ${fmtMoney(c.net, ccy)}` : c.date}
              className="flex aspect-square min-w-0 flex-col justify-between rounded-[6px] border border-[var(--border)] p-1 text-left"
              style={
                c.net
                  ? {
                      background: `color-mix(in srgb, ${c.net > 0 ? "var(--success)" : "var(--danger)"} ${Math.round(12 + 38 * (Math.abs(c.net) / maxAbs))}%, transparent)`,
                    }
                  : undefined
              }
            >
              <span className="text-[10px] text-[var(--fg-muted)]">{c.day}</span>
              {c.net ? (
                <span className="truncate text-[10px] font-semibold tabular-nums text-[var(--fg)] sm:text-[11px]">
                  {Math.abs(c.net) >= 1000 ? `${(c.net / 1000).toFixed(1)}k` : c.net.toFixed(0)}
                </span>
              ) : null}
            </div>
          ) : (
            <div key={`e-${i}`} />
          ),
        )}
      </div>
    </div>
  );
}

/** Horizontal bars of net result per group. */
export function GroupBars({
  rows,
  ccy,
}: {
  rows: { key: string; trades: number; net: number; win_rate: number }[];
  ccy?: string | null;
}) {
  const max = Math.max(1, ...rows.map((r) => Math.abs(r.net)));
  if (!rows.length) return <p className="text-sm text-[var(--fg-muted)]">No trades yet.</p>;
  return (
    <ul className="space-y-3">
      {rows.map((r) => (
        <li key={r.key} className="text-sm">
          <div className="flex items-baseline justify-between gap-3">
            <span className="min-w-0 truncate text-[var(--fg)]" title={r.key}>
              {r.key}
            </span>
            <span className="shrink-0 text-xs tabular-nums text-[var(--fg-muted)]">
              <span className={cn("font-semibold", r.net >= 0 ? "text-[var(--success)]" : "text-[var(--danger)]")}>{fmtMoney(r.net, ccy)}</span>
              {" · "}
              {r.trades} trade{r.trades === 1 ? "" : "s"} · {r.win_rate}% won
            </span>
          </div>
          <div className="relative mt-1.5 h-1.5 rounded-full bg-[var(--surface-2)]">
            <span
              className="absolute inset-y-0 left-0 rounded-full"
              style={{ width: `${Math.max(2, (100 * Math.abs(r.net)) / max)}%`, background: r.net >= 0 ? "var(--success)" : "var(--danger)" }}
            />
          </div>
        </li>
      ))}
    </ul>
  );
}
