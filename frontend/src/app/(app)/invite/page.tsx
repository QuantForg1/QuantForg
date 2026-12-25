"use client";

import { useQuery } from "@tanstack/react-query";
import { Banknote, Gift, Users } from "lucide-react";
import { Suspense } from "react";
import { PageMotion } from "@/components/desk/motion";
import { AffiliateView } from "@/components/growth/affiliate-view";
import { HubTabs, useHubTab, type HubTab } from "@/components/growth/hub-tabs";
import { PageHeader } from "@/components/layout/page-header";
import { ReferralPanel } from "@/components/trading/referral-panel";
import { apiFetch } from "@/lib/api/client";
import { growthApi, usd } from "@/lib/growth/api";

const TABS: HubTab[] = [
  { id: "friends", label: "Free months", icon: Gift },
  { id: "cash", label: "Cash commissions", icon: Banknote },
];

function Summary({ onPick }: { onPick: (id: string) => void }) {
  const ref = useQuery({
    queryKey: ["referrals"],
    queryFn: () => apiFetch<{ history?: unknown[]; reward_days_applied?: number; reward_days_pending?: number }>("/referrals/me"),
    retry: false,
  });
  const aff = useQuery({ queryKey: ["growth", "affiliate"], queryFn: growthApi.affiliate, retry: false });
  const a = aff.data;
  const cards = [
    {
      id: "friends",
      icon: Users,
      title: "Friends invited",
      value: String(ref.data?.history?.length ?? 0),
      note: `${ref.data?.reward_days_applied ?? 0} free days earned${ref.data?.reward_days_pending ? ` · ${ref.data.reward_days_pending} pending` : ""}`,
    },
    {
      id: "cash",
      icon: Banknote,
      title: a?.joined ? "Cash available" : "Cash commission",
      value: a?.joined ? usd(a.balances.available) : a ? `${a.rate_pct}%` : "–",
      note: a?.joined ? `${usd(a.balances.lifetime)} earned in total` : "of every payment. Join in one step",
    },
  ];
  return (
    <div className="grid grid-cols-2 gap-3">
      {cards.map((c) => (
        <button
          key={c.id}
          type="button"
          onClick={() => onPick(c.id)}
          className="min-w-0 rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-4 text-left transition-colors hover:border-[var(--accent)]"
        >
          <span className="flex items-center gap-2 text-xs font-medium text-[var(--fg-muted)]">
            <c.icon className="size-4 text-[var(--accent)]" aria-hidden /> {c.title}
          </span>
          <span className="mt-1.5 block text-2xl font-semibold tabular-nums text-[var(--fg)]">{c.value}</span>
          <span className="mt-0.5 block truncate text-xs text-[var(--fg-subtle)]">{c.note}</span>
        </button>
      ))}
    </div>
  );
}

function InviteHub() {
  const [tab, setTab] = useHubTab(TABS);
  return (
    <PageMotion>
      <PageHeader
        eyebrow="Rewards"
        title="Invite & earn"
        description="One personal link, two rewards: a free month for every friend whose first payment goes through, and a cash commission on every payment if you join the affiliate program."
      />
      <div className="space-y-5">
        <Summary onPick={setTab} />
        <HubTabs tabs={TABS} current={tab} onChange={setTab} />
        {tab === "cash" ? <AffiliateView embedded /> : <ReferralPanel embedded />}
      </div>
    </PageMotion>
  );
}

export default function InvitePage() {
  return (
    <Suspense fallback={null}>
      <InviteHub />
    </Suspense>
  );
}
