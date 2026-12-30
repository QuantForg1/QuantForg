"use client";

import { useState, type ReactNode } from "react";
import { Gift, MapPin, Phone, Wallet } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Dialog, DialogContent, DialogTitle } from "@/components/ui/dialog";
import { asList, asRecord, str } from "@/lib/desk";
import { formatDate } from "@/lib/admin/admin-format";
import { cn } from "@/lib/utils";

function num(v: unknown): number | null {
  return typeof v === "number" && Number.isFinite(v) ? v : null;
}

function money(v: unknown, ccy = "USD"): string {
  const n = num(v);
  if (n == null) return "—";
  return `${n < 0 ? "-" : ""}${ccy === "USD" ? "$" : ""}${Math.abs(n).toLocaleString("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}${ccy === "USD" ? "" : ` ${ccy}`}`;
}

function pnlTone(v: unknown): string {
  const n = num(v);
  if (n == null || n === 0) return "";
  return n > 0 ? "text-[var(--success)]" : "text-[var(--danger)]";
}

function countryName(code: string): string {
  if (!code) return "";
  try {
    return new Intl.DisplayNames(["en"], { type: "region" }).of(code) ?? code;
  } catch {
    return code;
  }
}

function Field({ label, value, icon }: { label: string; value: ReactNode; icon?: ReactNode }) {
  return (
    <div className="min-w-0">
      <dt className="flex items-center gap-1 text-xs text-[var(--fg-subtle)]">
        {icon}
        {label}
      </dt>
      <dd className="mt-1 break-words text-sm text-[var(--fg)]">{value || "—"}</dd>
    </div>
  );
}

/** Profile and contact details the customer entered. */
export function ProfileDetails({ profile }: { profile: Record<string, unknown> }) {
  const country = str(profile.country_code, "");
  const address = [
    str(profile.address_line1, ""),
    str(profile.address_line2, ""),
    [str(profile.postal_code, ""), str(profile.city, "")].filter(Boolean).join(" "),
    str(profile.region, ""),
  ]
    .filter(Boolean)
    .join(", ");
  const empty = !Object.values(profile).some((v) => v != null && v !== "");
  return empty ? (
    <p className="text-sm text-[var(--fg-muted)]">
      The customer has not added profile or contact details yet.
    </p>
  ) : (
    <dl className="grid grid-cols-1 gap-x-4 gap-y-3 sm:grid-cols-2 lg:grid-cols-3">
      <Field label="Full name" value={str(profile.full_name, "")} />
      <Field label="Username" value={str(profile.username, "")} />
      <Field
        label="Phone"
        icon={<Phone className="h-3 w-3" aria-hidden />}
        value={str(profile.phone, "")}
      />
      <Field
        label="Country"
        icon={<MapPin className="h-3 w-3" aria-hidden />}
        value={country ? `${countryName(country)} (${country})` : ""}
      />
      <Field label="City" value={str(profile.city, "")} />
      <Field label="Address" value={address} />
      <Field label="Time zone" value={str(profile.timezone, "")} />
      <Field label="Language" value={str(profile.preferred_language, "")} />
      <Field label="Experience" value={str(profile.trading_experience, "")} />
      <Field label="Goal" value={str(profile.goal, "")} />
      <Field label="Contact updated" value={formatDate(str(profile.updated_at, ""))} />
    </dl>
  );
}

