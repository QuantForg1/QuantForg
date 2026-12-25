import { BadgeCheck, CalendarDays, FileText, Flame, ShieldCheck } from "lucide-react";
import { UserAvatar } from "@/components/profile/user-avatar";
import { pctText, type PublicTrader } from "@/lib/traders/api";

function Curve({ points }: { points: { t: string; v: number }[] }) {
  if (points.length < 2) {
    return <p className="py-10 text-center text-sm text-[var(--fg-muted)]">Not enough closed trades to draw a curve yet.</p>;
  }
  const W = 640;
  const H = 180;
  const vals = [0, ...points.map((p) => p.v)];
  const min = Math.min(...vals);
  const max = Math.max(...vals);
  const span = max - min || 1;
  const x = (i: number) => (i / (vals.length - 1)) * W;
  const y = (v: number) => H - 8 - ((v - min) / span) * (H - 16);
  const d = vals.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(" ");
  const up = vals[vals.length - 1] >= 0;
  const color = up ? "var(--success)" : "var(--danger)";
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="h-44 w-full" preserveAspectRatio="none" role="img" aria-label="Cumulative return curve">
      <line x1={0} x2={W} y1={y(0)} y2={y(0)} stroke="var(--border-strong)" strokeDasharray="4 4" vectorEffect="non-scaling-stroke" />
      <path d={`${d} L${W},${H} L0,${H} Z`} fill={color} opacity={0.12} />
      <path d={d} fill="none" stroke={color} strokeWidth={2} vectorEffect="non-scaling-stroke" strokeLinejoin="round" />
    </svg>
  );
}

function Months({ months }: { months: { month: string; pct: number }[] }) {
  if (!months.length) return null;
  const max = Math.max(...months.map((m) => Math.abs(m.pct)), 0.01);
  return (
    <div className="space-y-2">
      {months.map((m) => (
        <div key={m.month} className="grid grid-cols-[4.5rem_minmax(0,1fr)_4.5rem] items-center gap-3 text-sm">
          <span className="text-[var(--fg-muted)]">
            {new Date(`${m.month}-01T00:00:00Z`).toLocaleDateString("en-US", { month: "short", year: "numeric", timeZone: "UTC" })}
          </span>
          <span className="relative h-2.5 rounded-full bg-[var(--surface-2)]">
            <span
              className="absolute inset-y-0 left-0 rounded-full"
              style={{ width: `${(Math.abs(m.pct) / max) * 100}%`, background: m.pct >= 0 ? "var(--success)" : "var(--danger)" }}
            />
          </span>
          <span className="text-right font-semibold tabular-nums" style={{ color: m.pct >= 0 ? "var(--success)" : "var(--danger)" }}>
            {pctText(m.pct)}
          </span>
        </div>
      ))}
    </div>
  );
}

export function TraderProfileView({ t }: { t: PublicTrader }) {
  const name = t.name || `@${t.handle}`;
  const s = t.stats;
  const typeLabel = t.account.type === "real" ? "Live account" : t.account.type === "unknown" ? "MT5 account" : "Demo account";
  const kpis = [
    { k: `Return (${t.window_days} days)`, v: pctText(s.return_pct), tone: s.return_pct == null ? undefined : s.return_pct >= 0 ? "var(--success)" : "var(--danger)" },
    { k: "Max drawdown", v: s.max_drawdown_pct == null ? "–" : `${s.max_drawdown_pct.toFixed(2)}%` },
    { k: "Win rate", v: s.win_rate == null ? "–" : `${s.win_rate}%` },
    { k: "Profit factor", v: s.profit_factor == null ? "–" : s.profit_factor.toFixed(2) },
    { k: "Trades", v: String(s.trades) },
    { k: "Discipline (30d)", v: t.discipline.average_30d == null ? "–" : `${t.discipline.average_30d}/100` },
  ];
  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-5 rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-5 sm:flex-row sm:items-center sm:p-6">
        <UserAvatar name={name} src={t.avatar_url} size={84} ring />
        <div className="min-w-0 flex-1">
          <h1 className="flex flex-wrap items-center gap-2 text-2xl font-semibold tracking-tight text-[var(--fg)]">
            <span className="truncate">{name}</span>
            {t.account.verified ? <BadgeCheck className="size-5 text-[var(--accent)]" aria-label="Verified" /> : null}
          </h1>
          <p className="text-sm text-[var(--fg-muted)]">@{t.handle}</p>
          {t.bio ? <p className="mt-2 max-w-2xl text-sm leading-6 text-[var(--fg)]">{t.bio}</p> : null}
          <div className="mt-3 flex flex-wrap gap-2 text-xs">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-[var(--border)] px-2.5 py-1 text-[var(--fg-muted)]">
              {t.account.verified ? <ShieldCheck className="size-3.5 text-[var(--accent)]" aria-hidden /> : <FileText className="size-3.5" aria-hidden />}
              {t.account.verified ? "Verified by QuantForg Connect" : t.account.source === "upload" ? "From an uploaded statement" : "Not synced in 24 h"}
            </span>
            <span className="rounded-full border border-[var(--border)] px-2.5 py-1 text-[var(--fg-muted)]">
              {typeLabel}
              {t.account.broker ? ` · ${t.account.broker}` : ""}
            </span>
            {t.discipline.streak > 0 ? (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-[var(--border)] px-2.5 py-1 text-[var(--fg-muted)]">
                <Flame className="size-3.5 text-[#ff9f43]" aria-hidden /> {t.discipline.streak}-day discipline streak
              </span>
            ) : null}
            {t.joined ? (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-[var(--border)] px-2.5 py-1 text-[var(--fg-muted)]">
                <CalendarDays className="size-3.5" aria-hidden /> Joined{" "}
                {new Date(t.joined).toLocaleDateString("en-US", { month: "short", year: "numeric" })}
              </span>
            ) : null}
          </div>
        </div>
      </div>

      <dl className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
        {kpis.map((x) => (
          <div key={x.k} className="rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] px-4 py-3">
            <dt className="text-xs text-[var(--fg-muted)]">{x.k}</dt>
            <dd className="mt-1 text-lg font-semibold tabular-nums" style={{ color: x.tone ?? "var(--fg)" }}>
              {x.v}
            </dd>
          </div>
        ))}
      </dl>

      <div className="grid gap-4 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
        <section className="rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-5">
          <h2 className="text-sm font-semibold text-[var(--fg)]">Cumulative return</h2>
          <p className="text-xs text-[var(--fg-subtle)]">Closed trades, last {t.window_days} days, as % of the starting balance</p>
          <div className="mt-3">
            <Curve points={s.curve} />
          </div>
        </section>
        <section className="rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-5">
          <h2 className="mb-4 text-sm font-semibold text-[var(--fg)]">By month</h2>
          {s.monthly_pct.length ? <Months months={s.monthly_pct} /> : <p className="text-sm text-[var(--fg-muted)]">No closed trades yet.</p>}
        </section>
      </div>
      <p className="text-xs leading-5 text-[var(--fg-subtle)]">
        Figures come from the trader&apos;s own MT5 account, read-only. Past results do not predict future results. Trading
        leveraged products carries a high risk of loss. This page is not investment advice.
      </p>
    </div>
  );
}
