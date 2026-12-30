"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ProductTour } from "@/components/platform/product-tour";
import {
  getChecklist,
  setChecklistItem,
  type ChecklistState,
} from "@/lib/platform/onboarding";
import { ActivationCard } from "@/components/growth/activation-card";

const STEPS = [
  {
    title: "Open a free MT5 demo account",
    detail:
      "Do this with your own broker, for example XM or Exness. They give you a login, a password and a server name. Skip this step if you already have an account.",
  },
  {
    title: "Connect it to QuantForg",
    detail:
      "Choose your broker, then enter the MT5 login, password and server. Your money stays at your broker.",
    href: "/broker",
    action: "Connect account",
    checklist: "broker" as const,
  },
  {
    title: "Start the free 3-day trial",
    detail:
      "Press Start and watch the robot trade the demo account. No card and no real money. The trial stops by itself after 3 days.",
    href: "/robot-control-center",
    action: "Start trial",
  },
];

const MORE = [
  { label: "Gold signals", href: "/signals" },
  { label: "Free lessons", href: "/academy" },
  { label: "Markets", href: "/markets" },
  { label: "How a decision is made", href: "/learn/decision-lifecycle" },
  { label: "Plans for live accounts", href: "/pricing" },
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
        title="Start in 3 steps"
        description="Try the gold robot on a demo account first. A live account needs a plan and never starts by itself."
        actions={
          <div className="flex gap-2">
            <Button size="sm" variant="secondary" onClick={() => setTourOpen(true)}>
              Take a tour
            </Button>
          </div>
        }
      />

      {tourOpen ? (
        <ProductTour forceOpen onClose={() => setTourOpen(false)} />
      ) : null}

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
                  {checklist?.[s.checklist] ? "opened" : "to do"}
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
                    {s.action}
                  </Link>
                </Button>
              ) : null}
            </div>
          </li>
        ))}
      </ol>

      <h2 className="mb-2 mt-6 text-sm font-semibold text-[var(--fg)]">Free to use without a broker</h2>
      <div className="mb-6 flex flex-wrap gap-2">
        {MORE.map((m) => (
          <Button key={m.href} size="sm" variant="outline" asChild>
            <Link href={m.href}>{m.label}</Link>
          </Button>
        ))}
      </div>

      <ActivationCard showWhenComplete />
    </div>
  );
}
