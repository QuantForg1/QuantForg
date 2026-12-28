"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useState } from "react";
import { toast } from "sonner";
import { PageMotion } from "@/components/desk/motion";
import { PageHeader } from "@/components/layout/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import { ago, copyApi, fmtPrice } from "@/lib/copy/api";
import { cn } from "@/lib/utils";

function errText(e: unknown): string {
  return e instanceof Error ? e.message : "Something went wrong. Try again.";
}

function Stat({ label, value }: { label: string; value: number | string }) {
  return (
    <div className="rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-4">
      <p className="text-[11px] font-medium uppercase tracking-wide text-[var(--fg-subtle)]">{label}</p>
      <p className="mt-1 text-xl font-semibold tabular-nums text-[var(--fg)]">{value}</p>
    </div>
  );
}

export default function CopyTradingAdminPage() {
  const qc = useQueryClient();
  const overview = useQuery({ queryKey: ["copy-admin"], queryFn: copyApi.overview, refetchInterval: 15_000 });
  const [phrase, setPhrase] = useState("");
  const [test, setTest] = useState({ side: "BUY" as "BUY" | "SELL", entry: "", sl: "", tp: "" });
  const refresh = () => void qc.invalidateQueries({ queryKey: ["copy-admin"] });
  const control = useMutation({
    mutationFn: copyApi.setControl,
    onSuccess: () => {
      setPhrase("");
      toast.success("Saved");
      refresh();
    },
    onError: (e) => toast.error(errText(e)),
  });
  const sendTest = useMutation({
    mutationFn: () =>
      copyApi.testSignal({ side: test.side, entry: Number(test.entry), sl: Number(test.sl), tp: Number(test.tp) }),
    onSuccess: () => {
      toast.success("Test signal sent to demo accounts");
      refresh();
    },
    onError: (e) => toast.error(errText(e)),
  });
  const close = useMutation({
    mutationFn: (id: string) => copyApi.closeSignal(id),
    onSuccess: () => {
      toast.success("Signal closed. Followers' EAs close their copies.");
      refresh();
    },
    onError: (e) => toast.error(errText(e)),
  });
  const data = overview.data;
  const ctl = data?.control;
  const requiredPhrase = data?.confirmation_phrase ?? "";

  return (
    <div>
      <PageHeader
        eyebrow="Owner"
        title="Copy trading control"
        description="Customers copy the robot's gold trades with the QuantForg Copy EA on their own MT5. Demo accounts copy while copy trading is on. Real accounts also need the live switch below and each customer's own confirmation."
        actions={
          <div className="flex flex-wrap gap-2">
            <Button asChild size="sm" variant="secondary">
              <Link href="/admin">Admin home</Link>
            </Button>
            <Button asChild size="sm" variant="outline">
              <Link href="/copy-trading">Customer page</Link>
            </Button>
          </div>
        }
      />
      <PageMotion>
        {overview.isError ? <p className="text-sm text-[var(--danger)]">{errText(overview.error)}</p> : null}
        {data && ctl ? (
          <div className="space-y-5">
            <div className="grid gap-3 sm:grid-cols-4">
              <Stat label="Accounts" value={data.stats.followers} />
              <Stat label="EA online" value={data.stats.online} />
              <Stat label="Real accounts" value={data.stats.real_accounts} />
              <Stat label="Real confirmed" value={data.stats.live_acknowledged} />
            </div>

            <Card>
              <CardContent className="space-y-4 p-5">
                <div className="flex items-center justify-between gap-3">
                  <div>
                    <p className="font-semibold text-[var(--fg)]">Copy trading</p>
                    <p className="text-sm text-[var(--fg-muted)]">
                      Off stops every new copy at once (demo and real). Open copies keep their stop and target, and closes still go through.
                    </p>
                  </div>
                  <Switch
                    checked={ctl.enabled}
                    onCheckedChange={(v) => control.mutate({ enabled: v })}
                    aria-label="Copy trading on"
                    disabled={control.isPending}
                    tone="success"
                  />
                </div>
                <div className="border-t border-[var(--border)] pt-4">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="font-semibold text-[var(--fg)]">Real-money accounts</p>
                    <Badge tone={ctl.live_enabled ? "danger" : "neutral"}>{ctl.live_enabled ? "OPEN" : "CLOSED"}</Badge>
                  </div>
                  {ctl.live_enabled ? (
                    <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
                      <p className="text-sm text-[var(--fg-muted)]">
                        Customers who confirmed on their real accounts are copying real money. Changed {ago(ctl.updated_at)}.
                      </p>
                      <Button variant="danger" size="sm" disabled={control.isPending} onClick={() => control.mutate({ live_enabled: false })}>
                        Close real-money copying
                      </Button>
                    </div>
                  ) : (
                    <div className="mt-2 space-y-2">
                      <p className="text-sm text-[var(--fg-muted)]">
                        To open real-money copying, type <strong className="font-mono">{requiredPhrase}</strong>
                      </p>
                      <div className="flex flex-wrap gap-2">
                        <Input value={phrase} onChange={(e) => setPhrase(e.target.value)} placeholder={requiredPhrase} className="min-w-0 flex-1" />
                        <Button
                          disabled={phrase.trim() !== requiredPhrase || control.isPending}
                          onClick={() => control.mutate({ live_enabled: true, confirmation_phrase: phrase.trim() })}
                        >
                          Open real-money copying
                        </Button>
                      </div>
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardContent className="space-y-3 p-5">
                <p className="font-semibold text-[var(--fg)]">Test signal (demo accounts only)</p>
                <p className="text-sm text-[var(--fg-muted)]">
                  Sends a gold signal that only demo accounts receive, to check an EA end to end. Real accounts never see it. Use current
                  prices: the EA enters only near the entry, within 10 minutes.
                </p>
                <div className="flex flex-wrap items-end gap-2">
                  <div className="flex gap-1">
                    {(["BUY", "SELL"] as const).map((s) => (
                      <Button key={s} size="sm" variant={test.side === s ? "default" : "secondary"} onClick={() => setTest({ ...test, side: s })}>
                        {s}
                      </Button>
                    ))}
                  </div>
                  {(["entry", "sl", "tp"] as const).map((k) => (
                    <label key={k} className="text-xs text-[var(--fg-muted)]">
                      {k === "entry" ? "Entry" : k === "sl" ? "Stop" : "Target"}
                      <Input inputMode="decimal" value={test[k]} onChange={(e) => setTest({ ...test, [k]: e.target.value })} className="mt-1 w-28" />
                    </label>
                  ))}
                  <Button disabled={sendTest.isPending || !test.entry || !test.sl || !test.tp} onClick={() => sendTest.mutate()}>
                    Send to demo
                  </Button>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardContent className="p-5">
                <p className="font-semibold text-[var(--fg)]">Signals (last 24 hours)</p>
                {data.signals.length === 0 ? (
                  <p className="mt-2 text-sm text-[var(--fg-muted)]">None yet. Robot trades appear here when it opens them.</p>
                ) : (
                  <ul className="mt-3 divide-y divide-[var(--border)]">
                    {data.signals.map((s) => (
                      <li key={s.id} className="flex flex-wrap items-center justify-between gap-2 py-2 text-sm tabular-nums">
                        <span>
                          <span className={cn("font-medium", s.side === "BUY" ? "text-[var(--success)]" : "text-[var(--danger)]")}>{s.side}</span>{" "}
                          {fmtPrice(s.entry)} · SL {fmtPrice(s.sl)} · TP {fmtPrice(s.tp)}{" "}
                          {s.test ? <Badge tone="accent">test</Badge> : null}{" "}
                          <span className="text-[var(--fg-subtle)]">{ago(s.created_at)}</span>
                        </span>
                        {s.status === "open" ? (
                          <Button size="sm" variant="outline" disabled={close.isPending} onClick={() => close.mutate(s.id)}>
                            Close for followers
                          </Button>
                        ) : (
                          <Badge>{s.close_reason?.replace("_", " ") ?? "closed"}</Badge>
                        )}
                      </li>
                    ))}
                  </ul>
                )}
              </CardContent>
            </Card>
          </div>
        ) : null}
      </PageMotion>
    </div>
  );
}
