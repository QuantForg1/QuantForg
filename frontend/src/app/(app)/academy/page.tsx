"use client";

import { useQuery } from "@tanstack/react-query";
import { Award, BookOpen, GraduationCap, LineChart, MessagesSquare, PlayCircle } from "lucide-react";
import Link from "next/link";
import { Suspense } from "react";
import { CourseCatalog, type CourseProgress } from "@/components/courses/course-catalog";
import type { CourseSummary } from "@/lib/courses/types";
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

function AcademyHome() {
  const catalog = useQuery({
    queryKey: ["courses-catalog"],
    queryFn: () => apiFetch<{ courses: CourseSummary[] }>("/courses", { auth: false }),
  });
  const prog = useQuery({
    queryKey: ["courses-my-progress"],
    queryFn: () => apiFetch<{ progress: CourseProgress }>("/courses/me/progress"),
    retry: false,
  });
  const courses = catalog.data?.courses ?? [];
  const progress = prog.data?.progress ?? {};
  const started = courses.filter((c) => (progress[c.slug]?.percent ?? 0) > 0 && progress[c.slug].percent < 100);
  const finished = courses.filter((c) => progress[c.slug]?.percent >= 100).length;
  const next = started[0] ?? courses.find((c) => !progress[c.slug]?.percent);
  const stats = [
    { icon: BookOpen, label: "Free courses", value: courses.length },
    { icon: PlayCircle, label: "In progress", value: started.length },
    { icon: Award, label: "Certificates", value: finished },
  ];
  return (
    <div className="space-y-5">
      <div className="grid grid-cols-3 gap-3">
        {stats.map((s) => (
          <div key={s.label} className="min-w-0 rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-3 sm:p-4">
            <s.icon className="size-4 text-[var(--accent)]" aria-hidden />
            <p className="mt-2 text-xl font-semibold tabular-nums text-[var(--fg)] sm:text-2xl">{catalog.isLoading ? "–" : s.value}</p>
            <p className="truncate text-[11px] text-[var(--fg-muted)] sm:text-xs">{s.label}</p>
          </div>
        ))}
      </div>
      {next ? (
        <Link
          href={`/courses/${next.slug}`}
          className="flex items-center gap-4 rounded-[var(--radius-os)] border border-[var(--accent)]/40 bg-[var(--accent)]/10 p-4 transition-colors hover:border-[var(--accent)] sm:p-5"
        >
          <span className="grid size-11 shrink-0 place-items-center rounded-full bg-[var(--accent)] text-[var(--accent-fg)]">
            <PlayCircle className="size-5" aria-hidden />
          </span>
          <span className="min-w-0 flex-1">
            <span className="block text-xs font-medium uppercase tracking-[0.12em] text-[var(--accent)]">
              {progress[next.slug]?.percent ? "Continue learning" : "Start here"}
            </span>
            <span className="mt-0.5 block truncate text-base font-semibold text-[var(--fg)]">{next.title}</span>
            <span className="text-xs text-[var(--fg-muted)]">
              {progress[next.slug]
                ? `${progress[next.slug].completed} of ${progress[next.slug].total} lessons done`
                : `${next.lesson_count} lessons · free certificate at the end`}
            </span>
          </span>
        </Link>
      ) : null}
      <CourseCatalog progress={progress} compact />
    </div>
  );
}

function LearnHub() {
  const [tab, setTab] = useHubTab(TABS);
  return (
    <PageMotion>
      <PageHeader
        eyebrow="Academy"
        title="Learn & community"
        description="Free courses with quizzes and certificates, a feed with everything new from members and QuantForg, and the weekly gold outlook."
      />
      <div className="space-y-5">
        <HubTabs tabs={TABS} current={tab} onChange={setTab} />
        {tab === "feed" ? <CommunityPanel embedded stream /> : tab === "outlook" ? <Outlooks /> : <AcademyHome />}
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
