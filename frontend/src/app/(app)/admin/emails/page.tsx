"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import { CheckCircle2, Mail, Send, XCircle } from "lucide-react";
import { useMemo, useState } from "react";
import { toast } from "sonner";
import { DeskError, DeskSkeleton } from "@/components/desk/primitives";
import { PageHeader } from "@/components/layout/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { formatDate } from "@/lib/admin/admin-format";
import { emailApi, type EmailTemplateRow } from "@/lib/email/api";
import { cn } from "@/lib/utils";

function errText(e: unknown) {
  return e instanceof Error ? e.message : "Something went wrong.";
}

function StatusLine({ ok, label, detail }: { ok: boolean; label: string; detail: string }) {
  const Icon = ok ? CheckCircle2 : XCircle;
  return (
    <div className="flex gap-3">
      <Icon className={cn("mt-0.5 h-5 w-5 shrink-0", ok ? "text-[var(--success)]" : "text-[var(--warning)]")} aria-hidden />
      <div className="min-w-0">
        <p className="text-sm font-medium text-[var(--fg)]">{label}</p>
        <p className="break-words text-xs leading-relaxed text-[var(--fg-muted)]">{detail}</p>
      </div>
    </div>
  );
}

export default function AdminEmailsPage() {
  const overview = useQuery({ queryKey: ["email-admin"], queryFn: emailApi.overview, refetchInterval: 30_000, retry: false });
  const [selected, setSelected] = useState<string | null>(null);
  const [view, setView] = useState<"html" | "text">("html");
  const data = overview.data;
  const groups = useMemo(() => {
    const out = new Map<string, EmailTemplateRow[]>();
    for (const t of data?.templates ?? []) {
      const list = out.get(t.category_label) ?? [];
      list.push(t);
      out.set(t.category_label, list);
    }
    return Array.from(out.entries());
  }, [data?.templates]);
  const current = selected ?? data?.templates[0]?.key ?? null;
  const preview = useQuery({
    queryKey: ["email-render", current],
    queryFn: () => emailApi.render(current!),
    enabled: !!current,
    staleTime: 60_000,
  });
  const test = useMutation({
    mutationFn: (key: string) => emailApi.sendTest(key),
    onSuccess: (r) =>
      r.status === "sent"
        ? toast.success(`Test email sent to ${r.to}`)
        : toast.message(`Not sent: ${r.reason.replaceAll("_", " ")}`),
    onError: (e) => toast.error(errText(e)),
  });
  const stats = data?.stats_30d ?? {};

  return (
    <div className="min-w-0 space-y-4">
      <PageHeader
        eyebrow="Admin Portal"
        title="Emails"
        description="Every email QuantForg sends, in one design. Preview each template, send yourself a test and check delivery."
      />
      {overview.isLoading ? <DeskSkeleton rows={6} /> : null}
      {overview.isError ? <DeskError message={errText(overview.error)} onRetry={() => overview.refetch()} /> : null}
      {data ? (
        <>
          <div className="grid gap-3 lg:grid-cols-[1.4fr_1fr]">
            <Card>
              <CardContent className="space-y-4 p-5">
                <StatusLine
                  ok={data.provider_configured}
                  label={data.provider_configured ? "Sending is on (Resend)" : "Sending is off"}
                  detail={
                    data.provider_configured
                      ? "Billing, security, support, Academy and trading emails go out with the QuantForg design."
                      : "Set RESEND_API_KEY on Railway to send emails."
                  }
                />
                <StatusLine
                  ok={data.auth_hook_configured}
                  label={data.auth_hook_configured ? "Sign-up and password emails use these templates" : "Sign-in emails: one step left"}
                  detail={
                    data.auth_hook_configured
                      ? "Supabase sends every auth email through QuantForg (Send Email hook)."
                      : `Supabase still sends sign-up, password and security emails itself. In Supabase → Authentication → Hooks, add a Send Email hook (HTTPS) with this URL: ${data.auth_hook_url}. Then put the hook secret in Railway as SEND_EMAIL_HOOK_SECRET.`
                  }
                />
              </CardContent>
            </Card>
            <div className="grid grid-cols-3 gap-3">
              {(["sent", "skipped", "failed"] as const).map((k) => (
                <div key={k} className="rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--surface-2)] p-4">
                  <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[var(--fg-subtle)]">{k} · 30d</p>
                  <p className="mt-1 text-2xl font-semibold tabular-nums">{stats[k] ?? 0}</p>
                </div>
              ))}
            </div>
          </div>

          <div className="grid gap-4 lg:grid-cols-[minmax(0,320px)_minmax(0,1fr)]">
            <Card className="lg:max-h-[78vh] lg:overflow-y-auto">
              <CardContent className="space-y-4 p-3">
                {groups.map(([label, items]) => (
                  <div key={label}>
                    <p className="mb-1 px-2 text-[10px] font-semibold uppercase tracking-[0.14em] text-[var(--fg-subtle)]">
                      {label}
                    </p>
                    <ul className="space-y-0.5">
                      {items.map((t) => (
                        <li key={t.key}>
                          <button
                            type="button"
                            onClick={() => setSelected(t.key)}
                            className={cn(
                              "w-full rounded-lg px-3 py-2 text-left transition-colors",
                              current === t.key ? "bg-[color-mix(in_srgb,var(--accent)_16%,transparent)] text-[var(--fg)]" : "text-[var(--fg-muted)] hover:bg-[var(--surface-2)] hover:text-[var(--fg)]",
                            )}
                          >
                            <span className="block text-[13px] font-medium">{t.name}</span>
                            <span className="block truncate text-[11px] text-[var(--fg-subtle)]">{t.subject}</span>
                          </button>
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
              </CardContent>
            </Card>

            <Card className="min-w-0">
              <CardContent className="space-y-3 p-4">
                {preview.data ? (
                  <>
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-semibold text-[var(--fg)]">{preview.data.subject}</p>
                        <p className="truncate text-xs text-[var(--fg-muted)]">{preview.data.preheader}</p>
                      </div>
                      <div className="flex gap-2">
                        <div className="flex rounded-lg border border-[var(--border)] p-0.5">
                          {(["html", "text"] as const).map((v) => (
                            <button
                              key={v}
                              type="button"
                              onClick={() => setView(v)}
                              className={cn("rounded-md px-2.5 py-1 text-xs", view === v ? "bg-[var(--surface-2)] text-[var(--fg)]" : "text-[var(--fg-muted)]")}
                            >
                              {v === "html" ? "Design" : "Plain text"}
                            </button>
                          ))}
                        </div>
                        <Button size="sm" disabled={!current || test.isPending} onClick={() => current && test.mutate(current)}>
                          <Send className="mr-1.5 h-4 w-4" aria-hidden /> Send me a test
                        </Button>
                      </div>
                    </div>
                    {view === "html" ? (
                      <iframe
                        title="Email preview"
                        srcDoc={preview.data.html}
                        sandbox="allow-same-origin"
                        className="h-[70vh] w-full rounded-[var(--radius-os)] border border-[var(--border)] bg-[#061B35]"
                      />
                    ) : (
                      <pre className="h-[70vh] overflow-auto whitespace-pre-wrap rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--surface-2)] p-4 font-mono text-xs leading-relaxed text-[var(--fg)]">
                        {preview.data.text}
                      </pre>
                    )}
                  </>
                ) : (
                  <DeskSkeleton rows={8} />
                )}
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardContent className="p-4 sm:p-5">
              <p className="mb-3 flex items-center gap-2 text-sm font-semibold text-[var(--fg)]">
                <Mail className="h-4 w-4" aria-hidden /> Delivery log
              </p>
              {data.recent.length === 0 ? (
                <p className="text-sm text-[var(--fg-muted)]">No emails sent yet with the new system.</p>
              ) : (
                <ul className="divide-y divide-[var(--border)]">
                  {data.recent.map((r) => (
                    <li key={r.id} className="flex flex-wrap items-center justify-between gap-2 py-2 text-sm">
                      <span className="min-w-0">
                        <span className="block truncate text-[var(--fg)]">{r.subject}</span>
                        <span className="block truncate text-xs text-[var(--fg-muted)]">
                          {r.to_email} · {r.template_key}
                          {r.error ? ` · ${r.error}` : ""}
                        </span>
                      </span>
                      <span className="flex items-center gap-2">
                        <Badge tone={r.status === "sent" ? "success" : r.status === "failed" ? "danger" : "neutral"}>{r.status}</Badge>
                        <span className="text-xs text-[var(--fg-subtle)]">{formatDate(r.created_at)}</span>
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>
        </>
      ) : null}
    </div>
  );
}
