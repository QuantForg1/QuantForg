"use client";

import { useQuery } from "@tanstack/react-query";
import { DeskError, DeskSkeleton } from "@/components/desk/primitives";
import { PageHeader } from "@/components/layout/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { problem, when } from "@/components/wallet/wallet-parts";
import { identityApi } from "@/lib/api/endpoints";
import { asList, asRecord, num, str } from "@/lib/desk";

const STATE: Record<string, { label: string; tone: "success" | "warning" | "danger" | "neutral" }> = {
  not_started: { label: "Not started", tone: "neutral" },
  in_progress: { label: "In progress", tone: "neutral" },
  in_review: { label: "Needs review", tone: "warning" },
  approved: { label: "Verified", tone: "success" },
  test_passed: { label: "Test only", tone: "neutral" },
  declined: { label: "Declined", tone: "danger" },
  expired: { label: "Not finished", tone: "neutral" },
};

/** "POOR_IMAGE_QUALITY" -> "Poor image quality" */
function words(code: string): string {
  const text = code.replaceAll("_", " ").toLowerCase();
  return text.charAt(0).toUpperCase() + text.slice(1);
}

export function VerificationDesk() {
  const q = useQuery({ queryKey: ["identity", "desk"], queryFn: identityApi.desk, retry: 1, refetchInterval: 30_000 });
  if (q.isLoading) return <DeskSkeleton rows={5} />;
  if (q.isError) return <DeskError message={problem(q.error)} onRetry={() => void q.refetch()} />;
  const data = asRecord(q.data);
  const counts = asRecord(data.counts);
  const rows = asList(data.rows).map(asRecord);
  return (
    <div className="mx-auto w-full max-w-5xl space-y-5">
      <PageHeader
        eyebrow="Customers"
        title="Identity checks"
        description="Who is verified, and who needs a decision. Documents are seen and decided in Didit."
        actions={
          <Button asChild variant="secondary">
            <a href="https://business.didit.me" target="_blank" rel="noreferrer">
              Open Didit
            </a>
          </Button>
        }
      />
      {data.ready === true ? null : (
        <p
          role="note"
          className="rounded-[var(--radius-os)] border border-[var(--warning)]/40 bg-[var(--warning-soft)] px-4 py-3 text-sm"
        >
          <strong>Not connected.</strong> Set DIDIT_API_KEY and DIDIT_WORKFLOW_ID on the server. Customers see that
          verification opens soon.
        </p>
      )}
      <Card>
        <dl className="grid grid-cols-3 gap-4 p-5 text-sm sm:p-6">
          {(
            [
              ["Verified", counts.verified],
              ["Needs review", counts.in_review],
              ["Declined", counts.declined],
            ] as const
          ).map(([label, value]) => (
            <div key={label}>
              <dt className="text-[var(--fg-muted)]">{label}</dt>
              <dd className="mt-1 text-xl font-semibold tabular-nums">{num(value, 0)}</dd>
            </div>
          ))}
        </dl>
      </Card>
      <Card className="overflow-hidden">
        <CardHeader>
          <CardTitle>Checks</CardTitle>
        </CardHeader>
        {rows.length === 0 ? (
          <CardContent className="py-10 text-center text-sm text-[var(--fg-muted)]">
            No one has started a check yet.
          </CardContent>
        ) : (
          <ul className="divide-y divide-[var(--border)]">
            {rows.map((r) => {
              const state = STATE[str(r.state)] ?? { label: str(r.state), tone: "neutral" as const };
              const reasons = asList(r.reasons).map((x) => words(str(x)));
              return (
                <li key={str(r.session_id)} className="flex items-start justify-between gap-3 px-4 py-4 sm:px-6">
                  <div className="min-w-0">
                    <p className="break-all text-sm font-medium">{str(r.email)}</p>
                    <p className="mt-0.5 text-xs text-[var(--fg-muted)]">
                      {[when(r.decided_at ?? r.created_at), str(r.document_type, ""), str(r.country, "")]
                        .filter(Boolean)
                        .join(" · ")}
                    </p>
                    {reasons.length ? <p className="mt-1 text-xs">{reasons.join(", ")}</p> : null}
                  </div>
                  <Badge tone={state.tone} className="shrink-0">
                    {state.label}
                  </Badge>
                </li>
              );
            })}
          </ul>
        )}
      </Card>
    </div>
  );
}
