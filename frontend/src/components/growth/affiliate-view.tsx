"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Copy, HandCoins } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { PageHeader } from "@/components/layout/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { apiFetch } from "@/lib/api/client";
import { type AffiliateDashboard, growthApi, usd } from "@/lib/growth/api";

const field =
  "h-10 w-full rounded-[var(--radius-sm)] border border-[var(--border)] bg-[var(--bg-elevated)] px-3 text-sm text-[var(--fg)]";

const PLACEHOLDER: Record<string, string> = {
  usdt_trc20: "T… (34 characters)",
  usdt_bep20: "0x… (42 characters)",
  payoneer: "you@example.com",
};

function fmtDate(iso: string | null | undefined): string {
  if (!iso) return "";
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? "" : d.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
}

function useReferralLink() {
  const q = useQuery({
    queryKey: ["referrals"],
    queryFn: () => apiFetch<{ link_path?: string | null; code?: string | null }>("/referrals/me"),
    retry: false,
  });
  const path = q.data?.link_path;
  if (!path) return null;
  return typeof window !== "undefined" ? `${window.location.origin}${path}` : path;
}

function JoinForm({ d }: { d: AffiliateDashboard }) {
  const qc = useQueryClient();
  const [method, setMethod] = useState(d.payout_method ?? "usdt_trc20");
  const [dest, setDest] = useState(d.payout_destination ?? "");
  const m = useMutation({
    mutationFn: () => growthApi.joinAffiliate(method, dest.trim()),
    onSuccess: (data) => {
      qc.setQueryData(["growth", "affiliate"], data);
      toast.success(d.joined ? "Payout details saved." : "Welcome to the affiliate program.");
    },
    onError: (e: Error) => toast.error(e.message),
  });
  return (
    <form
      className="grid gap-3 sm:grid-cols-[12rem_minmax(0,1fr)_auto] sm:items-end"
      onSubmit={(e) => {
        e.preventDefault();
        m.mutate();
      }}
    >
      <label className="block">
        <span className="mb-1.5 block text-xs font-medium text-[var(--fg-muted)]">Get paid with</span>
        <select className={field} value={method} onChange={(e) => setMethod(e.target.value)}>
          {Object.entries(d.methods).map(([k, v]) => (
            <option key={k} value={k}>
              {v}
            </option>
          ))}
        </select>
      </label>
      <label className="block min-w-0">
        <span className="mb-1.5 block text-xs font-medium text-[var(--fg-muted)]">
          {method === "payoneer" ? "Payoneer email" : "Wallet address"}
        </span>
        <input
          className={field}
          value={dest}
          onChange={(e) => setDest(e.target.value)}
          placeholder={PLACEHOLDER[method]}
          autoComplete="off"
          spellCheck={false}
        />
      </label>
      <Button type="submit" disabled={dest.trim().length < 3 || m.isPending}>
        {d.joined ? "Save" : "Become an affiliate"}
      </Button>
    </form>
  );
}

