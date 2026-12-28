"use client";

import { useQuery } from "@tanstack/react-query";
import {
    Award,
    CheckCircle2,
    ChevronDown,
    Circle,
    Clock,
    FileQuestion,
    GraduationCap,
    Layers,
    PlayCircle,
    Target,
    Users,
} from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMemo, useState } from "react";
import { CourseCover } from "@/components/academy/cover";
import { NextSteps } from "@/components/academy/next-steps";
import { SiteFooter } from "@/components/marketing/site-footer";
import { SiteHeader } from "@/components/marketing/site-header";
import { apiFetch } from "@/lib/api/client";
import { groupLessons } from "@/lib/courses/group";
import {
    CourseDetail,
    LEVEL_LABEL,
    formatMinutes,
    lessonRef,
} from "@/lib/courses/types";
import { cn } from "@/lib/utils";
import { useAuthOptional } from "@/providers/auth-provider";

type Progress = { completed_lesson_ids: string[]; percent: number };

function Shell({ children }: { children: React.ReactNode }) {
    return (
        <div className="flex min-h-screen flex-col bg-[var(--bg)]">
            <SiteHeader />
            <main className="mx-auto w-full max-w-6xl flex-1 px-4 pb-20 pt-6 sm:px-6">
                {children}
            </main>
            <SiteFooter />
        </div>
    );
}

