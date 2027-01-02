"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Copy } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { PageHeader } from "@/components/layout/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { growthApi, usd } from "@/lib/growth/api";

function CopyText({ value }: { value: string }) {
  const [done, setDone] = useState(false);
  return (
    <button
      type="button"
      className="inline-flex min-w-0 items-center gap-1.5 rounded px-1 font-mono text-xs text-[var(--fg-muted)] hover:text-[var(--fg)]"
      onClick={() =>
        void navigator.clipboard.writeText(value).then(() => {
          setDone(true);
          setTimeout(() => setDone(false), 1200);
        })
      }
      title="Copy"
    >
      <span className="truncate">{value}</span>
      {done ? <Check className="size-3.5 shrink-0" aria-hidden /> : <Copy className="size-3.5 shrink-0" aria-hidden />}
    </button>
  );
}

function Payouts() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["growth", "affiliate-admin"], queryFn: growthApi.affiliateAdmin });
  const [notes, setNotes] = useState<Record<string, string>>({});
  const m = useMutation({
    mutationFn: (v: { id: string; status: "paid" | "rejected" }) => growthApi.setPayout(v.id, v.status, notes[v.id]?.trim() || null),
    onSuccess: () => {
      toast.success("Payout updated.");
      void qc.invalidateQueries({ queryKey: ["growth", "affiliate-admin"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });
  const d = q.data;
  const open = d?.payouts.filter((p) => p.status === "requested") ?? [];
  const done = d?.payouts.filter((p) => p.status !== "requested").slice(0, 30) ?? [];
  return (
    <Card>
      <CardContent className="p-5">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <p className="text-base font-semibold text-[var(--fg)]">Affiliate payouts</p>
          {d ? (
            <p className="text-sm text-[var(--fg-muted)]">
              {d.affiliates} affiliates · commission {d.rate_pct}% (change it in Admin → Settings)
            </p>
          ) : null}
        </div>
        {q.isError ? <p className="mt-3 text-sm text-[var(--danger)]">Could not load payouts.</p> : null}
        {d && open.length === 0 ? (
          <p className="mt-3 text-sm text-[var(--fg-muted)]">No payout requests waiting.</p>
        ) : null}
        <ul className="mt-3 space-y-3">
          {open.map((p) => (
            <li key={p.id} className="rounded-[var(--radius-sm)] border border-[var(--border)] p-4">
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <p className="text-lg font-semibold tabular-nums text-[var(--fg)]">{usd(p.amount_usd)}</p>
                <p className="text-xs text-[var(--fg-subtle)]">{new Date(p.requested_at).toLocaleString()}</p>
              </div>
              <p className="mt-1 text-sm text-[var(--fg-muted)]">{p.email ?? p.user_id}</p>
              <div className="mt-1 flex min-w-0 items-center gap-2 text-sm">
                <span className="shrink-0 text-[var(--fg-muted)]">{p.payout_method.replace("_", " ").toUpperCase()}:</span>
                <CopyText value={p.payout_destination} />
              </div>
              <div className="mt-3 flex flex-col gap-2 sm:flex-row">
                <input
                  className="h-10 min-w-0 flex-1 rounded-[var(--radius-sm)] border border-[var(--border)] bg-[var(--bg-elevated)] px-3 text-sm"
                  placeholder="Note, e.g. transaction ID"
                  value={notes[p.id] ?? ""}
                  onChange={(e) => setNotes((n) => ({ ...n, [p.id]: e.target.value }))}
                  maxLength={300}
                />
                <Button onClick={() => m.mutate({ id: p.id, status: "paid" })} disabled={m.isPending}>
                  Mark as paid
                </Button>
                <Button variant="secondary" onClick={() => m.mutate({ id: p.id, status: "rejected" })} disabled={m.isPending}>
                  Decline
                </Button>
              </div>
              <p className="mt-2 text-xs text-[var(--fg-subtle)]">
                Send the money yourself first, then mark it as paid. QuantForg never sends money automatically.
              </p>
            </li>
          ))}
        </ul>
        {done.length > 0 ? (
          <details className="mt-4">
            <summary className="cursor-pointer text-sm text-[var(--fg-muted)]">History ({done.length})</summary>
            <ul className="mt-2">
              {done.map((p) => (
                <li key={p.id} className="flex items-center justify-between gap-3 border-t border-[var(--border)] py-2 text-sm">
                  <span className="min-w-0 truncate">
                    {usd(p.amount_usd)} · {p.email ?? p.user_id}
                    {p.note ? ` · ${p.note}` : ""}
                  </span>
                  <Badge tone={p.status === "paid" ? "success" : "danger"}>{p.status === "paid" ? "Paid" : "Declined"}</Badge>
                </li>
              ))}
            </ul>
          </details>
        ) : null}
      </CardContent>
    </Card>
  );
}

function Educators() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["growth", "affiliate-admin"], queryFn: growthApi.affiliateAdmin });
  const [edit, setEdit] = useState<Record<string, { tier: string; rate: string; status: string }>>({});
  const m = useMutation({
    mutationFn: (v: { id: string; tier: string; rate: string; status: string }) =>
      growthApi.setAffiliate(v.id, { tier: v.tier, custom_rate_pct: v.rate.trim() === "" ? null : Number(v.rate), status: v.status }),
    onSuccess: () => {
      toast.success("Partner updated.");
      void qc.invalidateQueries({ queryKey: ["growth", "affiliate-admin"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });
  const rows = q.data?.accounts ?? [];
  const sel = "h-10 rounded-[var(--radius-sm)] border border-[var(--border)] bg-[var(--bg-elevated)] px-2 text-sm";
  return (
    <Card>
      <CardContent className="p-5">
        <p className="text-base font-semibold text-[var(--fg)]">Affiliates and educator partners</p>
        <p className="mt-1 text-sm text-[var(--fg-muted)]">
          Give an educator a personal rate (empty = the default {q.data?.rate_pct ?? ""}%). Suspended partners stop earning.
        </p>
        {rows.length === 0 ? <p className="mt-3 text-sm text-[var(--fg-muted)]">No affiliates yet.</p> : null}
        <ul className="mt-3 space-y-3">
          {rows.map((a) => {
            const e = edit[a.user_id] ?? {
              tier: a.tier,
              rate: a.custom_rate_pct == null ? "" : String(a.custom_rate_pct),
              status: a.status,
            };
            const set = (patch: Partial<typeof e>) => setEdit((x) => ({ ...x, [a.user_id]: { ...e, ...patch } }));
            return (
              <li key={a.user_id} className="rounded-[var(--radius-sm)] border border-[var(--border)] p-3">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <p className="min-w-0 truncate text-sm font-medium text-[var(--fg)]">{a.email ?? a.user_id}</p>
                  <p className="text-xs text-[var(--fg-subtle)]">
                    {a.students.signed_up} signed up · {a.students.paying} paying
                  </p>
                </div>
                <div className="mt-2 flex flex-wrap items-center gap-2">
                  <select className={sel} value={e.tier} onChange={(ev) => set({ tier: ev.target.value })} aria-label="Tier">
                    <option value="affiliate">Affiliate</option>
                    <option value="educator">Educator</option>
                  </select>
                  <input
                    className={`${sel} w-24`}
                    inputMode="decimal"
                    placeholder="Rate %"
                    value={e.rate}
                    onChange={(ev) => set({ rate: ev.target.value })}
                    aria-label="Personal rate"
                  />
                  <select className={sel} value={e.status} onChange={(ev) => set({ status: ev.target.value })} aria-label="Status">
                    <option value="active">Active</option>
                    <option value="suspended">Suspended</option>
                  </select>
                  <Button size="sm" onClick={() => m.mutate({ id: a.user_id, ...e })} disabled={m.isPending}>
                    Save
                  </Button>
                </div>
              </li>
            );
          })}
        </ul>
      </CardContent>
    </Card>
  );
}

export default function AdminPartnersPage() {
  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Admin"
        title="Affiliates"
        description="Pay affiliate payout requests and manage educators."
      />
      <Payouts />
      <Educators />
    </div>
  );
}