export function AffiliateView({ embedded = false }: { embedded?: boolean } = {}) {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["growth", "affiliate"], queryFn: growthApi.affiliate });
  const link = useReferralLink();
  const [copied, setCopied] = useState(false);
  const payout = useMutation({
    mutationFn: growthApi.requestPayout,
    onSuccess: (data) => {
      qc.setQueryData(["growth", "affiliate"], data);
      toast.success("Payout requested. The QuantForg team will review and send it.");
    },
    onError: (e: Error) => toast.error(e.message),
  });
  const d = q.data;

  return (
    <div className="space-y-5">
      {embedded ? null : (
        <PageHeader
          eyebrow="Partners"
          title="Affiliate program"
          description={
            d
              ? `Earn ${d.rate_pct}% of every payment made by traders you refer, for as long as they stay customers.`
              : "Earn a share of every payment made by traders you refer."
          }
        />
      )}
      {q.isError ? (
        <Card>
          <CardContent className="p-6 text-sm text-[var(--fg-muted)]">
            Your affiliate details could not load.{" "}
            <button className="underline" onClick={() => void q.refetch()}>
              Try again
            </button>
          </CardContent>
        </Card>
      ) : null}
      {q.isLoading ? <div className="h-64 animate-pulse rounded-[var(--radius-os)] bg-[var(--surface-2)]" /> : null}
      {d ? (
        <div className="space-y-5">
          {!d.joined ? (
            <Card>
              <CardContent className="p-5">
                <div className="flex items-start gap-3">
                  <span className="flex size-10 shrink-0 items-center justify-center rounded-full bg-[var(--accent-soft)] text-[var(--accent)]">
                    <HandCoins className="size-5" aria-hidden />
                  </span>
                  <div className="min-w-0">
                    <p className="text-base font-semibold text-[var(--fg)]">How it works</p>
                    <ul className="mt-2 space-y-1.5 text-sm leading-6 text-[var(--fg-muted)]">
                      <li>Share your personal link with traders, your Telegram group or your followers.</li>
                      <li>
                        When someone signs up with your link and pays, you earn {d.rate_pct}% of each payment they make.
                      </li>
                      <li>
                        Commissions become available {d.hold_days} days after the payment. Ask for a payout from{" "}
                        {usd(d.min_payout_usd)} in USDT or Payoneer.
                      </li>
                    </ul>
                  </div>
                </div>
                <div className="mt-5 border-t border-[var(--border)] pt-5">
                  <JoinForm d={d} />
                </div>
              </CardContent>
            </Card>
          ) : (
            <>
              <div className="flex flex-wrap items-center gap-2 text-sm">
                {d.tier === "educator" ? (
                  <Badge tone="accent">Educator partner · {d.rate_pct}%</Badge>
                ) : (
                  <Badge tone="neutral">Affiliate · {d.rate_pct}%</Badge>
                )}
                {d.students ? (
                  <span className="text-[var(--fg-muted)]">
                    {d.students.signed_up} signed up with your link · {d.students.paying} paying
                  </span>
                ) : null}
              </div>
              <dl className="grid grid-cols-2 gap-3 lg:grid-cols-4">
                {[
                  { k: "Available", v: d.balances.available, hint: "Ready to pay out" },
                  { k: "Pending", v: d.balances.pending, hint: `Waiting ${d.hold_days} days` },
                  { k: "Requested", v: d.balances.requested, hint: "Being paid" },
                  { k: "Paid to you", v: d.balances.paid, hint: "All time" },
                ].map((x) => (
                  <div key={x.k} className="rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] px-4 py-3">
                    <dt className="text-xs font-medium text-[var(--fg-muted)]">{x.k}</dt>
                    <dd className="mt-1 text-lg font-semibold tabular-nums text-[var(--fg)]">{usd(x.v)}</dd>
                    <dd className="text-xs text-[var(--fg-subtle)]">{x.hint}</dd>
                  </div>
                ))}
              </dl>

              <Card>
                <CardContent className="space-y-4 p-5">
                  <div>
                    <p className="text-base font-semibold text-[var(--fg)]">Your affiliate link</p>
                    {link ? (
                      <div className="mt-2 flex min-w-0 gap-2">
                        <input readOnly value={link} className={`${field} min-w-0 font-mono text-xs`} aria-label="Affiliate link" />
                        <Button
                          variant="secondary"
                          onClick={() => {
                            void navigator.clipboard.writeText(link).then(() => {
                              setCopied(true);
                              setTimeout(() => setCopied(false), 1500);
                            });
                          }}
                        >
                          {copied ? <Check className="size-4" aria-hidden /> : <Copy className="size-4" aria-hidden />}
                          {copied ? "Copied" : "Copy"}
                        </Button>
                      </div>
                    ) : (
                      <p className="mt-1 text-sm text-[var(--fg-muted)]">Your link is being prepared. Refresh in a moment.</p>
                    )}
                  </div>
                  <div className="flex flex-col gap-3 border-t border-[var(--border)] pt-4 sm:flex-row sm:items-center sm:justify-between">
                    <p className="text-sm text-[var(--fg-muted)]">
                      Minimum payout {usd(d.min_payout_usd)} · paid by {d.methods[d.payout_method ?? ""] ?? "your chosen method"}
                    </p>
                    <Button
                      onClick={() => payout.mutate()}
                      disabled={d.balances.available < d.min_payout_usd || d.balances.requested > 0 || payout.isPending}
                    >
                      Request payout
                    </Button>
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardContent className="p-5">
                  <p className="mb-3 text-base font-semibold text-[var(--fg)]">Payout details</p>
                  <JoinForm d={d} />
                </CardContent>
              </Card>

              <Card>
                <CardContent className="p-0">
                  <p className="px-5 pt-5 text-base font-semibold text-[var(--fg)]">Commissions</p>
                  {d.commissions.length === 0 ? (
                    <p className="px-5 pb-5 pt-2 text-sm text-[var(--fg-muted)]">
                      No commissions yet. They appear here as soon as someone you referred pays.
                    </p>
                  ) : (
                    <ul className="mt-2">
                      {d.commissions.map((c) => {
                        const held = c.status === "earned" && new Date(c.available_at).getTime() > Date.now();
                        return (
                          <li key={c.id} className="flex items-center justify-between gap-3 border-t border-[var(--border)] px-5 py-3">
                            <div className="min-w-0">
                              <p className="text-sm font-medium text-[var(--fg)]">
                                {usd(c.commission_usd)}{" "}
                                <span className="font-normal text-[var(--fg-muted)]">
                                  from a {usd(c.amount_usd)} payment
                                </span>
                              </p>
                              <p className="text-xs text-[var(--fg-subtle)]">{fmtDate(c.created_at)}</p>
                            </div>
                            <Badge tone={c.status === "void" ? "danger" : held ? "warning" : "success"}>
                              {c.status === "void" ? "Refunded" : held ? `Available ${fmtDate(c.available_at)}` : "Available"}
                            </Badge>
                          </li>
                        );
                      })}
                    </ul>
                  )}
                </CardContent>
              </Card>

              {d.payouts.length > 0 ? (
                <Card>
                  <CardContent className="p-0">
                    <p className="px-5 pt-5 text-base font-semibold text-[var(--fg)]">Payouts</p>
                    <ul className="mt-2">
                      {d.payouts.map((p) => (
                        <li key={p.id} className="flex items-center justify-between gap-3 border-t border-[var(--border)] px-5 py-3">
                          <div className="min-w-0">
                            <p className="text-sm font-medium tabular-nums text-[var(--fg)]">{usd(p.amount_usd)}</p>
                            <p className="truncate text-xs text-[var(--fg-subtle)]">
                              Requested {fmtDate(p.requested_at)}
                              {p.note ? ` · ${p.note}` : ""}
                            </p>
                          </div>
                          <Badge tone={p.status === "paid" ? "success" : p.status === "rejected" ? "danger" : "accent"}>
                            {p.status === "paid" ? "Paid" : p.status === "rejected" ? "Declined" : "Requested"}
                          </Badge>
                        </li>
                      ))}
                    </ul>
                  </CardContent>
                </Card>
              ) : null}
            </>
          )}
          <p className="text-xs leading-5 text-[var(--fg-subtle)]">
            Teach traders or run a trading community? Ask QuantForg support about the educator partner tier, with a higher
            rate for active educators. Promote QuantForg honestly: no profit promises and no fake results. Self-referrals do
            not earn commission.
            Payouts are reviewed by the QuantForg team before they are sent.
          </p>
        </div>
      ) : null}
    </div>
  );
}
