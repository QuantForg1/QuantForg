"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, CheckCircle2, Copy, Download, FileUp, KeyRound, PlugZap } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { DirectLoginForm } from "@/components/connect/direct-login-form";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { apiServerOrigin, connectApi, eaDownloadUrl, importStatement, type ConnectAccount, type ImportResult } from "@/lib/connect/api";
import { cn } from "@/lib/utils";

type Mode = "login" | "ea" | "upload";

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
          onClick={() => {
            void navigator.clipboard?.writeText(value).then(
              () => {
                setDone(true);
                setTimeout(() => setDone(false), 1500);
              },
              () => toast.error("Copy failed. Select the text and copy it."),
            );
          }}
          aria-label={`Copy ${label}`}
        >
          {done ? <Check className="h-4 w-4" aria-hidden /> : <Copy className="h-4 w-4" aria-hidden />}
          {done ? "Copied" : "Copy"}
        </Button>
      </div>
    </div>
  );
}

export function LinkAccountDialog({
  open,
  onOpenChange,
  onLinked,
}: {
  open: boolean;
  onOpenChange: (v: boolean) => void;
  onLinked?: (accountId: string) => void;
}) {
  const qc = useQueryClient();
  const direct = useQuery({ queryKey: ["connect", "direct-status"], queryFn: connectApi.directStatus, enabled: open, staleTime: 5 * 60_000, retry: false });
  const directOn = direct.data?.available === true;
  const [mode, setMode] = useState<Mode>("login");
  const [linked, setLinked] = useState<ConnectAccount | null>(null);
  useEffect(() => {
    if (direct.isSuccess && !directOn && mode === "login") setMode("ea");
  }, [direct.isSuccess, directOn, mode]);
  const [label, setLabel] = useState("My MT5 account");
  const [key, setKey] = useState<string | null>(null);
  const [result, setResult] = useState<ImportResult | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const create = useMutation({
    mutationFn: () => connectApi.create(label),
    onSuccess: async (r) => {
      setKey(r.key);
      await qc.invalidateQueries({ queryKey: ["connect"] });
      onLinked?.(r.account.id);
    },
    onError: (e) => toast.error(e instanceof Error ? e.message : "Could not create the link"),
  });
  const upload = useMutation({
    mutationFn: (f: File) => importStatement(f),
    onSuccess: async (r) => {
      setResult(r);
      await qc.invalidateQueries({ queryKey: ["connect"] });
      onLinked?.(r.account_id);
    },
    onError: (e) => toast.error(e instanceof Error ? e.message : "The file could not be imported"),
  });

  const reset = (v: boolean) => {
    if (!v) {
      setKey(null);
      setResult(null);
      setLinked(null);
      setMode(directOn ? "login" : "ea");
    }
    onOpenChange(v);
  };

  return (
    <Dialog open={open} onOpenChange={reset}>
      <DialogContent className="sm:max-w-xl">
        <DialogTitle>Link an MT5 account</DialogTitle>
        <DialogDescription>
          Read-only. QuantForg reads your balance, positions and trade history; it can never open or close a trade through this link.
        </DialogDescription>

        {!key && !result && !linked ? (
          <div role="tablist" aria-label="How to link" className={cn("mt-4 grid gap-1 rounded-[var(--radius-sm)] border border-[var(--border)] p-1", directOn ? "grid-cols-3" : "grid-cols-2")}>
            {(
              [
                ...(directOn ? [{ v: "login" as const, l: "Log in", i: KeyRound }] : []),
                { v: "ea" as const, l: directOn ? "MT5 app" : "Live sync (EA)", i: PlugZap },
                { v: "upload" as const, l: directOn ? "Report" : "Upload a report", i: FileUp },
              ]
            ).map((o) => (
              <button
                key={o.v}
                type="button"
                role="tab"
                aria-selected={mode === o.v}
                onClick={() => setMode(o.v)}
                className={cn(
                  "inline-flex h-11 min-w-0 items-center justify-center gap-2 rounded-[calc(var(--radius-sm)-2px)] px-2 text-sm font-medium transition-colors",
                  mode === o.v ? "bg-[var(--accent)] text-[var(--accent-fg)]" : "text-[var(--fg-muted)] hover:text-[var(--fg)]",
                )}
              >
                <o.i className="h-4 w-4 shrink-0" aria-hidden />
                <span className="truncate">{o.l}</span>
              </button>
            ))}
          </div>
        ) : null}

        {mode === "login" && directOn && !linked ? (
          <DirectLoginForm
            onDone={(a) => {
              setLinked(a);
              onLinked?.(a.id);
            }}
          />
        ) : null}

        {linked ? (
          <div className="mt-6 space-y-4">
            <div className="flex items-start gap-3">
              <CheckCircle2 className="mt-0.5 size-6 shrink-0 text-[var(--success)]" aria-hidden />
              <div>
                <p className="text-base font-semibold text-[var(--fg)]">Account {linked.login} is added</p>
                <p className="mt-1 text-sm leading-6 text-[var(--fg-muted)]">
                  QuantForg is logging in to your broker and importing your full trade history. This usually takes under two
                  minutes; if the password is wrong you will see it on the account. Balance, positions and new trades then
                  update every minute, even when MT5 is closed on your phone or computer.
                </p>
              </div>
            </div>
            <Button className="h-11 w-full" onClick={() => reset(false)}>
              Done
            </Button>
          </div>
        ) : null}

        {mode === "ea" && !key ? (
          <div className="mt-4 space-y-4">
            <p className="text-sm leading-6 text-[var(--fg-muted)]">
              Works with any broker, demo, live and prop firm accounts. Balance, equity and closed trades update every
              minute while MT5 is running.
            </p>
            <label className="block">
              <span className="mb-1 block text-xs font-medium text-[var(--fg-muted)]">Account name</span>
              <Input value={label} onChange={(e) => setLabel(e.target.value)} maxLength={60} className="h-11 text-base sm:text-sm" />
            </label>
            <Button className="h-11 w-full" onClick={() => create.mutate()} disabled={create.isPending || !label.trim()}>
              {create.isPending ? "Creating…" : "Create my Connect key"}
            </Button>
          </div>
        ) : null}

        {key ? (
          <div className="mt-4 space-y-4">
            <div className="rounded-[var(--radius-sm)] border border-[var(--warning)] bg-[var(--warning-soft)] px-3 py-2 text-xs text-[var(--fg)]">
              Copy your key now. For your safety it is shown only once; you can create a new one later.
            </div>
            <CopyField label="Your Connect key" value={key} />
            <ol className="space-y-3 text-sm text-[var(--fg)]">
              <li className="flex gap-3">
                <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-[var(--accent-soft)] text-xs font-semibold text-[var(--accent)]">1</span>
                <span>
                  <a href={eaDownloadUrl()} className="inline-flex items-center gap-1 font-medium text-[var(--accent)] hover:underline" download>
                    <Download className="h-3.5 w-3.5" aria-hidden /> Download QuantForg Connect
                  </a>
                  <span className="block text-xs text-[var(--fg-muted)]">
                    In MT5: File → Open Data Folder → MQL5 → Experts. Put the file there, then refresh the Navigator
                    (it compiles when you open it in MetaEditor and press Compile).
                  </span>
                </span>
              </li>
              <li className="flex gap-3">
                <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-[var(--accent-soft)] text-xs font-semibold text-[var(--accent)]">2</span>
                <span className="min-w-0 flex-1">
                  Tools → Options → Expert Advisors → tick &quot;Allow WebRequest for listed URL&quot; and add:
                  <span className="mt-2 block">
                    <CopyField label="Server address" value={apiServerOrigin()} />
                  </span>
                </span>
              </li>
              <li className="flex gap-3">
                <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-[var(--accent-soft)] text-xs font-semibold text-[var(--accent)]">3</span>
                <span>
                  Drag QuantForg Connect onto any one chart, paste the key in its inputs and press OK. The chart shows
                  &quot;Synced&quot; within a minute.
                </span>
              </li>
            </ol>
            <Button className="h-11 w-full" variant="secondary" onClick={() => reset(false)}>
              Done
            </Button>
          </div>
        ) : null}

        {mode === "upload" && !result ? (
          <div className="mt-4 space-y-4">
            <p className="text-sm leading-6 text-[var(--fg-muted)]">
              In MT5 open Toolbox → History, right-click → Report → HTML, then upload the file. A CSV with symbol, type,
              open time, close time and profit columns also works. Uploading the same file again adds only new trades.
            </p>
            <input
              ref={fileRef}
              type="file"
              accept=".htm,.html,.csv,text/html,text/csv"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) upload.mutate(f);
                e.target.value = "";
              }}
            />
            <button
              type="button"
              onClick={() => fileRef.current?.click()}
              disabled={upload.isPending}
              className="flex w-full flex-col items-center justify-center gap-2 rounded-[var(--radius-os)] border border-dashed border-[var(--border-strong)] px-4 py-8 text-sm text-[var(--fg-muted)] transition-colors hover:border-[var(--accent)] hover:text-[var(--fg)]"
            >
              <FileUp className="h-6 w-6 text-[var(--accent)]" aria-hidden />
              {upload.isPending ? "Reading your trades…" : "Choose an MT5 report (.html) or .csv"}
              <span className="text-xs text-[var(--fg-subtle)]">Up to 8 MB</span>
            </button>
          </div>
        ) : null}

        {result ? (
          <div className="mt-4 space-y-3">
            <p className="text-base font-semibold text-[var(--fg)]">
              {result.added} trade{result.added === 1 ? "" : "s"} added to your journal
            </p>
            <p className="text-sm text-[var(--fg-muted)]">
              Found {result.found}
              {result.duplicates ? ` · ${result.duplicates} already in your journal` : ""}
              {result.skipped ? ` · ${result.skipped} rows skipped (deposits, withdrawals or unreadable rows)` : ""}.
            </p>
            <Button className="h-11 w-full" onClick={() => reset(false)}>
              See my journal
            </Button>
          </div>
        ) : null}
      </DialogContent>
    </Dialog>
  );
}