export function CourseLanding({ initial }: { initial?: CourseDetail | null }) {
    const { slug } = useParams<{ slug: string }>();
    const auth = useAuthOptional();
    const signedIn = Boolean(auth?.isAuthenticated);
    const course = useQuery({
        queryKey: ["course", slug],
        queryFn: () =>
            apiFetch<CourseDetail>(`/courses/${slug}`, { auth: false }),
        initialData: initial ?? undefined,
    });
    const progress = useQuery({
        queryKey: ["course-progress", slug],
        enabled: signedIn,
        queryFn: () => apiFetch<Progress>(`/courses/${slug}/progress`),
    });
    const [open, setOpen] = useState<Record<string, boolean>>({ 0: true });

    const groups = useMemo(
        () => (course.data ? groupLessons(course.data) : []),
        [course.data],
    );
    const done = new Set(progress.data?.completed_lesson_ids ?? []);

    if (course.isLoading) {
        return (
            <Shell>
                <div className="grid gap-8 lg:grid-cols-[1fr_380px]">
                    <div className="space-y-3">
                        <div className="h-8 w-2/3 animate-pulse rounded bg-[var(--surface-2)]" />
                        <div className="h-24 animate-pulse rounded bg-[var(--surface-2)]" />
                    </div>
                    <div className="aspect-[16/9] animate-pulse rounded-[var(--radius-os)] bg-[var(--surface-2)]" />
                </div>
            </Shell>
        );
    }
    if (course.isError || !course.data) {
        return (
            <Shell>
                <p className="text-sm text-[var(--fg-muted)]">
                    This course was not found.
                </p>
                <Link
                    href="/courses"
                    className="mt-4 inline-block text-sm text-[var(--accent)]"
                >
                    Back to the Academy
                </Link>
            </Shell>
        );
    }
    const c = course.data.course;
    const lessons = course.data.lessons;
    const next = lessons.find((l) => !done.has(l.id)) ?? lessons[0];
    const started = done.size > 0;
    const complete = signedIn && progress.data?.percent === 100;
    const exam = lessons.find((l) => l.kind === "exam");
    const quizzes = lessons.filter(
        (l) => (l.quiz?.length ?? 0) > 0 && l.kind !== "exam",
    ).length;
    const practice = lessons.reduce(
        (n, l) =>
            n + (l.blocks ?? []).filter((b) => b.type === "exercise").length,
        0,
    );
    const cover =
        course.data.media?.find((m) => m.slot === "cover" && !m.lesson_id)
            ?.src ?? c.cover_media;

    const cta = complete
        ? {
              href: `/courses/${c.slug}/certificate`,
              label: "View your certificate",
              icon: Award,
          }
        : {
              href: `/courses/${c.slug}/learn/${lessonRef(next)}`,
              label: started ? "Continue learning" : "Start the course",
              icon: PlayCircle,
          };

    return (
        <Shell>
            <nav className="text-sm text-[var(--fg-muted)]">
                <Link href="/courses" className="hover:text-[var(--fg)]">
                    Academy
                </Link>
                <span className="mx-1.5">/</span>
                <span className="text-[var(--fg)]">{c.title}</span>
            </nav>

            <div className="mt-5 grid items-start gap-8 lg:grid-cols-[1fr_400px]">
                <div className="min-w-0">
                    <section>
                        <p className="text-xs font-semibold uppercase tracking-[0.16em] text-[var(--accent)]">
                            {LEVEL_LABEL[c.level]} · Free course with
                            certificate
                        </p>
                        <h1 className="mt-2 text-3xl font-semibold tracking-tight text-[var(--fg)] sm:text-4xl">
                            {c.title}
                        </h1>
                        {c.subtitle ? (
                            <p className="mt-2 text-lg text-[var(--fg-muted)]">
                                {c.subtitle}
                            </p>
                        ) : null}
                        <p className="mt-4 max-w-2xl leading-relaxed text-[var(--fg-muted)]">
                            {c.summary}
                        </p>
                        <dl className="mt-6 grid max-w-xl grid-cols-2 gap-3 sm:grid-cols-4">
                            {[
                                {
                                    icon: Layers,
                                    label: "Modules",
                                    value: groups.filter(
                                        (g) =>
                                            !g.lessons.every(
                                                (l) => l.kind === "exam",
                                            ),
                                    ).length,
                                },
                                {
                                    icon: GraduationCap,
                                    label: "Lessons",
                                    value: lessons.filter(
                                        (l) => l.kind !== "exam",
                                    ).length,
                                },
                                {
                                    icon: Clock,
                                    label: "Study time",
                                    value: c.hours
                                        ? `${c.hours} h`
                                        : formatMinutes(c.total_minutes),
                                },
                                {
                                    icon: FileQuestion,
                                    label: "Quizzes",
                                    value: quizzes + (exam ? 1 : 0),
                                },
                            ].map((s) => (
                                <div
                                    key={s.label}
                                    className="rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-3"
                                >
                                    <s.icon
                                        className="size-4 text-[var(--accent)]"
                                        aria-hidden
                                    />
                                    <dd className="mt-1.5 text-lg font-semibold text-[var(--fg)]">
                                        {s.value}
                                    </dd>
                                    <dt className="text-[11px] text-[var(--fg-muted)]">
                                        {s.label}
                                    </dt>
                                </div>
                            ))}
                        </dl>
                    </section>
                    <>
                        {c.outcomes?.length ? (
                            <section className="mt-10 rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-5 sm:p-6">
                                <h2 className="flex items-center gap-2 text-lg font-semibold text-[var(--fg)]">
                                    <Target
                                        className="size-5 text-[var(--accent)]"
                                        aria-hidden
                                    />
                                    What you will be able to do
                                </h2>
                                <ul className="mt-4 grid gap-3 sm:grid-cols-2">
                                    {c.outcomes.map((o) => (
                                        <li
                                            key={o}
                                            className="flex gap-2 text-sm text-[var(--fg-muted)]"
                                        >
                                            <CheckCircle2
                                                className="mt-0.5 size-4 shrink-0 text-[var(--success)]"
                                                aria-hidden
                                            />
                                            {o}
                                        </li>
                                    ))}
                                </ul>
                            </section>
                        ) : null}

                        <section className="mt-10">
                            <div className="flex items-end justify-between">
                                <h2 className="text-lg font-semibold text-[var(--fg)]">
                                    Course content
                                </h2>
                                <button
                                    type="button"
                                    className="text-xs text-[var(--accent)]"
                                    onClick={() =>
                                        setOpen(
                                            Object.fromEntries(
                                                groups.map((_, i) => [
                                                    i,
                                                    !Object.values(open).every(
                                                        Boolean,
                                                    ) ||
                                                        Object.keys(open)
                                                            .length <
                                                            groups.length,
                                                ]),
                                            ),
                                        )
                                    }
                                >
                                    Expand or collapse all
                                </button>
                            </div>
                            <div className="mt-3 divide-y divide-[var(--border)] overflow-hidden rounded-[var(--radius-os)] border border-[var(--border)]">
                                {groups.map((g, gi) => {
                                    const isOpen = Boolean(open[gi]);
                                    const mins = g.lessons.reduce(
                                        (n, l) => n + l.duration_min,
                                        0,
                                    );
                                    const finished = g.lessons.filter((l) =>
                                        done.has(l.id),
                                    ).length;
                                    return (
                                        <div
                                            key={g.id}
                                            className="bg-[var(--bg-elevated)]"
                                        >
                                            <button
                                                type="button"
                                                aria-expanded={isOpen}
                                                onClick={() =>
                                                    setOpen((o) => ({
                                                        ...o,
                                                        [gi]: !o[gi],
                                                    }))
                                                }
                                                className="flex w-full items-center gap-3 px-4 py-3.5 text-left hover:bg-[var(--surface-2)]"
                                            >
                                                <span className="grid size-8 shrink-0 place-items-center rounded-full bg-[var(--surface-2)] text-xs font-bold text-[var(--fg)]">
                                                    {gi + 1}
                                                </span>
                                                <span className="min-w-0 flex-1">
                                                    <span className="block font-medium text-[var(--fg)]">
                                                        {g.title}
                                                    </span>
                                                    <span className="block text-xs text-[var(--fg-muted)]">
                                                        {g.lessons.length}{" "}
                                                        {g.lessons.length === 1
                                                            ? "lesson"
                                                            : "lessons"}{" "}
                                                        · {formatMinutes(mins)}
                                                        {signedIn && finished
                                                            ? ` · ${finished}/${g.lessons.length} done`
                                                            : ""}
                                                    </span>
                                                </span>
                                                <ChevronDown
                                                    className={cn(
                                                        "size-4 shrink-0 text-[var(--fg-muted)] transition-transform",
                                                        isOpen && "rotate-180",
                                                    )}
                                                    aria-hidden
                                                />
                                            </button>
                                            {isOpen ? (
                                                <ol className="border-t border-[var(--border)] bg-[var(--bg)]/30">
                                                    {g.summary ? (
                                                        <li className="px-4 pb-1 pt-3 text-xs text-[var(--fg-muted)] sm:pl-[60px]">
                                                            {g.summary}
                                                        </li>
                                                    ) : null}
                                                    {g.lessons.map((l) => (
                                                        <li key={l.id}>
                                                            <Link
                                                                href={`/courses/${c.slug}/learn/${lessonRef(l)}`}
                                                                className="flex items-center gap-3 px-4 py-2.5 text-sm hover:bg-[var(--surface-2)] sm:pl-[60px]"
                                                            >
                                                                {done.has(
                                                                    l.id,
                                                                ) ? (
                                                                    <CheckCircle2
                                                                        className="size-4 shrink-0 text-[var(--success)]"
                                                                        aria-label="Completed"
                                                                    />
                                                                ) : l.kind ===
                                                                  "exam" ? (
                                                                    <Award
                                                                        className="size-4 shrink-0 text-[var(--accent)]"
                                                                        aria-hidden
                                                                    />
                                                                ) : (
                                                                    <Circle
                                                                        className="size-4 shrink-0 text-[var(--fg-subtle)]"
                                                                        aria-hidden
                                                                    />
                                                                )}
                                                                <span className="min-w-0 flex-1 text-[var(--fg)]">
                                                                    {l.title}
                                                                </span>
                                                                <span className="shrink-0 text-xs text-[var(--fg-muted)]">
                                                                    {
                                                                        l.duration_min
                                                                    }{" "}
                                                                    min
                                                                </span>
                                                            </Link>
                                                        </li>
                                                    ))}
                                                </ol>
                                            ) : null}
                                        </div>
                                    );
                                })}
                            </div>
                        </section>

                        <section className="mt-10 grid gap-4 sm:grid-cols-2">
                            {c.audience ? (
                                <div className="rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-5">
                                    <h2 className="flex items-center gap-2 font-semibold text-[var(--fg)]">
                                        <Users
                                            className="size-4 text-[var(--accent)]"
                                            aria-hidden
                                        />
                                        Who this course is for
                                    </h2>
                                    <p className="mt-2 text-sm text-[var(--fg-muted)]">
                                        {c.audience}
                                    </p>
                                </div>
                            ) : null}
                            {c.prerequisites?.length ? (
                                <div className="rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-5">
                                    <h2 className="flex items-center gap-2 font-semibold text-[var(--fg)]">
                                        <GraduationCap
                                            className="size-4 text-[var(--accent)]"
                                            aria-hidden
                                        />
                                        Before you start
                                    </h2>
                                    <ul className="mt-2 space-y-1 text-sm text-[var(--fg-muted)]">
                                        {c.prerequisites.map((p) => (
                                            <li key={p}>{p}</li>
                                        ))}
                                    </ul>
                                </div>
                            ) : null}
                        </section>

                        <NextSteps slug={c.slug} />

                        <p className="mt-10 text-xs text-[var(--fg-subtle)]">
                            Education only, not financial advice. Trading forex
                            and gold with leverage carries a high risk of losing
                            money quickly. Charts marked “Illustration” are
                            teaching examples, not real market data.
                        </p>
                    </>
                </div>
                <aside className="overflow-hidden rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] lg:sticky lg:top-20">
                    <CourseCover
                        slug={c.slug}
                        title={c.title}
                        theme={c.theme}
                        photo={cover}
                        className="aspect-[16/9]"
                    />
                    <div className="space-y-3 p-5">
                        {signedIn && progress.data ? (
                            <div>
                                <div className="flex justify-between text-xs text-[var(--fg-muted)]">
                                    <span>Your progress</span>
                                    <span className="font-semibold text-[var(--fg)]">
                                        {progress.data.percent}%
                                    </span>
                                </div>
                                <span className="mt-1.5 block h-2 overflow-hidden rounded-full bg-[var(--border)]">
                                    <span
                                        className="block h-full rounded-full bg-[var(--accent)]"
                                        style={{
                                            width: `${progress.data.percent}%`,
                                        }}
                                    />
                                </span>
                            </div>
                        ) : null}
                        <Link
                            href={cta.href}
                            className="flex h-12 items-center justify-center gap-2 rounded-md bg-[var(--accent)] text-sm font-semibold text-[var(--accent-fg)] hover:opacity-90"
                        >
                            <cta.icon className="size-4" aria-hidden />{" "}
                            {cta.label}
                        </Link>
                        {!signedIn ? (
                            <p className="text-center text-xs text-[var(--fg-muted)]">
                                Free to read.{" "}
                                <Link
                                    href={`/register?next=/courses/${c.slug}`}
                                    className="text-[var(--accent)]"
                                >
                                    Create an account
                                </Link>{" "}
                                to save progress, take quizzes and earn the
                                certificate.
                            </p>
                        ) : null}
                        <ul className="space-y-2 border-t border-[var(--border)] pt-3 text-sm text-[var(--fg-muted)]">
                            <li className="flex gap-2">
                                <CheckCircle2
                                    className="mt-0.5 size-4 shrink-0 text-[var(--accent)]"
                                    aria-hidden
                                />
                                {practice} practice exercises with worked
                                answers
                            </li>
                            <li className="flex gap-2">
                                <CheckCircle2
                                    className="mt-0.5 size-4 shrink-0 text-[var(--accent)]"
                                    aria-hidden
                                />
                                Original diagrams and annotated charts
                            </li>
                            <li className="flex gap-2">
                                <CheckCircle2
                                    className="mt-0.5 size-4 shrink-0 text-[var(--accent)]"
                                    aria-hidden
                                />
                                Quiz after every lesson, final exam (80% to
                                pass)
                            </li>
                            <li className="flex gap-2">
                                <Award
                                    className="mt-0.5 size-4 shrink-0 text-[var(--accent)]"
                                    aria-hidden
                                />
                                Certificate of completion
                            </li>
                        </ul>
                    </div>
                </aside>
            </div>
        </Shell>
    );
}
