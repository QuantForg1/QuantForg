"use client";

/** $1,250 under $10k, $12.5k under $1M, $1.25M above: never "$1k $1k $1k". */
function formatEquityTick(v: number): string {
  const a = Math.abs(v);
  if (a < 10_000) return `$${Math.round(v).toLocaleString("en-US")}`;
  if (a < 1_000_000) return `$${(v / 1000).toFixed(a < 100_000 ? 1 : 0)}k`;
  return `$${(v / 1_000_000).toFixed(2)}M`;
}

import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

/**
 * Real equity only. Never fabricate a curve when history is missing.
 */
export function EquityChart({
  data,
  emptyLabel = "No equity history yet",
  color = "var(--accent)",
}: {
  data?: { t: string; equity: number }[];
  emptyLabel?: string;
  color?: string;
}) {
  if (!data || data.length === 0) {
    return (
      <div
        className="flex h-64 flex-col items-center justify-center gap-2 text-center"
        role="img"
        aria-label={emptyLabel}
      >
        <p className="qf-heading text-[var(--fg)]">{emptyLabel}</p>
        <p className="qf-caption max-w-xs">
          Connect a live session. Equity appears when the book records history.
        </p>
      </div>
    );
  }

  return (
    <div className="h-64 w-full" role="img" aria-label="Equity curve chart">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
          <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" vertical={false} />
          <XAxis
            dataKey="t"
            stroke="var(--fg-subtle)"
            fontSize={11}
            tickLine={false}
            axisLine={false}
          />
          <YAxis
            stroke="var(--fg-subtle)"
            fontSize={11}
            tickLine={false}
            axisLine={false}
            width={56}
            tickFormatter={formatEquityTick}
            className="tabular"
          />
          <Tooltip
            contentStyle={{
              background: "var(--surface)",
              border: "1px solid var(--border)",
              borderRadius: 6,
            }}
            labelStyle={{ color: "var(--fg-muted)" }}
          />
          <Area
            type="monotone"
            dataKey="equity"
            stroke={color}
            fill="var(--accent-soft)"
            strokeWidth={1.75}
            isAnimationActive={false}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
