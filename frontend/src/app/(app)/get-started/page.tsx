"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  ProductTour,
  ProductTourTrigger,
} from "@/components/platform/product-tour";
import { BILLING_PLANS, formatUsd, FREE_TRIAL_AVAILABLE } from "@/lib/billing/plans";
import {
  getChecklist,
  setChecklistItem,
  type ChecklistState,
} from "@/lib/platform/onboarding";
import { ActivationCard } from "@/components/growth/activation-card";

const STEPS = [
  {
    title: "Welcome to QuantForg",
    detail:
      "QuantForg is MT5 software for XAUUSD. Your funds stay at your broker. Research does not require a broker connection, and this guide never asks for a broker password.",
  },
  {
    title: "Read what the product will and will not do",
    detail:
      "Analysis is not an order. A failed risk check means no order is submitted. A stop is not a guaranteed fill price. A simulation is not broker profit and loss. The trade record shows only what was really stored.",
    href: "/learn",
    checklist: "guides" as const,
  },
  {
    title: "Explore markets",
    detail:
      "Open Markets to see the instruments QuantForg can research. The list comes from the live broker feed.",
    href: "/markets",
    checklist: "markets" as const,
  },
  {
    title: "Read what a decision means",
    detail:
      "BUY or SELL in a report is what the robot wanted to do. The trade is open only after your broker confirms it. If a safety check stops it, no order is sent.",
    href: "/learn/decision-lifecycle",
  },
  {
    title: "View research signals",
    detail:
      "See the gold signals even before you connect MT5. A signal is information, not an order on your account.",
    href: "/signals",
    checklist: "signals" as const,
  },
  {
    title: "Connect a broker when ready",
    detail:
      "Broker connection is optional until you want account data or live execution. Research continues without it.",
    href: "/broker",
    checklist: "broker" as const,
  },
  {
    title: "Configure trading preferences",
    detail: "Set appearance, notifications, and workspace defaults in Settings. This checklist is saved in this browser only.",
    href: "/settings",
    checklist: "preferences" as const,
  },
  {
    title: "Review plans before you subscribe",
    detail: FREE_TRIAL_AVAILABLE
      ? "See the pricing page for the current offer."
      : `Current software prices: ${BILLING_PLANS.map((plan) => `${plan.name} ${formatUsd(plan.monthlyPriceUsd)}`).join(", ")}. The robot can run free for 3 days on a demo account; live accounts need a plan. A plan does not bypass a risk check, and opening the pricing page is not a subscription.`,
    href: "/pricing",
    checklist: "plans" as const,
  },
  {
    title: "Enable live trading only when explicitly ready",
    detail:
      "Live trading stays disabled until you connect a broker and pass existing risk, ownership, and authorization checks. QuantForg never auto-enables live trading.",
    href: "/broker",
    checklist: "live_ready" as const,
  },
];

export default function GetStartedPage() {
  const [checklist, setChecklist] = useState<ChecklistState | null>(null);
  const [tourOpen, setTourOpen] = useState(false);

  useEffect(() => {
    setChecklist(getChecklist());
  }, []);

  return (
    <div>
      <PageHeader
        eyebrow="Onboarding"
        title="Welcome to QuantForg"
        description="Start with markets and research. Connect a broker later. Live trading stays off until you enable it."
        actions={
          <div className="flex gap-2">
            <ProductTourTrigger />
            <Button size="sm" onClick={() => setTourOpen(true)}>
              Start tour
            </Button>
          </div>
        }
      />

      {tourOpen ? (
        <ProductTour forceOpen onClose={() => setTourOpen(false)} />
      ) : null}

      <ActivationCard className="mb-6" showWhenComplete />

      <h2 className="mb-3 text-sm font-semibold text-[var(--fg)]">How QuantForg works</h2>
      <ol className="space-y-3">
        {STEPS.map((s, index) => (
          <li
            key={s.title}
            className="flex flex-col gap-2 rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--surface)] px-4 py-3 sm:flex-row sm:items-center sm:justify-between"
          >
            <div className="min-w-0">
              <p className="text-[11px] font-medium uppercase tracking-[0.12em] text-[var(--fg-subtle)]">
                Step {index + 1}
              </p>
              <p className="mt-1 text-sm font-medium text-[var(--fg)]">{s.title}</p>
              <p className="mt-1 text-sm leading-relaxed text-[var(--fg-muted)]">{s.detail}</p>
            </div>
            <div className="flex shrink-0 items-center gap-2">
              {s.checklist ? (
                <Badge tone={checklist?.[s.checklist] ? "success" : "neutral"}>
                  {checklist?.[s.checklist] ? "done" : "next"}
                </Badge>
              ) : null}
              {s.href ? (
                <Button size="sm" variant="secondary" asChild>
                  <Link
                    href={s.href}
                    onClick={() =>
                      s.checklist
                        ? setChecklist(setChecklistItem(s.checklist, true))
                        : undefined
                    }
                  >
                    Continue
                  </Link>
                </Button>
              ) : null}
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}
