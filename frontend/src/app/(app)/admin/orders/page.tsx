"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ExternalLink, Receipt, Search, XCircle } from "lucide-react";
import Link from "next/link";
import { useMemo, useState } from "react";
import { toast } from "sonner";
import { DeskEmpty, DeskError, DeskSkeleton } from "@/components/desk/primitives";
import { PageHeader } from "@/components/layout/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { formatDate } from "@/lib/admin/admin-format";
import { billingApi } from "@/lib/api/endpoints";
import { asList, asRecord, num, str } from "@/lib/desk";
import { useAuth } from "@/providers/auth-provider";
import { cn } from "@/lib/utils";

type Order = {
  id: string;
  order_code: string;
  user_id: string;
  customer_email: string | null;
  customer_name: string | null;
  plan_id: string;
  plan_name: string;
  amount_usd: number | null;
  currency: string;
  status: string;
  provider_status: string;
  pay_currency: string | null;
  invoice_url: string | null;
  period_start: string | null;
  period_end: string | null;
  paid_at: string | null;
  cancelled_at: string | null;
  expires_at: string | null;
  created_at: string | null;
  updated_at: string | null;
  cancel: { by?: string; reason?: string; at?: string; kind?: string; previous_status?: string } | null;
  can_cancel: boolean;
};

const FILTERS = [
  { id: "", label: "All" },
  { id: "pending", label: "Awaiting payment" },
  { id: "active", label: "Active" },
  { id: "closed", label: "Closed" },
];

const STATUS_LABEL: Record<string, string> = {
  pending_payment: "Awaiting payment",
  confirming: "Confirming",
  partially_paid: "Partially paid",
  active: "Active",
  renewal_due: "Renewal due",
  past_due: "Past due",
  payment_failed: "Payment failed",
  cancelled: "Cancelled",
  expired: "Expired",
  suspended: "Suspended",
  refunded: "Refunded",
};

function statusTone(s: string): "success" | "warning" | "danger" | "neutral" | "accent" {
  if (s === "active") return "success";
  if (["pending_payment", "confirming", "partially_paid", "renewal_due"].includes(s)) return "warning";
  if (["past_due", "payment_failed", "suspended"].includes(s)) return "danger";
  return "neutral";
}

function money(v: number | null, currency = "usd") {
  if (v == null) return "—";
  return `$${v.toFixed(2)}${currency && currency.toLowerCase() !== "usd" ? ` ${currency.toUpperCase()}` : ""}`;
}

function errText(e: unknown) {
  return e instanceof Error ? e.message : "Something went wrong.";
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex items-start justify-between gap-4 border-b border-[var(--border)] py-2.5 last:border-0">
      <span className="text-xs text-[var(--fg-muted)]">{label}</span>
      <span className="min-w-0 break-words text-right text-sm font-medium text-[var(--fg)]">{children}</span>
    </div>
  );
}

