"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, ArrowRight, Award, CheckCircle2, Circle, Clock, ListTree, Target, X } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { LessonBlocks, Rich } from "@/components/academy/blocks";
import { LessonQuiz } from "@/components/academy/lesson-quiz";
import { NextSteps } from "@/components/academy/next-steps";
import { BrandMark } from "@/components/brand/brand-logo";
import { apiFetch } from "@/lib/api/client";
import { groupLessons } from "@/lib/courses/group";
import { type CourseDetail, lessonRef } from "@/lib/courses/types";
import { cn } from "@/lib/utils";
import { useAuthOptional } from "@/providers/auth-provider";

type Progress = { completed_lesson_ids: string[]; percent: number };

export function LessonPlayer({ initial }: { initial?: CourseDetail | null }) {
  const { slug, lesson: ref } = useParams<{ slug: string; lesson: string }>();
  const auth = useAuthOptional();
  const signedIn = Boolean(auth?.isAuthenticated);
  const qc = useQueryClient();
  const [menu, setMenu] = useState(false);
  const course = useQuery({ queryKey: ["course", slug], queryFn: () => apiFetch<CourseDetail>(`/courses/${slug}`, { auth: false }), initialData: initial ?? undefined });
  const progress = useQuery({ queryKey: ["course-progress", slug], enabled: signedIn, queryFn: () => apiFetch<Progress>(`/courses/${slug}/progress`) });
  const complete = useMutation({
    mutationFn: (id: string) => apiFetch<Progress>(`/courses/${slug}/lessons/${id}/complete`, { method: "POST" }),
    onSuccess: (data) => qc.setQueryData(["course-progress", slug], data),
  });

  const groups = useMemo(() => (course.data ? groupLessons(course.data) : []), [course.data]);
  const lessons = course.data?.lessons ?? [];
  const idx = lessons.findIndex((l) => lessonRef(l) === ref || l.id === ref);
  const lesson = idx >= 0 ? lessons[idx] : undefined;
  const prev = idx > 0 ? lessons[idx - 1] : undefined;
  const next = idx >= 0 && idx < lessons.length - 1 ? lessons[idx + 1] : undefined;
  const done = new Set(progress.data?.completed_lesson_ids ?? []);
  const group = groups.find((g) => g.lessons.some((l) => l.id === lesson?.id));
  const media = (course.data?.media ?? []).filter((m) => m.lesson_id === lesson?.id);

  useEffect(() => {
    setMenu(false);
    window.scrollTo({ top: 0 });
  }, [ref]);

  if (course.isLoading) return <div className="min-h-screen bg-[var(--bg)] p-8"><div className="mx-auto h-8 max-w-3xl animate-pulse rounded bg-[var(--surface-2)]" /></div>;
  if (!course.data || !lesson) {
    return (
      <div className="grid min-h-screen place-items-center bg-[var(--bg)] p-6 text-center">
        <div>
          <p className="text-[var(--fg-muted)]">This lesson was not found.</p>
          <Link href={`/courses/${slug}`} className="mt-3 inline-block text-sm text-[var(--accent)]">Back to the course</Link>
        </div>
      </div>
    );
  }
  const c = course.data.course;
  const isExam = lesson.kind === "exam";
  const hasQuiz = (lesson.quiz?.length ?? 0) > 0;
  const isDone = done.has(lesson.id);
  const legacyBody = !(lesson.blocks?.length) && lesson.body;

  const Curriculum = (
    <nav aria-label="Course content" className="space-y-5">
      {groups.map((g, gi) => (
        <div key={g.id}>
          <p className="px-2 text-[11px] font-semibold uppercase tracking-[0.12em] text-[var(--fg-subtle)]">{gi + 1}. {g.title}</p>
          <ol className="mt-1.5 space-y-0.5">
            {g.lessons.map((l) => {
              const active = l.id === lesson.id;
              return (
                <li key={l.id}>
                  <Link
                    href={`/courses/${slug}/learn/${lessonRef(l)}`}
                    aria-current={active ? "page" : undefined}
                    className={cn("flex items-start gap-2.5 rounded-md px-2 py-2 text-sm", active ? "bg-[var(--accent)]/12 font-medium text-[var(--fg)]" : "text-[var(--fg-muted)] hover:bg-[var(--surface-2)] hover:text-[var(--fg)]")}
                  >
                    {done.has(l.id) ? <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-[var(--success)]" aria-label="Completed" /> : l.kind === "exam" ? <Award className="mt-0.5 size-4 shrink-0 text-[var(--accent)]" aria-hidden /> : <Circle className={cn("mt-0.5 size-4 shrink-0", active ? "text-[var(--accent)]" : "text-[var(--fg-subtle)]")} aria-hidden />}
                    <span className="flex-1">{l.title}</span>
                    <span className="shrink-0 text-[11px] text-[var(--fg-subtle)]">{l.duration_min}m</span>
                  </Link>
                </li>
              );
            })}
          </ol>
        </div>
      ))}
    </nav>
  );

  return (
    <div className="min-h-screen bg-[var(--bg)]">
      <header className="sticky top-0 z-40 border-b border-[var(--border)] bg-[var(--bg-solid)] backdrop-blur-xl">
        <div className="flex h-14 items-center gap-3 px-3 sm:px-5">
          <Link href={`/courses/${slug}`} className="flex min-w-0 items-center gap-2.5" aria-label="Back to the course">
            <BrandMark size={28} />
            <span className="hidden min-w-0 truncate text-sm font-medium text-[var(--fg)] sm:block">{c.title}</span>
          </Link>
          <div className="ml-auto flex items-center gap-3">
            {signedIn && progress.data ? (
              <div className="hidden items-center gap-2 sm:flex">
                <span className="block h-1.5 w-32 overflow-hidden rounded-full bg-[var(--border)]"><span className="block h-full rounded-full bg-[var(--accent)]" style={{ width: `${progress.data.percent}%` }} /></span>
                <span className="text-xs tabular-nums text-[var(--fg-muted)]">{progress.data.percent}%</span>
              </div>
            ) : null}
            <button type="button" onClick={() => setMenu(true)} className="inline-flex h-9 items-center gap-1.5 rounded-md border border-[var(--border)] px-3 text-xs font-medium lg:hidden">
              <ListTree className="size-4" aria-hidden /> Lessons
            </button>
          </div>
        </div>
        {signedIn && progress.data ? <span className="block h-0.5 bg-[var(--accent)] sm:hidden" style={{ width: `${progress.data.percent}%` }} /> : null}
      </header>

      <div className="mx-auto flex max-w-7xl">
        <aside className="sticky top-14 hidden h-[calc(100vh-3.5rem)] w-80 shrink-0 overflow-y-auto border-r border-[var(--border)] p-4 lg:block">{Curriculum}</aside>

        {menu ? (
          <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-label="Course content">
            <button type="button" aria-label="Close" className="absolute inset-0 bg-black/55" onClick={() => setMenu(false)} />
            <div className="absolute inset-y-0 left-0 w-[min(22rem,88vw)] overflow-y-auto bg-[var(--bg-solid)] p-4 shadow-2xl">
              <div className="mb-4 flex items-center justify-between">
                <p className="font-semibold text-[var(--fg)]">{c.title}</p>
                <button type="button" aria-label="Close" onClick={() => setMenu(false)} className="grid size-9 place-items-center rounded-md hover:bg-[var(--surface-2)]"><X className="size-4" /></button>
              </div>
              {Curriculum}
            </div>
          </div>
        ) : null}

        <main className="min-w-0 flex-1 px-4 pb-24 pt-8 sm:px-8">
          <article className="mx-auto max-w-3xl">
            <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[var(--accent)]">
              {group ? group.title : "Lesson"} · Lesson {idx + 1} of {lessons.length}
            </p>
            <h1 className="mt-2 text-3xl font-semibold tracking-tight text-[var(--fg)] sm:text-[2.2rem] sm:leading-tight">{lesson.title}</h1>
            <p className="mt-2 flex items-center gap-3 text-sm text-[var(--fg-muted)]">
              <span className="inline-flex items-center gap-1"><Clock className="size-4" aria-hidden />{lesson.duration_min} min</span>
              {isDone ? <span className="inline-flex items-center gap-1 text-[var(--success)]"><CheckCircle2 className="size-4" aria-hidden />Completed</span> : null}
            </p>

            {!signedIn && !auth?.loading ? (
              <div className="mt-6 flex flex-col gap-3 rounded-[var(--radius-os)] border border-[color-mix(in_srgb,var(--accent)_45%,transparent)] bg-[color-mix(in_srgb,var(--accent)_8%,transparent)] p-4 sm:flex-row sm:items-center sm:justify-between">
                <p className="text-sm text-[var(--fg)]">
                  <span className="font-semibold">Learning for free?</span>{" "}
                  <span className="text-[var(--fg-muted)]">Create a free account to save progress, take the quizzes and earn your certificate.</span>
                </p>
                <Link href={`/register?next=/courses/${slug}/learn/${ref}`} className="inline-flex h-9 shrink-0 items-center justify-center rounded-md bg-[var(--accent)] px-4 text-sm font-semibold text-[var(--accent-fg)]">
                  Create free account
                </Link>
              </div>
            ) : null}

            {lesson.objectives?.length ? (
              <div className="mt-6 rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-4">
                <p className="flex items-center gap-2 text-sm font-semibold text-[var(--fg)]"><Target className="size-4 text-[var(--accent)]" aria-hidden />{isExam ? "About this exam" : "In this lesson you will"}</p>
                <ul className="mt-2 space-y-1.5 text-sm text-[var(--fg-muted)]">
                  {lesson.objectives.map((o) => <li key={o} className="flex gap-2"><span className="mt-[0.55em] size-1.5 shrink-0 rounded-full bg-[var(--accent)]" aria-hidden />{o}</li>)}
                </ul>
              </div>
            ) : null}

            {lesson.video_url ? (
              <div className="mt-6 aspect-video overflow-hidden rounded-[var(--radius-os)] border border-[var(--border)] bg-black">
                <iframe src={lesson.video_url} title={lesson.title} className="size-full" allow="accelerometer; encrypted-media; picture-in-picture" allowFullScreen />
              </div>
            ) : null}

            <div className="mt-6">
              {legacyBody ? (
                lesson.body.split(/\n\s*\n/).map((para, i) => <p key={i} className="my-4 whitespace-pre-line leading-relaxed text-[var(--fg-muted)]"><Rich text={para} /></p>)
              ) : (
                <LessonBlocks blocks={lesson.blocks ?? []} media={media} />
              )}
            </div>

            {hasQuiz ? (
              <LessonQuiz
                key={lesson.id}
                slug={slug}
                lessonId={lesson.id}
                questions={lesson.quiz ?? []}
                exam={isExam}
                signedIn={signedIn}
                onPassed={() => undefined}
                loginHref={`/login?next=/courses/${slug}/learn/${ref}`}
              />
            ) : signedIn ? (
              <div className="mt-10">
                <button
                  type="button"
                  disabled={isDone || complete.isPending}
                  onClick={() => complete.mutate(lesson.id)}
                  className="inline-flex h-11 items-center gap-2 rounded-md bg-[var(--accent)] px-5 text-sm font-semibold text-[var(--accent-fg)] disabled:opacity-60"
                >
                  <CheckCircle2 className="size-4" aria-hidden /> {isDone ? "Completed" : "Mark lesson complete"}
                </button>
              </div>
            ) : null}

            <nav className="mt-12 grid gap-3 border-t border-[var(--border)] pt-6 sm:grid-cols-2" aria-label="Lesson navigation">
              {prev ? (
                <Link href={`/courses/${slug}/learn/${lessonRef(prev)}`} className="group rounded-[var(--radius-os)] border border-[var(--border)] p-4 hover:border-[var(--accent)]">
                  <span className="flex items-center gap-1 text-xs text-[var(--fg-muted)]"><ArrowLeft className="size-3.5" aria-hidden />Previous</span>
                  <span className="mt-1 block text-sm font-medium text-[var(--fg)] group-hover:text-[var(--accent)]">{prev.title}</span>
                </Link>
              ) : <span />}
              {next ? (
                <Link href={`/courses/${slug}/learn/${lessonRef(next)}`} className="group rounded-[var(--radius-os)] border border-[var(--border)] p-4 text-right hover:border-[var(--accent)]">
                  <span className="flex items-center justify-end gap-1 text-xs text-[var(--fg-muted)]">Next<ArrowRight className="size-3.5" aria-hidden /></span>
                  <span className="mt-1 block text-sm font-medium text-[var(--fg)] group-hover:text-[var(--accent)]">{next.title}</span>
                </Link>
              ) : (
                <Link href={`/courses/${slug}`} className="rounded-[var(--radius-os)] border border-[var(--border)] p-4 text-right hover:border-[var(--accent)]">
                  <span className="text-xs text-[var(--fg-muted)]">Finished</span>
                  <span className="mt-1 block text-sm font-medium text-[var(--fg)]">Back to the course</span>
                </Link>
              )}
            </nav>

            <NextSteps slug={slug} compact />
          </article>
        </main>
      </div>
    </div>
  );
}
