"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Smartphone } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { apiFetch } from "@/lib/api/client";

const PATH = "/notifications/push";

function keyBytes(b64: string): Uint8Array<ArrayBuffer> {
  const pad = "=".repeat((4 - (b64.length % 4)) % 4);
  const raw = atob((b64 + pad).replace(/-/g, "+").replace(/_/g, "/"));
  const out = new Uint8Array(new ArrayBuffer(raw.length));
  for (let i = 0; i < raw.length; i += 1) out[i] = raw.charCodeAt(i);
  return out;
}

type Support = "checking" | "ok" | "unsupported" | "ios-install";

/** Turn on phone / desktop notifications for this device (Web Push). */
export function PushCard() {
  const qc = useQueryClient();
  const [support, setSupport] = useState<Support>("checking");
  const [subscribed, setSubscribed] = useState(false);
  const q = useQuery({
    queryKey: ["push-status"],
    queryFn: () => apiFetch<{ public_key: string; devices: number }>(PATH),
    retry: 1,
  });

  useEffect(() => {
    const ok = "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
    const ios = /iphone|ipad|ipod/i.test(navigator.userAgent);
    const standalone = window.matchMedia("(display-mode: standalone)").matches;
    let next: Support = "ok";
    if (!ok) next = ios && !standalone ? "ios-install" : "unsupported";
    // Browser capability is only known on the client, after mount.
    setSupport(next);
    if (!ok) return;
    void navigator.serviceWorker.getRegistration().then(async (reg) => {
      const sub = await reg?.pushManager.getSubscription();
      setSubscribed(Boolean(sub));
    });
  }, []);

  const enable = useMutation({
    mutationFn: async () => {
      const perm = await Notification.requestPermission();
      if (perm !== "granted") throw new Error("Notifications were not allowed in this browser.");
      const reg =
        (await navigator.serviceWorker.getRegistration()) ||
        (await navigator.serviceWorker.register("/sw.js", { scope: "/" }));
      await navigator.serviceWorker.ready;
      const sub = await reg.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: keyBytes(q.data?.public_key ?? ""),
      });
      await apiFetch(`${PATH}/subscribe`, { method: "POST", body: sub.toJSON() });
      await apiFetch(`${PATH}/test`, { method: "POST" });
    },
    onSuccess: () => {
      setSubscribed(true);
      void qc.invalidateQueries({ queryKey: ["push-status"] });
    },
  });
  const disable = useMutation({
    mutationFn: async () => {
      const reg = await navigator.serviceWorker.getRegistration();
      const sub = await reg?.pushManager.getSubscription();
      if (sub) {
        await apiFetch(`${PATH}/unsubscribe`, { method: "POST", body: { endpoint: sub.endpoint } });
        await sub.unsubscribe();
      }
    },
    onSuccess: () => {
      setSubscribed(false);
      void qc.invalidateQueries({ queryKey: ["push-status"] });
    },
  });

  if (q.isError) return null;
  return (
    <Card className="mb-4">
      <CardContent className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <span className="mt-0.5 inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[color-mix(in_srgb,var(--accent)_15%,transparent)] text-[var(--accent)]">
            <Smartphone className="h-4 w-4" aria-hidden />
          </span>
          <div>
            <p className="flex items-center gap-2 font-medium text-[var(--fg)]">
              Phone notifications
              {subscribed ? <Badge tone="success">On for this device</Badge> : null}
            </p>
            <p className="text-xs text-[var(--fg-muted)]">
              {support === "ios-install"
                ? "On iPhone: tap Share, then 'Add to Home Screen', open QuantForg from the home screen and turn notifications on here."
                : support === "unsupported"
                  ? "This browser does not support notifications. Try Chrome, Edge, Firefox or Safari."
                  : "Price alerts, trade alerts and the morning brief straight to this device, even with the app closed."}
              {q.data?.devices ? ` Active devices: ${q.data.devices}.` : ""}
            </p>
            {enable.isError ? (
              <p className="mt-1 text-xs text-[var(--danger)]">
                {enable.error instanceof Error ? enable.error.message : "Could not turn notifications on."}
              </p>
            ) : null}
          </div>
        </div>
        {support === "ok" ? (
          subscribed ? (
            <Button size="sm" variant="outline" disabled={disable.isPending} onClick={() => disable.mutate()}>
              Turn off
            </Button>
          ) : (
            <Button size="sm" disabled={enable.isPending || !q.data} onClick={() => enable.mutate()}>
              {enable.isPending ? "Turning on…" : "Turn on"}
            </Button>
          )
        ) : null}
      </CardContent>
    </Card>
  );
}
