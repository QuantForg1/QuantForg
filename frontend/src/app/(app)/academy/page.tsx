"use client";

import { useQuery } from "@tanstack/react-query";
import { GraduationCap, LineChart, MessagesSquare } from "lucide-react";
import { Suspense } from "react";
import { CourseCatalog } from "@/components/courses/course-catalog";
import { PageMotion } from "@/components/desk/motion";
import { HubTabs, useHubTab, type HubTab } from "@/components/growth/hub-tabs";
import { OutlookView, type Outlook } from "@/components/growth/outlook-view";
import { PageHeader } from "@/components/layout/page-header";
import { CommunityPanel } from "@/components/trading/community-panel";
import { apiFetch } from "@/lib/api/client";

const TABS: HubTab[] = [
  { id: "academy", label: "Academy", icon: GraduationCap },
  { id: "feed", label: "Feed", icon: MessagesSquare },
  { id: "outlook", label: "Weekly outlook", icon: LineChart },
];

function Outlooks() {
  const q = useQuery({
    queryKey: ["outlook"],
    queryFn: () => apiFetch<{ outlooks: Outlook[] }>("/outlook", { auth: false }),
    staleTime: 10 * 60_000,
  });
  const list = q.data?.outlooks ?? [];
  if (q.isLoading) return <div className="h-64 animate-pulse rounded-[var(--radius-os)] bg-[var(--surface-2)]" />;
  if (!list.length)
    return (
      <p className="rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-6 text-sm text-[var(--fg-muted)]">
        The weekly gold outlook is published every Monday morning: key levels, the week&apos;s news and what to watch either way.
      </p>
    );
  return (
    <div className="space-y-4">
      {list.map((o, i) => (
        <OutlookView key={o.week} o={o} compact={i > 0} />
      ))}
    </div>
  );
}

function LearnHub() {
  const [tab, setTab] = useHubTab(TABS);
  return (
    <PageMotion>
      <PageHeader
        eyebrow="Community"
        title="Learn & community"
        description="Free courses with quizzes and certificates, the members' feed, and the weekly gold outlook, in one place."
      />
      <div className="space-y-5">
        <HubTabs tabs={TABS} current={tab} onChange={setTab} />
        {tab === "feed" ? <CommunityPanel embedded /> : tab === "outlook" ? <Outlooks /> : <CourseCatalog />}
      </div>
    </PageMotion>
  );
}

export default function LearnPage() {
  return (
    <Suspense fallback={null}>
      <LearnHub />
    </Suspense>
  );
}
