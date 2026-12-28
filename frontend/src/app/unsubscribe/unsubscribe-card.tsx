"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { BrandLogo } from "@/components/brand/brand-logo";
import { Button } from "@/components/ui/button";
import { emailApi } from "@/lib/email/api";

type State =
  | { kind: "loading" }
  | { kind: "invalid" }
  | { kind: "ready"; label: string; subscribed: boolean }
  | { kind: "error"; message: string };

export function UnsubscribeCard() {
  const params = useSearchParams();
  const u = params.get("u") || "";
  const c = params.get("c") || "";
  const t = params.get("t") || "";
  const [state, setState] = useState<State>({ kind: "loading" });
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!u || !c || !t) {
      setState({ kind: "invalid" });
      return;
    }
    emailApi
      .unsubscribeInfo(u, c, t)
      .then((r) => setState({ kind: "ready", label: r.label, subscribed: r.subscribed }))
      .catch(() => setState({ kind: "invalid" }));
  }, [u, c, t]);

  async function update(subscribe: boolean) {
    setBusy(true);
    try {
      const r = await emailApi.unsubscribe({ u, c, t, subscribe });
      setState({ kind: "ready", label: r.label, subscribed: r.subscribed });
    } catch (e) {
      setState({ kind: "error", message: e instanceof Error ? e.message : "Please try again." });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="w-full max-w-md rounded-2xl border border-[var(--border)] bg-[var(--bg-elevated)] p-8 text-center backdrop-blur">
      <div className="mb-6 flex justify-center">
        <BrandLogo />
      </div>
      {state.kind === "loading" ? <p className="text-sm text-[var(--fg-muted)]">Checking your link…</p> : null}
      {state.kind === "invalid" ? (
        <>
          <h1 className="text-xl font-semibold text-[var(--fg)]">This link is not valid</h1>
          <p className="mt-2 text-sm text-[var(--fg-muted)]">
            Sign in and open Settings → Notifications to choose which emails you get.
          </p>
        </>
      ) : null}
      {state.kind === "error" ? <p className="text-sm text-[var(--danger)]">{state.message}</p> : null}
      {state.kind === "ready" ? (
        state.subscribed ? (
          <>
            <h1 className="text-xl font-semibold text-[var(--fg)]">Unsubscribe from {state.label.toLowerCase()}?</h1>
            <p className="mt-2 text-sm text-[var(--fg-muted)]">
              You&apos;ll still get sign-in, security, billing and support emails, because you need those.
            </p>
            <Button className="mt-6 w-full" disabled={busy} onClick={() => update(false)}>
              Unsubscribe
            </Button>
          </>
        ) : (
          <>
            <h1 className="text-xl font-semibold text-[var(--fg)]">You&apos;re unsubscribed</h1>
            <p className="mt-2 text-sm text-[var(--fg-muted)]">
              You won&apos;t get {state.label.toLowerCase()} emails any more. Changed your mind?
            </p>
            <Button variant="secondary" className="mt-6 w-full" disabled={busy} onClick={() => update(true)}>
              Subscribe again
            </Button>
          </>
        )
      ) : null}
      <p className="mt-6 text-xs text-[var(--fg-subtle)]">
        Manage every email in{" "}
        <Link href="/settings?tab=Notifications" className="text-[var(--accent)] hover:underline">
          Settings → Notifications
        </Link>
        .
      </p>
    </div>
  );
}
