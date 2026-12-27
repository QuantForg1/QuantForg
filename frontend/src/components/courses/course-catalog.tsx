"use client";

import { useQuery } from "@tanstack/react-query";
import { Clock, GraduationCap, Layers, Lock, Search } from "lucide-react";
import Link from "next/link";
import { useMemo, useState } from "react";
import { CourseCover } from "@/components/academy/cover";
import { apiFetch } from "@/lib/api/client";
import { ACADEMY_PLAN, PATHS, type PathId } from "@/lib/academy/plan";
import { CourseSummary, LEVEL_LABEL, formatMinutes } from "@/lib/courses/types";
import { cn } from "@/lib/utils";

type Catalog = { courses: CourseSummary[]; available?: boolean };
export type CourseProgress = Record<string, { completed: number; total: number; percent: number }>;

type Card =
  | { live: true; course: CourseSummary; path: PathId }
  | { live: false; plan: (typeof ACADEMY_PLAN)[number]; path: PathId };

function hoursLabel(c: CourseSummary) {
  if (c.hours) return `${c.hours} h`;
  return formatMinutes(c.total_minutes);
}

function LiveCard({ c, progress }: { c: CourseSummary; progress?: CourseProgress[string] }) {
  return (
    <Link
      href={`/courses/${c.slug}`}
      className="group flex flex-col overflow-hidden rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] transition-all hover:-translate-y-0.5 hover:border-[var(--accent)] hover:shadow-lg"
    >
      <CourseCover slug={c.slug} title={c.title} theme={c.theme} photo={c.cover_media} label={LEVEL_LABEL[c.level]} className="aspect-[16/9]" />
      <div className="flex flex-1 flex-col p-4">
        <h3 className="font-semibold text-[var(--fg)] group-hover:text-[var(--accent)]">{c.title}</h3>
        <p className="mt-1 line-clamp-2 text-sm text-[var(--fg-muted)]">{c.subtitle || c.summary}</p>
        <div className="mt-auto flex flex-wrap items-center gap-x-3 gap-y-1 pt-4 text-xs text-[var(--fg-muted)]">
          {c.module_count ? (
            <span className="inline-flex items-center gap-1"><Layers className="size-3.5" aria-hidden />{c.module_count} modules</span>
          ) : null}
          <span className="inline-flex items-center gap-1"><GraduationCap className="size-3.5" aria-hidden />{c.lesson_count} lessons</span>
          <span className="inline-flex items-center gap-1"><Clock className="size-3.5" aria-hidden />{hoursLabel(c)}</span>
          <span className="ml-auto font-medium text-[var(--success)]">Free · Certificate</span>
        </div>
        {progress?.percent ? (
          <div className="mt-3">
            <div className="flex justify-between text-[11px] text-[var(--fg-muted)]"><span>{progress.completed} of {progress.total} done</span><span>{progress.percent}%</span></div>
            <span className="mt-1 block h-1.5 overflow-hidden rounded-full bg-[var(--border)]">
              <span className="block h-full rounded-full bg-[var(--accent)]" style={{ width: `${Math.min(100, progress.percent)}%` }} />
            </span>
          </div>
        ) : null}
      </div>
    </Link>
  );
}

function PlannedCard({ p }: { p: (typeof ACADEMY_PLAN)[number] }) {
  return (
    <div className="flex flex-col overflow-hidden rounded-[var(--radius-os)] border border-dashed border-[var(--border)] bg-[var(--bg-elevated)]/60">
      <div className="relative">
        <CourseCover slug={p.slug} title={p.title} theme={p.theme} label={LEVEL_LABEL[p.level]} className="aspect-[16/9] opacity-55 saturate-50" />
        <span className="absolute right-3 top-3 inline-flex items-center gap-1 rounded-full bg-black/55 px-2.5 py-1 text-[11px] font-medium text-white backdrop-blur">
          <Lock className="size-3" aria-hidden /> In production
        </span>
      </div>
      <div className="flex flex-1 flex-col p-4">
        <h3 className="font-semibold text-[var(--fg)]">{p.title}</h3>
        <p className="mt-1 text-sm text-[var(--fg-muted)]">{p.blurb}</p>
        <div className="mt-auto flex flex-wrap gap-1.5 pt-4">
          {p.topics.map((t) => (
            <span key={t} className="rounded-full border border-[var(--border)] px-2 py-0.5 text-[11px] text-[var(--fg-muted)]">{t}</span>
          ))}
        </div>
      </div>
    </div>
  );
}