/** Latest MT5 snapshot per login: money, open trades and history. */
export function TradingAccounts({ accounts }: { accounts: Record<string, unknown>[] }) {
  const [open, setOpen] = useState<Record<number, "positions" | "history">>({});
  if (!accounts.length) {
    return (
      <p className="text-sm text-[var(--fg-muted)]">
        No MT5 data yet. Balance and history appear after the account&apos;s first sync.
      </p>
    );
  }
  return (
    <div className="space-y-4">
      {accounts.map((a, i) => {
        const ccy = str(a.currency, "USD");
        const positions = asList(a.positions).map(asRecord);
        const deals = asList(a.deals).map(asRecord);
        const tab = open[i] ?? "positions";
        return (
          <article key={i} className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="flex items-center gap-2 text-sm font-semibold">
                <Wallet className="h-4 w-4 text-[var(--accent)]" aria-hidden />
                {str(a.server, "MT5")} · {str(a.login_masked)}
              </p>
              <span className="text-xs text-[var(--fg-subtle)]">
                Synced {formatDate(str(a.synced_at, ""))}
              </span>
            </div>
            <dl className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4">
              {[
                ["Balance", money(a.balance, ccy), ""],
                ["Equity", money(a.equity, ccy), ""],
                ["Floating P/L", money(a.floating_profit, ccy), pnlTone(a.floating_profit)],
                ["Closed P/L (recent)", money(a.realized_profit, ccy), pnlTone(a.realized_profit)],
                ["Margin", money(a.margin, ccy), ""],
                ["Free margin", money(a.free_margin, ccy), ""],
                ["Leverage", num(a.leverage) ? `1:${num(a.leverage)}` : "—", ""],
                ["Open trades", String(num(a.position_count) ?? positions.length), ""],
              ].map(([label, value, cls]) => (
                <div key={label} className="rounded-lg bg-[var(--surface-2)] px-2.5 py-2">
                  <dt className="text-[10px] uppercase tracking-wider text-[var(--fg-subtle)]">{label}</dt>
                  <dd className={cn("mt-0.5 font-mono text-sm font-semibold", cls)}>{value}</dd>
                </div>
              ))}
            </dl>
            <div className="mt-3 flex gap-2">
              {(["positions", "history"] as const).map((t) => (
                <Button
                  key={t}
                  size="sm"
                  variant={tab === t ? "default" : "ghost"}
                  onClick={() => setOpen((o) => ({ ...o, [i]: t }))}
                >
                  {t === "positions" ? `Open (${positions.length})` : `History (${deals.length})`}
                </Button>
              ))}
            </div>
            <div className="mt-2 overflow-x-auto">
              {tab === "positions" ? (
                positions.length ? (
                  <table className="w-full min-w-[560px] text-left text-xs">
                    <thead className="text-[var(--fg-subtle)]">
                      <tr>
                        {["Opened", "Symbol", "Side", "Lots", "Entry", "SL", "TP", "P/L"].map((h) => (
                          <th key={h} className="py-1.5 pr-3 font-medium">{h}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="font-mono">
                      {positions.map((p, j) => (
                        <tr key={j} className="border-t border-[var(--border)]">
                          <td className="py-1.5 pr-3 font-sans">{formatDate(str(p.opened_at, ""))}</td>
                          <td className="pr-3">{str(p.symbol)}</td>
                          <td className="pr-3 uppercase">{str(p.side)}</td>
                          <td className="pr-3">{num(p.volume) ?? "—"}</td>
                          <td className="pr-3">{num(p.open_price) ?? "—"}</td>
                          <td className="pr-3">{num(p.stop_loss) || "—"}</td>
                          <td className="pr-3">{num(p.take_profit) || "—"}</td>
                          <td className={cn("pr-3", pnlTone(p.profit))}>{money(p.profit, ccy)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                ) : (
                  <p className="py-2 text-sm text-[var(--fg-muted)]">No open trades.</p>
                )
              ) : deals.length ? (
                <table className="w-full min-w-[560px] text-left text-xs">
                  <thead className="text-[var(--fg-subtle)]">
                    <tr>
                      {["Time", "Symbol", "Side", "Type", "Lots", "Price", "P/L"].map((h) => (
                        <th key={h} className="py-1.5 pr-3 font-medium">{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="font-mono">
                    {deals.map((d, j) => (
                      <tr key={j} className="border-t border-[var(--border)]">
                        <td className="py-1.5 pr-3 font-sans">{formatDate(str(d.time, ""))}</td>
                        <td className="pr-3">{str(d.symbol) || "—"}</td>
                        <td className="pr-3 uppercase">{str(d.side) || "—"}</td>
                        <td className="pr-3 font-sans">
                          {str(d.type) === "entry_in" ? "Open" : str(d.type) === "entry_out" ? "Close" : str(d.type) || "—"}
                        </td>
                        <td className="pr-3">{num(d.volume) ?? "—"}</td>
                        <td className="pr-3">{num(d.price) ?? "—"}</td>
                        <td className={cn("pr-3", pnlTone(d.profit))}>{money(d.profit, ccy)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <p className="py-2 text-sm text-[var(--fg-muted)]">No history in the last sync.</p>
              )}
            </div>
          </article>
        );
      })}
    </div>
  );
}

const TIERS = [
  { id: "starter", label: "Starter" },
  { id: "professional", label: "Professional" },
  { id: "enterprise", label: "Premium" },
] as const;
const DURATIONS = [
  { days: 7, label: "7 days" },
  { days: 30, label: "30 days" },
  { days: 90, label: "90 days" },
  { days: 365, label: "1 year" },
  { days: 0, label: "No expiry" },
] as const;

/** Give a plan without payment. Audited with a reason. */
export function GrantPlanDialog({
  open,
  onOpenChange,
  pending,
  onGrant,
}: {
  open: boolean;
  onOpenChange: (v: boolean) => void;
  pending: boolean;
  onGrant: (v: { tier: string; days: number | null; reason: string }) => void;
}) {
  const [tier, setTier] = useState<string>("professional");
  const [days, setDays] = useState<number>(30);
  const [reason, setReason] = useState("");
  const ok = reason.trim().length >= 3;
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:w-[min(94vw,480px)]">
        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault();
            if (ok) onGrant({ tier, days: days || null, reason: reason.trim() });
          }}
        >
          <DialogTitle className="flex items-center gap-2">
            <Gift className="h-4 w-4 text-[var(--accent)]" aria-hidden /> Give a plan
          </DialogTitle>
          <p className="text-sm text-[var(--fg-muted)]">
            The customer gets the plan now, without paying. It replaces any active plan and
            works like a paid one (live robot included).
          </p>
          <div className="space-y-1.5">
            <span className="text-xs text-[var(--fg-muted)]">Plan</span>
            <div className="grid grid-cols-3 gap-2">
              {TIERS.map((t) => (
                <Button
                  key={t.id}
                  type="button"
                  size="sm"
                  variant={tier === t.id ? "default" : "secondary"}
                  onClick={() => setTier(t.id)}
                >
                  {t.label}
                </Button>
              ))}
            </div>
          </div>
          <div className="space-y-1.5">
            <span className="text-xs text-[var(--fg-muted)]">Duration</span>
            <div className="flex flex-wrap gap-2">
              {DURATIONS.map((d) => (
                <Button
                  key={d.days}
                  type="button"
                  size="sm"
                  variant={days === d.days ? "default" : "secondary"}
                  onClick={() => setDays(d.days)}
                >
                  {d.label}
                </Button>
              ))}
            </div>
          </div>
          <label className="block space-y-1 text-sm">
            <span className="text-xs text-[var(--fg-muted)]">Reason (saved in the audit log)</span>
            <Input value={reason} onChange={(e) => setReason(e.target.value)} maxLength={500} />
          </label>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="ghost" onClick={() => onOpenChange(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={!ok || pending}>
              {pending ? "Giving…" : "Give plan"}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}

export function TrialBadge({ trial }: { trial: Record<string, unknown> | null }) {
  if (!trial) return <span className="text-sm text-[var(--fg-muted)]">Not used</span>;
  const active = str(trial.status) === "active";
  return (
    <span className="inline-flex flex-wrap items-center gap-2 text-sm">
      <Badge tone={active ? "success" : "neutral"}>{active ? "Active" : "Ended"}</Badge>
      <span className="text-xs text-[var(--fg-muted)]">until {formatDate(str(trial.expires_at, ""))}</span>
    </span>
  );
}
