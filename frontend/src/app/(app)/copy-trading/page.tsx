"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Check, Copy, Download, KeyRound, Plus, ShieldCheck, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { PageMotion } from "@/components/desk/motion";
import { PageHeader } from "@/components/layout/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import {
  ago,
  copyApi,
  copyEaUrl,
  copyServerOrigin,
  fmtPrice,
  type CopyFollower,
  type CopyStatus,
} from "@/lib/copy/api";
import { cn } from "@/lib/utils";

function errText(e: unknown): string {
  return e instanceof Error ? e.message : "Something went wrong. Try again.";
}

function CopyField({ label, value }: { label: string; value: string }) {
  const [done, setDone] = useState(false);
  return (
    <div className="min-w-0">
      <p className="mb-1 text-xs font-medium text-[var(--fg-muted)]">{label}</p>
      <div className="flex items-center gap-2">
        <code className="min-w-0 flex-1 truncate rounded-[var(--radius-sm)] border border-[var(--border)] bg-[var(--surface-2)] px-3 py-2 font-mono text-xs text-[var(--fg)]">
          {value}
        </code>
        <Button
          type="button"
          size="sm"
          variant="secondary"
          aria-label={`Copy ${label}`}
          onClick={() => {
            void navigator.clipboard?.writeText(value).then(
              () => {
                setDone(true);
                setTimeout(() => setDone(false), 1500);
              },
              () => toast.error("Copy failed. Select the text and copy it."),
            );
          }}
        >
          {done ? <Check className="h-4 w-4" aria-hidden /> : <Copy className="h-4 w-4" aria-hidden />}
        </Button>
      </div>
    </div>
  );
}

