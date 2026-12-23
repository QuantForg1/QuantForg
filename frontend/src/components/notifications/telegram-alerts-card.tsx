"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Send } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { apiFetch } from "@/lib/api/client";

type Status = {
  linked: boolean;
  alerts_enabled: boolean;
  linked_at: string | null;
  broadcast_on: boolean;
};

const PATH = "/notifications/telegram";

/** Link Telegram once to receive the robot's trade alerts on the phone. */
export function TelegramAlertsCard() {
  const qc = useQueryClient();
  const q = useQuery({
    queryKey: ["telegram-alerts"],
    queryFn: () => apiFetch<Status>(PATH),
    retry: 1,
  });
  const refresh = () => qc.invalidateQueries({ queryKey: ["telegram-alerts"] });
  const link = useMutation({
    mutationFn: () => apiFetch<{ url: string }>(`${PATH}/link`, { method: "POST" }),
    onSuccess: (d) => {
      window.open(d.url, "_blank", "noopener,noreferrer");
      window.setTimeout(refresh, 15_000);
    },
  });
  const toggle = useMutation({
    mutationFn: (enabled: boolean) =>
      apiFetch<Status>(`${PATH}/enabled?enabled=${enabled}`, { method: "POST" }),
    onSuccess: refresh,
  });
  const unlink = useMutation({
    mutationFn: () => apiFetch<Status>(PATH, { method: "DELETE" }),
    onSuccess: refresh,
  });
  const s = q.data;
  if (q.isError) return null;
  return (
    <Card className="mb-4">
      <CardContent className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <span className="mt-0.5 inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[color-mix(in_srgb,var(--accent)_15%,transparent)] text-[var(--accent)]">
            <Send className="h-4 w-4" aria-hidden />
          </span>
          <div>
            <p className="flex items-center gap-2 font-medium text-[var(--fg)]">
              Telegram trade alerts
              {s?.linked ? (
                <Badge tone={s.alerts_enabled ? "success" : "neutral"}>
                  {s.alerts_enabled ? "On" : "Paused"}
                </Badge>
              ) : null}
            </p>
            <p className="text-xs text-[var(--fg-muted)]">
              {s?.linked
                ? "You get a message when the QuantForg robot opens or closes a trade."
                : "Get a message on your phone when the QuantForg robot opens or closes a trade. Link once; it takes a few seconds."}
              {s && !s.broadcast_on ? " Alerts start as soon as QuantForg switches them on." : ""}
            </p>
            {link.isError ? (
              <p className="mt-1 text-xs text-[var(--danger)]">
                Telegram is not available right now. Try again later.
              </p>
            ) : null}
          </div>
        </div>
        <div className="flex shrink-0 gap-2">
          {!s?.linked ? (
            <Button
              size="sm"
              disabled={link.isPending || q.isLoading}
              onClick={() => link.mutate()}
            >
              {link.isPending ? "Opening Telegram…" : "Connect Telegram"}
            </Button>
          ) : (
            <>
              <Button
                size="sm"
                variant="outline"
                disabled={toggle.isPending}
                onClick={() => toggle.mutate(!s.alerts_enabled)}
              >
                {s.alerts_enabled ? "Pause alerts" : "Resume alerts"}
              </Button>
              <Button
                size="sm"
                variant="ghost"
                disabled={unlink.isPending}
                onClick={() => unlink.mutate()}
              >
                Disconnect
              </Button>
            </>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