function OrderDialog({ order, onClose, canCancel }: { order: Order | null; onClose: () => void; canCancel: boolean }) {
  const qc = useQueryClient();
  const [reason, setReason] = useState("");
  const [confirming, setConfirming] = useState(false);
  const cancel = useMutation({
    mutationFn: () => billingApi.cancelOrder(order!.id, reason.trim()),
    onSuccess: (r) => {
      const kind = str(asRecord(r).kind);
      toast.success(
        kind === "void_invoice"
          ? "Invoice voided. The customer can create a new one."
          : "Plan cancelled. The customer keeps access until the paid period ends.",
      );
      setReason("");
      setConfirming(false);
      void qc.invalidateQueries({ queryKey: ["admin-orders"] });
      onClose();
    },
    onError: (e) => toast.error(errText(e)),
  });
  if (!order) return null;
  const unpaid = ["pending_payment", "payment_failed"].includes(order.status);
  return (
    <Dialog open onOpenChange={(v) => (!v ? onClose() : undefined)}>
      <DialogContent className="max-h-[90vh] max-w-lg overflow-y-auto">
        <DialogTitle className="flex items-center gap-2">
          <span className="font-mono text-base">{order.order_code}</span>
          <Badge tone={statusTone(order.status)}>{STATUS_LABEL[order.status] ?? order.status}</Badge>
        </DialogTitle>
        <DialogDescription>
          Placed {formatDate(order.created_at)} by {order.customer_name || order.customer_email || "unknown customer"}.
        </DialogDescription>
        <div className="mt-4 rounded-[var(--radius-os)] border border-[var(--border)] px-4">
          <Row label="Customer">
            <Link href={`/admin/users/${encodeURIComponent(order.user_id)}`} className="text-[var(--accent)] hover:underline">
              {order.customer_email || order.user_id}
            </Link>
            {order.customer_name ? <span className="block text-xs text-[var(--fg-muted)]">{order.customer_name}</span> : null}
          </Row>
          <Row label="Plan">{order.plan_name}</Row>
          <Row label="Amount">{money(order.amount_usd, order.currency)}</Row>
          <Row label="Paid with">{order.pay_currency ? order.pay_currency.toUpperCase() : "—"}</Row>
          <Row label="Processor status">{order.provider_status || "—"}</Row>
          <Row label="Created">{formatDate(order.created_at)}</Row>
          <Row label="Paid">{formatDate(order.paid_at)}</Row>
          <Row label="Access period">
            {order.period_start || order.period_end ? `${formatDate(order.period_start)} → ${formatDate(order.period_end)}` : "—"}
          </Row>
          {order.cancelled_at ? <Row label="Cancelled">{formatDate(order.cancelled_at)}</Row> : null}
          {order.cancel ? (
            <Row label="Cancelled by">
              {order.cancel.by || "owner"}
              {order.cancel.reason ? <span className="block text-xs text-[var(--fg-muted)]">“{order.cancel.reason}”</span> : null}
            </Row>
          ) : null}
        </div>
        <div className="mt-4 flex flex-wrap gap-2">
          {order.invoice_url ? (
            <Button asChild variant="secondary" size="sm">
              <a href={order.invoice_url} target="_blank" rel="noreferrer">
                <ExternalLink className="mr-1.5 h-4 w-4" aria-hidden /> Open invoice
              </a>
            </Button>
          ) : null}
          {order.can_cancel && canCancel && !confirming ? (
            <Button variant="danger" size="sm" onClick={() => setConfirming(true)}>
              <XCircle className="mr-1.5 h-4 w-4" aria-hidden /> {unpaid ? "Void invoice" : "Cancel plan"}
            </Button>
          ) : null}
        </div>
        {confirming ? (
          <div className="mt-4 space-y-3 rounded-[var(--radius-os)] border border-[var(--danger)]/40 bg-[color-mix(in_srgb,var(--danger)_8%,transparent)] p-4">
            <p className="text-sm text-[var(--fg)]">
              {unpaid
                ? "This voids the unpaid invoice. The customer is not charged and can create a new invoice."
                : "This cancels the plan at the end of the paid period. The customer keeps access until then and gets an email."}
            </p>
            <Input
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="Reason (saved in the audit log)"
              maxLength={300}
              aria-label="Reason"
            />
            <div className="flex gap-2">
              <Button variant="danger" size="sm" disabled={reason.trim().length < 3 || cancel.isPending} onClick={() => cancel.mutate()}>
                {unpaid ? "Void invoice" : "Cancel plan"}
              </Button>
              <Button variant="ghost" size="sm" onClick={() => setConfirming(false)}>
                Keep order
              </Button>
            </div>
          </div>
        ) : null}
        {!order.can_cancel && ["confirming", "partially_paid"].includes(order.status) ? (
          <p className="mt-3 text-xs text-[var(--fg-muted)]">
            A payment is in progress, so this order can&apos;t be cancelled here. Wait for it to finish or resolve it with the payment processor.
          </p>
        ) : null}
      </DialogContent>
    </Dialog>
  );
}