function KeyDialog({ open, onClose, keyValue, title }: { open: boolean; onClose: () => void; keyValue: string | null; title: string }) {
  return (
    <Dialog open={open} onOpenChange={(v) => (!v ? onClose() : undefined)}>
      <DialogContent className="max-w-lg">
        <DialogTitle>{title}</DialogTitle>
        <DialogDescription>
          This key is shown once. Paste it into the QuantForg Copy EA on your MT5 terminal.
        </DialogDescription>
        <div className="mt-4 space-y-4">
          {keyValue ? <CopyField label="Copy key" value={keyValue} /> : null}
          <CopyField label="Server to allow in MT5 (WebRequest)" value={copyServerOrigin()} />
          <ol className="list-decimal space-y-1.5 pl-5 text-sm text-[var(--fg-muted)]">
            <li>Download the EA and put it in MT5: File → Open Data Folder → MQL5 → Experts. Compile it in MetaEditor.</li>
            <li>Tools → Options → Expert Advisors: tick “Allow algorithmic trading” and “Allow WebRequest”, then add the server above.</li>
            <li>Open your broker’s gold (XAUUSD) chart and attach QuantForg Copy. Paste the key.</li>
            <li>Turn on Algo Trading and keep MT5 running. A VPS works best.</li>
          </ol>
          <div className="flex flex-wrap gap-2">
            <Button asChild>
              <a href={copyEaUrl()} download="QuantForgCopy.mq5">
                <Download className="mr-1.5 h-4 w-4" aria-hidden /> Download the Copy EA
              </a>
            </Button>
            <Button variant="secondary" onClick={onClose}>
              Done
            </Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}

function NumberSetting({
  label,
  hint,
  value,
  min,
  max,
  suffix,
  onSave,
}: {
  label: string;
  hint: string;
  value: number;
  min: number;
  max: number;
  suffix: string;
  onSave: (v: number) => void;
}) {
  const [text, setText] = useState(String(value));
  useEffect(() => setText(String(value)), [value]);
  const n = Number(text);
  const valid = Number.isFinite(n) && n >= min && n <= max;
  const changed = valid && n !== value;
  return (
    <div className="min-w-0">
      <label className="text-xs font-medium text-[var(--fg-muted)]">{label}</label>
      <div className="mt-1 flex items-center gap-2">
        <Input
          inputMode="decimal"
          value={text}
          onChange={(e) => setText(e.target.value)}
          aria-invalid={!valid}
          className="w-24"
        />
        <span className="text-sm text-[var(--fg-muted)]">{suffix}</span>
        {changed ? (
          <Button size="sm" variant="secondary" onClick={() => onSave(n)}>
            Save
          </Button>
        ) : null}
      </div>
      <p className={cn("mt-1 text-[11px]", valid ? "text-[var(--fg-subtle)]" : "text-[var(--danger)]")}>
        {valid ? hint : `Between ${min} and ${max}`}
      </p>
    </div>
  );
}

function LiveConfirm({ follower, phrase, liveOpen }: { follower: CopyFollower; phrase: string; liveOpen: boolean }) {
  const qc = useQueryClient();
  const [text, setText] = useState("");
  const allow = useMutation({
    mutationFn: () => copyApi.allowLive(follower.id, text),
    onSuccess: () => {
      setText("");
      toast.success("Real-money copying confirmed for this account.");
      void qc.invalidateQueries({ queryKey: ["copy-status"] });
    },
    onError: (e) => toast.error(errText(e)),
  });
  const stop = useMutation({
    mutationFn: () => copyApi.stopLive(follower.id),
    onSuccess: () => {
      toast.success("Real-money copying turned off for this account.");
      void qc.invalidateQueries({ queryKey: ["copy-status"] });
    },
    onError: (e) => toast.error(errText(e)),
  });
  if (follower.live_acknowledged) {
    return (
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-[var(--radius-sm)] border border-[var(--border)] bg-[var(--surface-2)] p-3">
        <p className="text-sm text-[var(--fg)]">
          <ShieldCheck className="mr-1.5 inline h-4 w-4 text-[var(--success)]" aria-hidden />
          Real-money copying confirmed {ago(follower.live_ack_at)}.
          {!liveOpen ? " It starts when QuantForg opens real-money copying." : ""}
        </p>
        <Button size="sm" variant="outline" disabled={stop.isPending} onClick={() => stop.mutate()}>
          Turn off real money
        </Button>
      </div>
    );
  }
  return (
    <div className="rounded-[var(--radius-sm)] border border-[var(--warning)]/40 bg-[var(--warning-soft)] p-3">
      <p className="text-sm font-medium text-[var(--fg)]">Copy on a real-money account</p>
      <p className="mt-1 text-xs leading-relaxed text-[var(--fg-muted)]">
        Copied trades use your own money and can lose. Losses can exceed what you expect when prices gap. Demo accounts copy
        without this step. To allow this account, type <strong className="font-mono">{phrase}</strong>
      </p>
      <div className="mt-2 flex flex-wrap gap-2">
        <Input value={text} onChange={(e) => setText(e.target.value)} placeholder={phrase} className="min-w-0 flex-1" />
        <Button size="sm" disabled={text.trim() !== phrase || allow.isPending} onClick={() => allow.mutate()}>
          Confirm
        </Button>
      </div>
    </div>
  );
}

function FollowerCard({ follower, status }: { follower: CopyFollower; status: CopyStatus }) {
  const qc = useQueryClient();
  const [key, setKey] = useState<string | null>(null);
  const refresh = () => void qc.invalidateQueries({ queryKey: ["copy-status"] });
  const edit = useMutation({
    mutationFn: (body: Parameters<typeof copyApi.edit>[1]) => copyApi.edit(follower.id, body),
    onSuccess: () => {
      toast.success("Saved");
      refresh();
    },
    onError: (e) => toast.error(errText(e)),
  });
  const rotate = useMutation({
    mutationFn: () => copyApi.rotate(follower.id),
    onSuccess: (r) => setKey(r.key),
    onError: (e) => toast.error(errText(e)),
  });
  const remove = useMutation({
    mutationFn: () => copyApi.remove(follower.id),
    onSuccess: () => {
      toast.success("Account removed. Open copies keep their stop and target.");
      refresh();
    },
    onError: (e) => toast.error(errText(e)),
  });
  const state = follower.copy_state;
  const [rlo, rhi] = status.limits.risk_pct;
  const [dlo, dhi] = status.limits.daily_loss_pct;
  const [llo, lhi] = status.limits.max_lot;
  return (
    <Card>
      <CardContent className="space-y-4 p-4 sm:p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <p className="truncate text-base font-semibold text-[var(--fg)]">{follower.label}</p>
            <p className="mt-0.5 text-xs text-[var(--fg-muted)]">
              {follower.login ? `${follower.login} · ${follower.server ?? ""}` : "Waiting for the EA to connect"}
              {follower.equity != null ? ` · equity ${follower.equity.toFixed(2)} ${follower.currency ?? ""}` : ""}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-1.5">
            <Badge tone={follower.online ? "success" : "neutral"}>{follower.online ? "EA online" : `Last seen ${ago(follower.last_seen_at)}`}</Badge>
            {follower.trade_mode ? (
              <Badge tone={follower.trade_mode === "real" ? "warning" : "accent"}>{follower.trade_mode === "real" ? "Real money" : "Demo"}</Badge>
            ) : null}
            {state ? <Badge tone={state.allowed ? "success" : "neutral"}>{state.allowed ? "Copying" : "Not copying"}</Badge> : null}
          </div>
        </div>
        {state && !state.allowed ? <p className="text-sm text-[var(--fg-muted)]">{state.message}</p> : null}

        <div className="flex items-center justify-between gap-3 rounded-[var(--radius-sm)] border border-[var(--border)] p-3">
          <div>
            <p className="text-sm font-medium text-[var(--fg)]">Copy new trades</p>
            <p className="text-xs text-[var(--fg-muted)]">Turning this off stops new entries. Open copies keep their stop and target.</p>
          </div>
          <Switch
            checked={follower.enabled}
            onCheckedChange={(v) => edit.mutate({ enabled: v })}
            aria-label="Copy new trades"
            disabled={edit.isPending}
          />
        </div>

        <div className="grid grid-cols-2 gap-4 sm:grid-cols-3">
          <NumberSetting
            label="Risk per trade"
            hint="Share of equity lost if the stop is hit"
            value={follower.risk_pct}
            min={rlo}
            max={rhi}
            suffix="%"
            onSave={(v) => edit.mutate({ risk_pct: v })}
          />
          <NumberSetting
            label="Daily loss limit"
            hint="No new copies after this loss today"
            value={follower.daily_loss_pct}
            min={dlo}
            max={dhi}
            suffix="%"
            onSave={(v) => edit.mutate({ daily_loss_pct: v })}
          />
          <NumberSetting
            label="Max lot per trade"
            hint="Hard cap, whatever the risk says"
            value={follower.max_lot}
            min={llo}
            max={lhi}
            suffix="lots"
            onSave={(v) => edit.mutate({ max_lot: v })}
          />
        </div>

        {follower.trade_mode !== "demo" ? (
          <LiveConfirm follower={follower} phrase={status.confirmation_phrase} liveOpen={status.live_open} />
        ) : null}

        <div className="flex flex-wrap gap-2">
          <Button size="sm" variant="secondary" asChild>
            <a href={copyEaUrl()} download="QuantForgCopy.mq5">
              <Download className="mr-1.5 h-4 w-4" aria-hidden /> Copy EA
            </a>
          </Button>
          <Button size="sm" variant="outline" disabled={rotate.isPending} onClick={() => rotate.mutate()}>
            <KeyRound className="mr-1.5 h-4 w-4" aria-hidden /> New key
          </Button>
          <Button
            size="sm"
            variant="ghost"
            disabled={remove.isPending}
            onClick={() => {
              if (window.confirm(`Remove ${follower.label}? The EA stops copying new trades.`)) remove.mutate();
            }}
          >
            <Trash2 className="mr-1.5 h-4 w-4" aria-hidden /> Remove
          </Button>
        </div>
      </CardContent>
      <KeyDialog open={key !== null} keyValue={key} title="New Copy key" onClose={() => setKey(null)} />
    </Card>
  );
}

const ACTION_LABEL: Record<string, string> = {
  open: "Opened",
  modify: "Stop/target moved",
  close: "Closed",
  skip: "Skipped",
  error: "Error",
};

export default function CopyTradingPage() {
  const qc = useQueryClient();
  const status = useQuery({ queryKey: ["copy-status"], queryFn: copyApi.status, refetchInterval: 15_000 });
  const history = useQuery({ queryKey: ["copy-executions"], queryFn: copyApi.executions, refetchInterval: 30_000 });
  const [newKey, setNewKey] = useState<string | null>(null);
  const [label, setLabel] = useState("My MT5 account");
  const [adding, setAdding] = useState(false);
  const create = useMutation({
    mutationFn: () => copyApi.create(label),
    onSuccess: (r) => {
      setAdding(false);
      setNewKey(r.key);
      void qc.invalidateQueries({ queryKey: ["copy-status"] });
    },
    onError: (e) => toast.error(errText(e)),
  });
  const data = status.data;

  return (
    <div>
      <PageHeader
        eyebrow="Copy trading"
        title="Copy the QuantForg robot"
        description="The robot's gold (XAUUSD) trades are copied into your own MT5 account by the QuantForg Copy EA. You set the risk. We never see your trading password."
        actions={
          <Button onClick={() => setAdding(true)} disabled={!!data && data.followers.length >= data.limits.max_accounts}>
            <Plus className="mr-1.5 h-4 w-4" aria-hidden /> Add an MT5 account
          </Button>
        }
        status={
          data ? (
            <div className="flex flex-wrap gap-1.5">
              <Badge tone={data.copy_enabled ? "success" : "warning"}>{data.copy_enabled ? "Copy trading on" : "Copy trading paused"}</Badge>
              <Badge tone="accent">Demo accounts: open</Badge>
              <Badge tone={data.live_open ? "success" : "neutral"}>{data.live_open ? "Real accounts: open" : "Real accounts: not open yet"}</Badge>
            </div>
          ) : null
        }
      />
      <PageMotion>
        <div className="space-y-5">
          <Card>
            <CardContent className="flex gap-3 p-4">
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-[var(--warning)]" aria-hidden />
              <p className="text-sm leading-relaxed text-[var(--fg-muted)]">
                Trading gold with leverage carries a high risk of loss. Copied trades can lose, and past results do not promise
                future results. Start on a demo account, use a risk you can afford to lose, and keep the daily loss limit on.
                Copy trading is part of your QuantForg plan and needs an active subscription.
              </p>
            </CardContent>
          </Card>

          {status.isLoading ? <p className="text-sm text-[var(--fg-muted)]">Loading…</p> : null}
          {status.isError ? <p className="text-sm text-[var(--danger)]">{errText(status.error)}</p> : null}

          {data && data.followers.length === 0 ? (
            <Card>
              <CardContent className="space-y-3 p-5">
                <p className="text-base font-semibold text-[var(--fg)]">How it works</p>
                <ol className="list-decimal space-y-1.5 pl-5 text-sm text-[var(--fg-muted)]">
                  <li>Add your MT5 account here to get a Copy key.</li>
                  <li>Install the QuantForg Copy EA on your broker’s gold chart and paste the key.</li>
                  <li>When the robot opens, moves or closes a trade, the EA does the same in your account, sized from your risk per trade.</li>
                </ol>
                <Button onClick={() => setAdding(true)}>
                  <Plus className="mr-1.5 h-4 w-4" aria-hidden /> Add an MT5 account
                </Button>
              </CardContent>
            </Card>
          ) : null}

          {data?.followers.map((f) => <FollowerCard key={f.id} follower={f} status={data} />)}

          <Card>
            <CardContent className="p-4 sm:p-5">
              <p className="text-base font-semibold text-[var(--fg)]">Robot trades (last 24 hours)</p>
              {data && data.signals.length === 0 ? (
                <p className="mt-2 text-sm text-[var(--fg-muted)]">No robot trades yet. The EA waits and copies the next one.</p>
              ) : (
                <div className="mt-3 overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead className="text-left text-xs text-[var(--fg-subtle)]">
                      <tr>
                        <th className="py-1.5 pr-3 font-medium">Time</th>
                        <th className="py-1.5 pr-3 font-medium">Side</th>
                        <th className="py-1.5 pr-3 font-medium">Entry</th>
                        <th className="py-1.5 pr-3 font-medium">Stop</th>
                        <th className="py-1.5 pr-3 font-medium">Target</th>
                        <th className="py-1.5 font-medium">Status</th>
                      </tr>
                    </thead>
                    <tbody className="tabular-nums">
                      {data?.signals.map((s) => (
                        <tr key={s.id} className="border-t border-[var(--border)]">
                          <td className="py-1.5 pr-3 text-[var(--fg-muted)]">{ago(s.created_at)}</td>
                          <td className={cn("py-1.5 pr-3 font-medium", s.side === "BUY" ? "text-[var(--success)]" : "text-[var(--danger)]")}>{s.side}</td>
                          <td className="py-1.5 pr-3">{fmtPrice(s.entry)}</td>
                          <td className="py-1.5 pr-3">{fmtPrice(s.sl)}</td>
                          <td className="py-1.5 pr-3">{fmtPrice(s.tp)}</td>
                          <td className="py-1.5">{s.status === "open" ? "Open" : `Closed${s.close_reason ? ` (${s.close_reason.replace("_", " ")})` : ""}`}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-4 sm:p-5">
              <p className="text-base font-semibold text-[var(--fg)]">Your copy activity</p>
              {history.data && history.data.executions.length > 0 ? (
                <ul className="mt-3 divide-y divide-[var(--border)]">
                  {history.data.executions.map((e) => (
                    <li key={e.id} className="flex flex-wrap items-baseline justify-between gap-2 py-2 text-sm">
                      <span className="text-[var(--fg)]">
                        <span className={cn("font-medium", e.action === "error" ? "text-[var(--danger)]" : "")}>{ACTION_LABEL[e.action] ?? e.action}</span>
                        {e.side ? ` · ${e.side}` : ""}
                        {e.lots ? ` · ${e.lots.toFixed(2)} lots` : ""}
                        {e.price ? ` @ ${fmtPrice(e.price)}` : ""}
                        {e.message ? <span className="text-[var(--fg-muted)]"> · {e.message}</span> : null}
                      </span>
                      <span className="text-xs text-[var(--fg-subtle)]">
                        {e.account} · {ago(e.at)}
                      </span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-2 text-sm text-[var(--fg-muted)]">Nothing yet. Copies the EA opens, moves and closes appear here.</p>
              )}
            </CardContent>
          </Card>
        </div>
      </PageMotion>

      <Dialog open={adding} onOpenChange={setAdding}>
        <DialogContent className="max-w-md">
          <DialogTitle>Add an MT5 account</DialogTitle>
          <DialogDescription>Give it a name. You get a Copy key to paste into the EA.</DialogDescription>
          <div className="mt-4 space-y-3">
            <Input value={label} maxLength={60} onChange={(e) => setLabel(e.target.value)} aria-label="Account name" />
            <Button disabled={create.isPending || !label.trim()} onClick={() => create.mutate()}>
              Create Copy key
            </Button>
          </div>
        </DialogContent>
      </Dialog>
      <KeyDialog open={newKey !== null} keyValue={newKey} title="Your Copy key" onClose={() => setNewKey(null)} />
    </div>
  );
}
