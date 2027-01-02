"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Copy, ExternalLink, Globe, Share2 } from "lucide-react";
import Link from "next/link";
import { connectHref } from "@/lib/connect/broker-return";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { PageMotion } from "@/components/desk/motion";
import { PageHeader } from "@/components/layout/page-header";
import { TraderProfileView } from "@/components/traders/trader-profile-view";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Switch } from "@/components/ui/switch";
import { apiFetch } from "@/lib/api/client";
import { tradersApi, type ProfileSettings, type PublicTrader } from "@/lib/traders/api";

const field =
  "h-11 w-full min-w-0 rounded-[var(--radius-sm)] border border-[var(--border-strong)] bg-[var(--surface-2)] px-3 text-base text-[var(--fg)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)] sm:text-sm";

export default function PublicProfileSettingsPage() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["traders", "me"], queryFn: tradersApi.mine });
  const [f, setF] = useState<ProfileSettings>({ handle: "", enabled: false, account_id: null, show_money: false, bio: "" });
  const [copied, setCopied] = useState(false);
  useEffect(() => {
    if (q.data?.settings) setF({ ...q.data.settings, bio: q.data.settings.bio ?? "" });
    else if (q.data?.accounts[0]) setF((x) => ({ ...x, account_id: x.account_id ?? q.data!.accounts[0].id }));
  }, [q.data]);
  const live = q.data?.settings?.enabled ? q.data.settings.handle : null;
  const preview = useQuery({
    queryKey: ["traders", "public", live],
    queryFn: () => apiFetch<PublicTrader>(`/traders/${live}`),
    enabled: Boolean(live),
    retry: false,
  });
  const save = useMutation({
    mutationFn: () => tradersApi.save({ ...f, handle: f.handle.trim(), bio: f.bio?.trim() || null }),
    onSuccess: async (d) => {
      toast.success(d.settings.enabled ? "Your profile is public." : "Saved. Your profile is private.");
      await qc.invalidateQueries({ queryKey: ["traders"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });
  const url = live && typeof window !== "undefined" ? `${window.location.origin}/t/${live}` : null;

  return (
    <PageMotion>
      <PageHeader
        eyebrow="Community"
        title="Public profile"
        description="Share a page with your verified results in percent. Balances and money stay hidden unless you choose to show them."
      />
      {q.isLoading ? <div className="h-64 animate-pulse rounded-[var(--radius-os)] bg-[var(--surface-2)]" /> : null}
      {q.isError ? (
        <Card>
          <CardContent className="p-5 text-sm text-[var(--fg-muted)]">
            Your profile settings could not be loaded.{" "}
            <button className="underline" onClick={() => void q.refetch()}>
              Try again
            </button>
          </CardContent>
        </Card>
      ) : null}
      {q.data ? (
        <div className="space-y-5">
          {q.data.accounts.length === 0 ? (
            <Card>
              <CardContent className="flex flex-col gap-3 p-5 sm:flex-row sm:items-center sm:justify-between">
                <p className="text-sm text-[var(--fg-muted)]">Connect your MT5 account first. Your profile shows that account&apos;s results.</p>
                <Button asChild className="h-11 shrink-0">
                  <Link href={connectHref("profile")}>Connect MT5 account</Link>
                </Button>
              </CardContent>
            </Card>
          ) : (
            <Card>
              <CardContent className="space-y-4 p-5">
                <div className="flex items-center justify-between gap-4 rounded-[var(--radius-sm)] border border-[var(--border)] bg-[var(--surface-2)] px-4 py-3">
                  <div className="flex min-w-0 items-center gap-3">
                    <Globe className="size-5 shrink-0 text-[var(--accent)]" aria-hidden />
                    <div className="min-w-0">
                      <p className="text-sm font-medium text-[var(--fg)]">Public profile</p>
                      <p className="text-xs text-[var(--fg-subtle)]">Anyone with the link can see it</p>
                    </div>
                  </div>
                  <Switch checked={f.enabled} onCheckedChange={(v) => setF((x) => ({ ...x, enabled: v }))} aria-label="Public profile" />
                </div>
                <div className="grid gap-4 sm:grid-cols-2">
                  <label className="block min-w-0">
                    <span className="mb-1 block text-xs font-medium text-[var(--fg-muted)]">Your name on QuantForg</span>
                    <span className="relative block">
                      <span className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-sm text-[var(--fg-subtle)]">@</span>
                      <input
                        className={`${field} pl-7`}
                        value={f.handle}
                        maxLength={24}
                        placeholder="kigali_gold"
                        autoCapitalize="none"
                        autoComplete="off"
                        spellCheck={false}
                        onChange={(e) => setF((x) => ({ ...x, handle: e.target.value.toLowerCase().replace(/[^a-z0-9_]/g, "") }))}
                      />
                    </span>
                    <span className="mt-1 block text-[11px] text-[var(--fg-subtle)]">3 to 24 letters, numbers or _</span>
                  </label>
                  <label className="block min-w-0">
                    <span className="mb-1 block text-xs font-medium text-[var(--fg-muted)]">Account to show</span>
                    <select className={field} value={f.account_id ?? ""} onChange={(e) => setF((x) => ({ ...x, account_id: e.target.value || null }))}>
                      {q.data.accounts.map((a) => (
                        <option key={a.id} value={a.id}>
                          {a.label} · {a.trade_mode === "real" ? "live" : a.trade_mode ?? "MT5"}
                          {a.source === "upload" ? " · uploaded" : ""}
                        </option>
                      ))}
                    </select>
                    <span className="mt-1 block text-[11px] text-[var(--fg-subtle)]">Only accounts connected on the Broker page get the verified badge</span>
                  </label>
                </div>
                <label className="block">
                  <span className="mb-1 block text-xs font-medium text-[var(--fg-muted)]">Short bio (optional)</span>
                  <textarea
                    className={`${field} h-24 resize-none py-2.5`}
                    maxLength={280}
                    value={f.bio ?? ""}
                    placeholder="Gold trader from Kigali. London session, 1% risk."
                    onChange={(e) => setF((x) => ({ ...x, bio: e.target.value }))}
                  />
                </label>
                <div className="flex items-center justify-between gap-4 rounded-[var(--radius-sm)] border border-[var(--border)] px-4 py-3">
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-[var(--fg)]">Show money amounts</p>
                    <p className="text-xs text-[var(--fg-subtle)]">Off: only percentages are shown</p>
                  </div>
                  <Switch checked={f.show_money} onCheckedChange={(v) => setF((x) => ({ ...x, show_money: v }))} aria-label="Show money amounts" />
                </div>
                <Button className="h-11 w-full sm:w-auto" onClick={() => save.mutate()} disabled={save.isPending || f.handle.trim().length < 3}>
                  {save.isPending ? "Saving…" : "Save"}
                </Button>
              </CardContent>
            </Card>
          )}

          {url ? (
            <Card>
              <CardContent className="flex flex-col gap-3 p-5 sm:flex-row sm:items-center">
                <Share2 className="hidden size-5 shrink-0 text-[var(--accent)] sm:block" aria-hidden />
                <input readOnly value={url} className={`${field} font-mono text-xs`} aria-label="Profile link" />
                <div className="flex shrink-0 gap-2">
                  <Button
                    variant="secondary"
                    onClick={() =>
                      void navigator.clipboard.writeText(url).then(() => {
                        setCopied(true);
                        setTimeout(() => setCopied(false), 1500);
                      })
                    }
                  >
                    {copied ? <Check className="size-4" aria-hidden /> : <Copy className="size-4" aria-hidden />}
                    {copied ? "Copied" : "Copy"}
                  </Button>
                  <Button asChild variant="secondary">
                    <a href={url} target="_blank" rel="noreferrer">
                      <ExternalLink className="size-4" aria-hidden /> Open
                    </a>
                  </Button>
                </div>
              </CardContent>
            </Card>
          ) : null}

          {preview.data ? (
            <div>
              <p className="mb-3 text-sm font-semibold text-[var(--fg)]">What others see</p>
              <TraderProfileView t={preview.data} />
            </div>
          ) : null}
        </div>
      ) : null}
    </PageMotion>
  );
}