export default function AdminOrdersPage() {
  const { user } = useAuth();
  const isOwner = String(user?.role || "").toLowerCase() === "owner";
  const [status, setStatus] = useState("");
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState<Order | null>(null);
  const ordersQ = useQuery({
    queryKey: ["admin-orders", status],
    queryFn: () => billingApi.orders({ status: status || undefined, limit: 300 }),
    refetchInterval: 30_000,
    retry: false,
  });
  const data = asRecord(ordersQ.data);
  const groups = asRecord(data.groups);
  const rows = useMemo(() => asList(asRecord(ordersQ.data).orders) as Order[], [ordersQ.data]);
  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return rows;
    return rows.filter(
      (o) =>
        o.order_code.toLowerCase().includes(q) ||
        (o.customer_email || "").toLowerCase().includes(q) ||
        (o.customer_name || "").toLowerCase().includes(q),
    );
  }, [rows, query]);

  return (
    <div className="min-w-0 space-y-4">
      <PageHeader
        eyebrow="Admin Portal"
        title="Orders"
        description="Every order, who placed it and where it stands. Void unpaid invoices or cancel a plan; every cancel is recorded in the audit log."
      />

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {[
          { id: "", label: "All orders", value: num(data.total) || rows.length },
          { id: "pending", label: "Awaiting payment", value: num(groups.pending) },
          { id: "active", label: "Active", value: num(groups.active) },
          { id: "closed", label: "Closed", value: num(groups.closed) },
        ].map((c) => (
          <button
            key={c.id || "all"}
            type="button"
            onClick={() => setStatus(c.id)}
            className={cn(
              "rounded-[var(--radius-os)] border bg-[var(--surface-2)] px-4 py-3 text-left transition-colors",
              status === c.id ? "border-[var(--accent)]" : "border-[var(--border)] hover:border-[var(--border-strong)]",
            )}
          >
            <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[var(--fg-subtle)]">{c.label}</p>
            <p className="mt-1 text-2xl font-semibold tabular-nums">{ordersQ.data ? c.value || 0 : "—"}</p>
          </button>
        ))}
      </div>

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--fg-subtle)]" />
          <Input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search by order, customer email or name"
            className="pl-9"
            aria-label="Search orders"
          />
        </div>
        <div className="flex flex-wrap gap-1.5" role="tablist" aria-label="Filter orders">
          {FILTERS.map((f) => (
            <button
              key={f.id || "all"}
              type="button"
              role="tab"
              aria-selected={status === f.id}
              onClick={() => setStatus(f.id)}
              className={cn(
                "rounded-full border px-3 py-1.5 text-xs font-medium",
                status === f.id
                  ? "border-[var(--accent)] bg-[color-mix(in_srgb,var(--accent)_14%,transparent)] text-[var(--fg)]"
                  : "border-[var(--border)] text-[var(--fg-muted)] hover:text-[var(--fg)]",
              )}
            >
              {f.label}
            </button>
          ))}
        </div>
      </div>

      {ordersQ.isLoading ? (
        <DeskSkeleton rows={6} />
      ) : ordersQ.isError ? (
        <DeskError message="Orders could not be loaded." onRetry={() => ordersQ.refetch()} />
      ) : filtered.length === 0 ? (
        <DeskEmpty icon={Receipt} title="No orders match" description="Change the search or the filter." />
      ) : (
        <div className="overflow-hidden rounded-[var(--radius-os)] border border-[var(--border)]">
          <div className="hidden grid-cols-[1.3fr_1.8fr_0.9fr_0.7fr_1fr_1fr] gap-3 border-b border-[var(--border)] bg-[var(--surface-2)] px-4 py-2 text-[10px] font-semibold uppercase tracking-[0.12em] text-[var(--fg-subtle)] lg:grid">
            <span>Order</span>
            <span>Customer</span>
            <span>Plan</span>
            <span>Amount</span>
            <span>Status</span>
            <span>Created</span>
          </div>
          <ul className="divide-y divide-[var(--border)]">
            {filtered.map((o) => (
              <li key={o.id}>
                <button
                  type="button"
                  onClick={() => setOpen(o)}
                  className="grid w-full grid-cols-1 gap-1.5 px-4 py-3 text-left hover:bg-[var(--surface-2)] lg:grid-cols-[1.3fr_1.8fr_0.9fr_0.7fr_1fr_1fr] lg:items-center lg:gap-3"
                >
                  <span className="flex items-center justify-between gap-2 lg:block">
                    <span className="truncate font-mono text-xs text-[var(--fg)]">{o.order_code}</span>
                    <span className="lg:hidden">
                      <Badge tone={statusTone(o.status)}>{STATUS_LABEL[o.status] ?? o.status}</Badge>
                    </span>
                  </span>
                  <span className="min-w-0">
                    <span className="block truncate text-sm font-medium text-[var(--fg)]">{o.customer_name || o.customer_email || "Unknown"}</span>
                    {o.customer_name && o.customer_email ? (
                      <span className="block truncate text-xs text-[var(--fg-muted)]">{o.customer_email}</span>
                    ) : null}
                  </span>
                  <span className="text-sm text-[var(--fg-muted)] lg:text-[var(--fg)]">
                    <span className="lg:hidden">{o.plan_name} · {money(o.amount_usd, o.currency)} · {formatDate(o.created_at)}</span>
                    <span className="hidden lg:inline">{o.plan_name}</span>
                  </span>
                  <span className="hidden text-sm tabular-nums lg:block">{money(o.amount_usd, o.currency)}</span>
                  <span className="hidden lg:block">
                    <Badge tone={statusTone(o.status)}>{STATUS_LABEL[o.status] ?? o.status}</Badge>
                  </span>
                  <span className="hidden text-xs text-[var(--fg-muted)] lg:block">{formatDate(o.created_at)}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
      {filtered.length > 0 ? (
        <p className="text-xs text-[var(--fg-subtle)]">
          Showing {filtered.length} of {num(data.total) || rows.length} orders. Tap an order for details.
        </p>
      ) : null}
      <OrderDialog order={open} onClose={() => setOpen(null)} canCancel={isOwner} />
    </div>
  );
}
