"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Eye, EyeOff, Loader2, Lock, ShieldCheck } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Button } from "@/components/ui/button";
import { brokerConnectivityApi } from "@/lib/api/endpoints";
import { connectApi, type ConnectAccount } from "@/lib/connect/api";
import { cn } from "@/lib/utils";

type Registry = {
  brokers?: { slug: string; name: string }[];
  servers?: Record<string, { name: string; environment?: string | null }[]>;
  candidate_servers?: Record<string, { name: string; environment?: string | null }[]>;
};

const field =
  "h-12 w-full min-w-0 rounded-[var(--radius-sm)] border border-[var(--border-strong)] bg-[var(--surface-2)] px-3 text-base text-[var(--fg)] placeholder:text-[var(--fg-subtle)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)] sm:text-sm";
const OTHER = "__other";

const STEPS = ["Checking your login with the broker", "Starting your secure MT5 connection", "Reading your account and history"];

export function DirectLoginForm({ onDone }: { onDone: (a: ConnectAccount) => void }) {
  const qc = useQueryClient();
  const reg = useQuery({
    queryKey: ["mt5-broker-registry"],
    queryFn: async () => (await brokerConnectivityApi.mt5BrokerRegistry()) as Registry,
    staleTime: 10 * 60_000,
    retry: false,
  });
  const [broker, setBroker] = useState("");
  const [server, setServer] = useState("");
  const [login, setLogin] = useState("");
  const [password, setPassword] = useState("");
  const [show, setShow] = useState(false);
  const [step, setStep] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const brokers = reg.data?.brokers ?? [];
  const servers = useMemo(() => {
    if (!broker || broker === OTHER) return [];
    const rows = [...(reg.data?.servers?.[broker] ?? []), ...(reg.data?.candidate_servers?.[broker] ?? [])];
    const seen = new Set<string>();
    return rows.filter((r) => {
      const k = r.name.toLowerCase();
      if (seen.has(k)) return false;
      seen.add(k);
      return true;
    });
  }, [broker, reg.data]);

  const link = useMutation({
    mutationFn: () =>
      connectApi.linkDirect({
        label: `${brokers.find((b) => b.slug === broker)?.name ?? "MT5"} ${login}`.trim(),
        login: login.trim(),
        password,
        server: server.trim(),
      }),
    onMutate: () => {
      setError(null);
      setStep(0);
    },
    onSuccess: async (r) => {
      setPassword("");
      await qc.invalidateQueries({ queryKey: ["connect"] });
      onDone(r.account);
    },
    onError: (e) => {
      setPassword("");
      setError(e instanceof Error ? e.message : "The connection could not be completed.");
    },
  });

  // Gentle progress text while the broker answers (it can take up to a minute).
  useEffect(() => {
    if (!link.isPending) return;
    const id = setInterval(() => setStep((s) => Math.min(s + 1, STEPS.length - 1)), 9000);
    return () => clearInterval(id);
  }, [link.isPending]);

  const valid = /^\d{3,16}$/.test(login.trim()) && server.trim().length >= 2 && password.length >= 4;

  if (link.isPending) {
    return (
      <div className="mt-6 space-y-4" aria-live="polite">
        <div className="flex items-center gap-3">
          <Loader2 className="size-6 animate-spin text-[var(--accent)]" aria-hidden />
          <p className="text-base font-semibold text-[var(--fg)]">Connecting to {server}</p>
        </div>
        <ol className="space-y-2.5">
          {STEPS.map((s, i) => (
            <li key={s} className="flex items-center gap-3 text-sm">
              {i < step ? (
                <CheckCircle2 className="size-4 text-[var(--success)]" aria-hidden />
              ) : i === step ? (
                <Loader2 className="size-4 animate-spin text-[var(--accent)]" aria-hidden />
              ) : (
                <span className="size-4 rounded-full border border-[var(--border-strong)]" aria-hidden />
              )}
              <span className={i <= step ? "text-[var(--fg)]" : "text-[var(--fg-subtle)]"}>{s}</span>
            </li>
          ))}
        </ol>
        <p className="text-xs text-[var(--fg-subtle)]">This usually takes 20 to 60 seconds. Keep this window open.</p>
      </div>
    );
  }

  return (
    <form
      className="mt-4 space-y-4"
      onSubmit={(e) => {
        e.preventDefault();
        if (valid) link.mutate();
      }}
    >
      <label className="block">
        <span className="mb-1.5 block text-xs font-medium text-[var(--fg-muted)]">Broker</span>
        <select
          className={field}
          value={broker}
          onChange={(e) => {
            setBroker(e.target.value);
            setServer("");
          }}
        >
          <option value="">Choose your broker</option>
          {brokers.map((b) => (
            <option key={b.slug} value={b.slug}>
              {b.name}
            </option>
          ))}
          <option value={OTHER}>Another broker</option>
        </select>
      </label>
      {broker ? (
        <label className="block">
          <span className="mb-1.5 block text-xs font-medium text-[var(--fg-muted)]">Server</span>
          <input
            className={field}
            value={server}
            onChange={(e) => setServer(e.target.value)}
            list="qf-direct-servers"
            placeholder={servers[0]?.name ?? "e.g. Exness-MT5Real8"}
            autoCapitalize="none"
            autoComplete="off"
            spellCheck={false}
          />
          <datalist id="qf-direct-servers">
            {servers.map((s) => (
              <option key={s.name} value={s.name}>
                {s.environment === "demo" ? "Demo" : s.environment === "live" ? "Live" : ""}
              </option>
            ))}
          </datalist>
          {servers.length ? (
            <div className="mt-2 flex flex-wrap gap-1.5">
              {servers.slice(0, 6).map((s) => (
                <button
                  key={s.name}
                  type="button"
                  onClick={() => setServer(s.name)}
                  className={cn(
                    "rounded-full border px-2.5 py-1 text-xs",
                    server === s.name
                      ? "border-[var(--accent)] bg-[var(--accent-soft)] text-[var(--accent)]"
                      : "border-[var(--border)] text-[var(--fg-muted)] hover:text-[var(--fg)]",
                  )}
                >
                  {s.name}
                </button>
              ))}
            </div>
          ) : null}
          <span className="mt-1.5 block text-[11px] leading-4 text-[var(--fg-subtle)]">
            Copy it exactly from MT5: File, then Login to Trade Account. It is also in your broker&apos;s welcome email.
          </span>
        </label>
      ) : null}
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="block min-w-0">
          <span className="mb-1.5 block text-xs font-medium text-[var(--fg-muted)]">Login (account number)</span>
          <input
            className={field}
            value={login}
            onChange={(e) => setLogin(e.target.value.replace(/\D/g, ""))}
            inputMode="numeric"
            autoComplete="off"
            placeholder="12345678"
          />
        </label>
        <label className="block min-w-0">
          <span className="mb-1.5 block text-xs font-medium text-[var(--fg-muted)]">Investor password</span>
          <span className="relative block">
            <input
              className={cn(field, "pr-12")}
              type={show ? "text" : "password"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="off"
              placeholder="Read-only password"
            />
            <button
              type="button"
              onClick={() => setShow((v) => !v)}
              className="absolute right-1 top-1/2 flex size-10 -translate-y-1/2 items-center justify-center rounded-md text-[var(--fg-subtle)] hover:text-[var(--fg)]"
              aria-label={show ? "Hide password" : "Show password"}
            >
              {show ? <EyeOff className="size-4" aria-hidden /> : <Eye className="size-4" aria-hidden />}
            </button>
          </span>
        </label>
      </div>
      <div className="flex gap-3 rounded-[var(--radius-sm)] border border-[var(--border)] bg-[var(--surface-2)] p-3 text-xs leading-5 text-[var(--fg-muted)]">
        <ShieldCheck className="mt-0.5 size-4 shrink-0 text-[var(--accent)]" aria-hidden />
        <span>
          Use your <strong className="text-[var(--fg)]">investor password</strong>: it can only read the account, so nothing
          can trade with it. Your broker sent it with your login, or set it in MT5 under Tools, Options, Server. The password
          goes to our MT5 connection provider once over an encrypted link; QuantForg does not store it.
        </span>
      </div>
      {error ? (
        <p role="alert" className="rounded-[var(--radius-sm)] border border-[color-mix(in_srgb,var(--danger)_45%,transparent)] bg-[var(--danger-soft)] px-3 py-2 text-sm text-[var(--fg)]">
          {error}
        </p>
      ) : null}
      <Button type="submit" className="h-12 w-full text-base" disabled={!valid}>
        <Lock className="size-4" aria-hidden /> Connect
      </Button>
    </form>
  );
}