/** The Academy: learning paths with published and upcoming courses. */
export function CourseCatalog({ progress, compact = false }: { progress?: CourseProgress; compact?: boolean } = {}) {
  const [q, setQ] = useState("");
  const query = useQuery({
    queryKey: ["courses-catalog"],
    queryFn: () => apiFetch<Catalog>("/courses", { auth: false }),
  });
  const live = useMemo(() => query.data?.courses ?? [], [query.data]);

  const cards = useMemo<Card[]>(() => {
    const bySlug = new Map(live.map((c) => [c.slug, c]));
    const out: Card[] = ACADEMY_PLAN.map((p) => {
      const c = bySlug.get(p.slug);
      return c ? { live: true as const, course: c, path: p.path } : { live: false as const, plan: p, path: p.path };
    });
    // Courses created in the Course Studio that are not in the plan.
    for (const c of live) {
      if (!ACADEMY_PLAN.some((p) => p.slug === c.slug)) {
        const path = (["beginner", "intermediate", "advanced", "professional"].includes(c.level) ? c.level : "beginner") as PathId;
        out.push({ live: true, course: c, path });
      }
    }
    return out;
  }, [live]);

  const term = q.trim().toLowerCase();
  const match = (card: Card) => {
    if (!term) return true;
    const text = card.live ? `${card.course.title} ${card.course.summary}` : `${card.plan.title} ${card.plan.blurb} ${card.plan.topics.join(" ")}`;
    return text.toLowerCase().includes(term);
  };
  const liveCount = cards.filter((c) => c.live).length;
  const lessons = live.reduce((n, c) => n + c.lesson_count, 0);

  return (
    <div className={compact ? "" : "mt-8"}>
      <div className="flex flex-wrap items-center gap-3">
        <label className="relative w-full min-w-0 sm:w-auto sm:flex-1">
          <span className="sr-only">Search courses</span>
          <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-[var(--fg-subtle)]" aria-hidden />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search courses and topics"
            className="h-11 w-full rounded-md border border-[var(--border)] bg-[var(--bg-elevated)] pl-9 pr-3 text-sm placeholder:text-[var(--fg-subtle)] focus:border-[var(--accent)] focus:outline-none"
          />
        </label>
        <p className="text-xs text-[var(--fg-muted)]">
          {liveCount} of {ACADEMY_PLAN.length} courses live · {lessons} lessons · free
        </p>
      </div>

      {query.isLoading ? (
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[0, 1, 2].map((i) => <div key={i} className="aspect-[4/3] animate-pulse rounded-[var(--radius-os)] bg-[var(--surface-2)]" />)}
        </div>
      ) : (
        PATHS.map((path) => {
          const items = cards.filter((c) => c.path === path.id && match(c));
          if (!items.length) return null;
          return (
            <section key={path.id} className="mt-10" aria-labelledby={`path-${path.id}`}>
              <div className="mb-4 flex items-end justify-between gap-3 border-b border-[var(--border)] pb-3">
                <div>
                  <h2 id={`path-${path.id}`} className="text-lg font-semibold text-[var(--fg)]">{path.title}</h2>
                  <p className="text-sm text-[var(--fg-muted)]">{path.description}</p>
                </div>
                <span className="shrink-0 text-xs text-[var(--fg-subtle)]">{items.length} courses</span>
              </div>
              <div className={cn("grid gap-4 sm:grid-cols-2", compact ? "xl:grid-cols-3" : "lg:grid-cols-3")}>
                {items.map((card) =>
                  card.live ? (
                    <LiveCard key={card.course.slug} c={card.course} progress={progress?.[card.course.slug]} />
                  ) : (
                    <PlannedCard key={card.plan.slug} p={card.plan} />
                  ),
                )}
              </div>
            </section>
          );
        })
      )}
      <p className="mt-10 text-xs text-[var(--fg-subtle)]">
        Education only, not financial advice. Trading leveraged products carries a high risk of losing money.
      </p>
    </div>
  );
}
