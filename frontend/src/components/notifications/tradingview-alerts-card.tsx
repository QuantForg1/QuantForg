"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Copy, RefreshCw, Trash2, Webhook } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { apiServerOrigin } from "@/lib/connect/api";
import { tradersApi } from "@/lib/traders/api";

export function TradingViewAlertsCard() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["hooks"], queryFn: tradersApi.hook });
  const [url, setUrl] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const rotate = useMutation({
    mutationFn: tradersApi.rotateHook,
    onSuccess: async (d) => {
      setUrl(`${apiServerOrigin()}${d.path}`);
      await qc.invalidateQueries({ queryKey: ["hooks"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });
  const del = useMutation({
    mutationFn: tradersApi.deleteHook,
    onSuccess: async () => {
      setUrl(null);
      toast.success("Alert URL turned off.");
      await qc.invalidateQueries({ queryKey: ["hooks"] });
    },
  });
  const d = q.data;
  return (
    <Card>
      <CardContent className="p-5">
        <div className="flex items-start gap-3">
          <span className="flex size-10 shrink-0 items-center justify-center rounded-full bg-[var(--accent-soft)] text-[var(--accent)]">
            <Webhook className="size-5" aria-hidden />
          </span>
          <div className="min-w-0">
            <p className="text-base font-semibold text-[var(--fg)]">TradingView alerts</p>
            <p className="mt-1 text-sm leading-6 text-[var(--fg-muted)]">
              Get your TradingView alerts on your phone and Telegram. Alerts are only messages: they never place a trade.
            </p>
          </div>
        </div>
        {url ? (
          <div className="mt-4 space-y-3">
            <div className="rounded-[var(--radius-sm)] border border-[var(--warning)] bg-[var(--warning-soft)] px-3 py-2 text-xs text-[var(--fg)]">
              Copy this URL now. It is private and shown only once. Anyone with it can send you alerts.
            </div>
            <div className="flex min-w-0 gap-2">
              <input readOnly value={url} className="h-11 min-w-0 flex-1 rounded-[var(--radius-sm)] border border-[var(--border-strong)] bg-[var(--surface-2)] px-3 font-mono text-xs" aria-label="Webhook URL" />
              <Button
                variant="secondary"
                className="h-11"
                onClick={() =>
                  void navigator.clipboard.writeText(url).then(() => {
                    setCopied(true);
                    setTimeout(() => setCopied(false), 1500);
                  })
                }
              >
                {copied ? <Check className="size-4" aria-hidden /> : <Copy className="size-4" aria-hidden />}
              </Button>
            </div>
            <ol className="list-decimal space-y-1 pl-5 text-sm text-[var(--fg-muted)]">
              <li>In TradingView, create or edit an alert and open Notifications.</li>
              <li>Tick Webhook URL and paste this address.</li>
              <li>Write the alert message, for example: XAUUSD broke 4,050 on H1.</li>
            </ol>
          </div>
        ) : null}
        <div className="mt-4 flex flex-wrap gap-2">
          <Button onClick={() => rotate.mutate()} disabled={rotate.isPending}>
            {d?.enabled ? <RefreshCw className="size-4" aria-hidden /> : null}
            {d?.enabled ? "Get a new URL" : "Create my alert URL"}
          </Button>
          {d?.enabled ? (
            <Button variant="ghost" onClick={() => del.mutate()} disabled={del.isPending}>
              <Trash2 className="size-4" aria-hidden /> Turn off
            </Button>
          ) : null}
        </div>
        {d && d.events.length > 0 ? (
          <div className="mt-5 border-t border-[var(--border)] pt-4">
            <p className="mb-2 text-sm font-semibold text-[var(--fg)]">Recent alerts</p>
            <ul className="divide-y divide-[var(--border)]">
              {d.events.slice(0, 8).map((e) => (
                <li key={e.id} className="py-2.5">
                  <div className="flex items-baseline justify-between gap-3">
                    <p className="truncate text-sm font-medium text-[var(--fg)]">{e.title}</p>
                    <span className="shrink-0 text-xs text-[var(--fg-subtle)]">
                      {new Date(e.received_at).toLocaleString(undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })}
                    </span>
                  </div>
                  {e.body !== e.title ? <p className="mt-0.5 line-clamp-2 whitespace-pre-line text-xs text-[var(--fg-muted)]">{e.body}</p> : null}
                </li>
              ))}
            </ul>
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}
