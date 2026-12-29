"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FlaskConical } from "lucide-react";
import Link from "next/link";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { apiFetch } from "@/lib/api/client";
import { growthApi } from "@/lib/growth/api";
import { cn } from "@/lib/utils";

/**
 * 3-day free robot trial on demo accounts. Hidden for customers who
 * already have robot access. Live accounts always need a plan.
 */
export function DemoTrialCard({ className }: { className?: string }) {
  const qc = useQueryClient();
  const billing = useQuery({
    queryKey: ["billing-me"],
    queryFn: () =>
      apiFetch<{ robot_access?: { allowed?: boolean; scope?: string } }>("/billing/me"),
    retry: false,
    staleTime: 60_000,
  });
  const trial = useQuery({ queryKey: ["growth", "demo-trial"], queryFn: growthApi.trial, retry: false });
  const start = useMutation({
    mutationFn: growthApi.startTrial,
    onSuccess: (d) => {
      qc.setQueryData(["growth", "demo-trial"], d);
      toast.success("Your 3-day demo trial has started. We emailed you the end date.");
    },
    onError: (e: Error) => toast.error(e.message),
  });

  const t = trial.data;
  const paid =
    billing.data?.robot_access?.allowed === true && billing.data?.robot_access?.scope !== "demo_only";
  if (!t || !billing.isSuccess || paid || t.state === "off") return null;

  const active = t.state === "active";
  const hours = t.hours_left ?? 0;
  const left =
    hours < 24
      ? `${hours} hour${hours === 1 ? "" : "s"} left`
      : `${t.days_left} day${t.days_left === 1 ? "" : "s"} left`;
  const endsAt = t.expires_at
    ? new Date(t.expires_at).toLocaleString(undefined, {
        weekday: "short",
        day: "numeric",
        month: "short",
        hour: "2-digit",
        minute: "2-digit",
      })
    : "";
  const ended = t.state === "ended";
  return (
    <section
      aria-label="Free demo trial"
      className={cn(
        "qf-overview-panel flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between",
        className,
      )}
    >
      <div className="flex min-w-0 items-start gap-3">
        <span className="qf-overview-icon qf-overview-icon-sm mt-0.5" aria-hidden>
          <FlaskConical className="h-4 w-4" />
        </span>
        <div className="min-w-0">
          <p className="text-sm font-semibold text-[var(--fg)]">
            {active
              ? `Demo trial: ${left}`
              : ended
                ? "Your demo trial has ended"
                : `Try the robot free for ${t.days} days on a demo account`}
          </p>
          <p className="mt-0.5 text-sm leading-6 text-[var(--fg-muted)]">
            {active
              ? `The robot can trade your connected MT5 demo account until ${endsAt}. Live accounts need a plan.`
              : ended
                ? "Choose a plan to keep the robot running, on demo or live."
                : `No payment and no real money. Connect an MT5 demo account, press Start, and watch the robot trade it for ${t.days} days.`}
          </p>
        </div>
      </div>
      {active || ended ? (
        <Button asChild variant={ended ? "default" : "secondary"} className="shrink-0">
          <Link href="/pricing">{ended ? "See plans" : "Plans for live trading"}</Link>
        </Button>
      ) : (
        <Button className="shrink-0" onClick={() => start.mutate()} disabled={start.isPending}>
          {start.isPending ? "Starting…" : "Start free demo trial"}
        </Button>
      )}
    </section>
  );
}
