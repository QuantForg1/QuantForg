"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useMemo, useState } from "react";
import { apiFetch } from "@/lib/api/client";
import { CourseSummary, LEVEL_LABEL, formatMinutes } from "@/lib/courses/types";

type Catalog = { courses: CourseSummary[]; available?: boolean };

/** Course list with search and level filter, shared by /courses and /learn. */
export type CourseProgress = Record<string, { completed: number; total: number; percent: number }>;

export function CourseCatalog({ progress, compact = false }: { progress?: CourseProgress; compact?: boolean } = {}) {
  const [q, setQ] = useState("");
  const [level, setLevel] = useState<"all" | CourseSummary["level"]>("all");
  const query = useQuery({
    queryKey: ["courses-catalog"],
    queryFn: () => apiFetch<Catalog>("/courses", { auth: false }),
  });

  const shown = useMemo(() => {
    const term = q.trim().toLowerCase();
    return (query.data?.courses ?? []).filter(
      (c) =>
        (level === "all" || c.level === level) &&
        (!term || `${c.title} ${c.summary}`.toLowerCase().includes(term)),
    );
  }, [query.data, q, level]);

  return (
    <div>
    <div className={compact ? "flex flex-wrap items-center gap-3" : "mt-8 flex flex-wrap items-center gap-3"}>
      <input
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder="Search courses"
        aria-label="Search courses"
        className="h-10 w-full max-w-xs rounded-lg border border-[var(--border)] bg-[var(--surface-2)] px-3 text-sm outline-none focus:ring-2 focus:ring-[var(--ring)]"
      />
      <select
        value={level}
        onChange={(e) => setLevel(e.target.value as typeof level)}
        aria-label="Filter by level"
        className="h-10 rounded-lg border border-[var(--border)] bg-[var(--surface-2)] px-3 text-sm"
      >
        <option value="all">All levels</option>
        <option value="beginner">Beginner</option>
        <option value="intermediate">Intermediate</option>
        <option value="advanced">Advanced</option>
      </select>
    </div>

    <section className={compact ? "mt-4" : "mt-8"} aria-live="polite">
      {query.isLoading ? (
        <p className="text-sm text-[var(--fg-muted)]">Loading courses…</p>
      ) : query.isError ? (
        <p className="rounded-lg border border-[var(--border)] p-4 text-sm text-[var(--fg-muted)]">
          Courses could not be loaded right now. Please try again in a moment.
        </p>
      ) : shown.length === 0 ? (
        <p className="rounded-lg border border-[var(--border)] p-6 text-sm text-[var(--fg-muted)]">
          {(query.data?.courses.length ?? 0) === 0
            ? "The first courses are being written. Check back soon."
            : "No course matches your search."}
        </p>
      ) : (
        <ul className="grid gap-4 sm:grid-cols-2">
          {shown.map((c) => (
            <li key={c.id}>
              <Link
                href={`/courses/${c.slug}`}
                className="block h-full rounded-xl border border-[var(--border)] bg-[var(--surface-2)] p-5 transition hover:border-[var(--accent)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)]"
              >
                <p className="text-xs uppercase tracking-wide text-[var(--accent)]">{LEVEL_LABEL[c.level]}</p>
                <h2 className="mt-2 text-lg font-semibold">{c.title}</h2>
                {c.summary ? (
                  <p className="mt-2 line-clamp-3 text-sm text-[var(--fg-muted)]">{c.summary}</p>
                ) : null}
                <p className="mt-4 text-xs text-[var(--fg-muted)]">
                  {c.lesson_count} {c.lesson_count === 1 ? "lesson" : "lessons"} ·{" "}
                  {formatMinutes(c.total_minutes)} · Free
                  {progress?.[c.slug]?.percent ? ` · ${progress[c.slug].percent}% done` : ""}
                </p>
                {progress?.[c.slug]?.percent ? (
                  <span className="mt-2 block h-1.5 overflow-hidden rounded-full bg-[var(--border)]" aria-hidden>
                    <span
                      className="block h-full rounded-full bg-[var(--accent)]"
                      style={{ width: `${Math.min(100, progress[c.slug].percent)}%` }}
                    />
                  </span>
                ) : null}
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
    </div>
  );
}
