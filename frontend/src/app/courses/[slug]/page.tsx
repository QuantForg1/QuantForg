"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { SiteFooter } from "@/components/marketing/site-footer";
import { SiteHeader } from "@/components/marketing/site-header";
import { apiFetch } from "@/lib/api/client";
import { CourseDetail, LEVEL_LABEL, formatMinutes } from "@/lib/courses/types";
import { useAuthOptional } from "@/providers/auth-provider";

type Progress = { completed_lesson_ids: string[]; percent: number };
type QuizResult = Progress & { passed: boolean; correct: number; total: number };

export default function CoursePage() {
  const { slug } = useParams<{ slug: string }>();
  const auth = useAuthOptional();
  const signedIn = Boolean(auth?.isAuthenticated);
  const client = useQueryClient();
  const [active, setActive] = useState(0);

  const course = useQuery({
    queryKey: ["course", slug],
    queryFn: () => apiFetch<CourseDetail>(`/courses/${slug}`, { auth: false }),
  });
  const progress = useQuery({
    queryKey: ["course-progress", slug],
    enabled: signedIn,
    queryFn: () => apiFetch<Progress>(`/courses/${slug}/progress`),
  });
  const complete = useMutation({
    mutationFn: (lessonId: string) =>
      apiFetch<Progress>(`/courses/${slug}/lessons/${lessonId}/complete`, { method: "POST" }),
    onSuccess: (data) => client.setQueryData(["course-progress", slug], data),
  });

  const [picked, setPicked] = useState<Record<string, number[]>>({});
  const [quizResult, setQuizResult] = useState<Record<string, QuizResult>>({});
  const quiz = useMutation({
    mutationFn: (v: { lessonId: string; answers: number[] }) =>
      apiFetch<QuizResult>(`/courses/${slug}/lessons/${v.lessonId}/quiz`, {
        method: "POST",
        body: { answers: v.answers },
      }),
    onSuccess: (data, v) => {
      setQuizResult((r) => ({ ...r, [v.lessonId]: data }));
      client.setQueryData(["course-progress", slug], {
        completed_lesson_ids: data.completed_lesson_ids,
        percent: data.percent,
      });
    },
  });

  const lessons = course.data?.lessons ?? [];
  const done = new Set(progress.data?.completed_lesson_ids ?? []);

  useEffect(() => {
    if (!lessons.length || !progress.data) return;
    const firstOpen = lessons.findIndex((l) => !done.has(l.id));
    setActive(firstOpen === -1 ? 0 : firstOpen);
    // jump to the first unfinished lesson once, when progress first loads
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [course.data?.course.id, progress.isSuccess]);

  const lesson = lessons[active];

  if (course.isLoading) {
    return (
      <Shell>
        <p className="text-sm text-[var(--fg-muted)]">Loading course…</p>
      </Shell>
    );
  }
  if (course.isError || !course.data) {
    return (
      <Shell>
        <p className="text-sm text-[var(--fg-muted)]">This course was not found.</p>
        <Link href="/courses" className="mt-4 inline-block text-sm text-[var(--accent)]">
          Back to all courses
        </Link>
      </Shell>
    );
  }
  const c = course.data.course;

  return (
    <Shell>
      <Link href="/courses" className="text-sm text-[var(--fg-muted)] hover:text-[var(--fg)]">
        ← All courses
      </Link>
      <p className="mt-4 text-xs uppercase tracking-wide text-[var(--accent)]">{LEVEL_LABEL[c.level]}</p>
      <h1 className="mt-2 text-3xl font-semibold tracking-tight">{c.title}</h1>
      {c.summary ? <p className="mt-3 max-w-2xl text-[var(--fg-muted)]">{c.summary}</p> : null}
      <p className="mt-3 text-xs text-[var(--fg-muted)]">
        {c.lesson_count} lessons · {formatMinutes(c.total_minutes)} · Free
        {signedIn && progress.data ? ` · ${progress.data.percent}% complete` : ""}
      </p>
      {signedIn && progress.data?.percent === 100 ? (
        <p className="mt-3">
          <Link
            href={`/courses/${c.slug}/certificate`}
            className="inline-block rounded-lg bg-[var(--accent)] px-4 py-2 text-sm font-medium text-black"
          >
            Get your certificate
          </Link>
        </p>
      ) : null}
      {!signedIn ? (
        <p className="mt-4 rounded-lg border border-[var(--border)] p-3 text-sm text-[var(--fg-muted)]">
          <Link href={`/login?next=/courses/${c.slug}`} className="text-[var(--accent)]">
            Sign in
          </Link>{" "}
          or{" "}
          <Link href="/register" className="text-[var(--accent)]">
            create a free account
          </Link>{" "}
          to save your progress.
        </p>
      ) : null}

      <div className="mt-8 grid gap-6 lg:grid-cols-[18rem_1fr]">
        <nav aria-label="Lessons">
          <ol className="space-y-1">
            {lessons.map((l, i) => (
              <li key={l.id}>
                <button
                  type="button"
                  onClick={() => setActive(i)}
                  aria-current={i === active ? "step" : undefined}
                  className={`flex w-full items-start gap-2 rounded-lg px-3 py-2 text-left text-sm ${
                    i === active
                      ? "bg-[var(--surface-2)] text-[var(--fg)]"
                      : "text-[var(--fg-muted)] hover:bg-[var(--surface-2)]"
                  }`}
                >
                  <span aria-hidden className="mt-0.5 w-4 shrink-0">
                    {done.has(l.id) ? "✓" : i + 1}
                  </span>
                  <span>
                    {l.title}
                    <span className="block text-xs opacity-70">{l.duration_min} min</span>
                  </span>
                </button>
              </li>
            ))}
          </ol>
        </nav>

        {lesson ? (
          <article className="min-w-0 rounded-xl border border-[var(--border)] bg-[var(--surface-2)] p-6">
            <h2 className="text-xl font-semibold">{lesson.title}</h2>
            {lesson.video_url ? (
              <a
                href={lesson.video_url}
                target="_blank"
                rel="noopener noreferrer"
                className="mt-4 inline-block rounded-lg border border-[var(--border)] px-3 py-2 text-sm text-[var(--accent)]"
              >
                Watch the video ↗
              </a>
            ) : null}
            <div className="mt-4 space-y-4 text-sm leading-relaxed">
              {lesson.body
                .split(/\n{2,}/)
                .filter(Boolean)
                .map((p, i) => (
                  <p key={i} className="whitespace-pre-line">
                    {p}
                  </p>
                ))}
              {!lesson.body && !lesson.video_url ? (
                <p className="text-[var(--fg-muted)]">This lesson has no content yet.</p>
              ) : null}
            </div>
            {lesson.quiz && lesson.quiz.length > 0 ? (
              <div className="mt-6 space-y-5 border-t border-[var(--border)] pt-5">
                <h3 className="text-sm font-semibold">Check your understanding</h3>
                {lesson.quiz.map((q, qi) => (
                  <fieldset key={qi} className="space-y-2">
                    <legend className="text-sm font-medium">
                      {qi + 1}. {q.q}
                    </legend>
                    {q.options.map((opt, oi) => (
                      <label key={oi} className="flex cursor-pointer items-start gap-2 text-sm">
                        <input
                          type="radio"
                          name={`${lesson.id}-${qi}`}
                          checked={picked[lesson.id]?.[qi] === oi}
                          onChange={() =>
                            setPicked((p) => {
                              const next = [...(p[lesson.id] ?? [])];
                              next[qi] = oi;
                              return { ...p, [lesson.id]: next };
                            })
                          }
                          className="mt-1"
                        />
                        <span>{opt}</span>
                      </label>
                    ))}
                  </fieldset>
                ))}
                {signedIn ? (
                  <div className="flex flex-wrap items-center gap-3">
                    <button
                      type="button"
                      disabled={
                        quiz.isPending ||
                        (picked[lesson.id] ?? []).filter((v) => v !== undefined).length < lesson.quiz.length
                      }
                      onClick={() =>
                        quiz.mutate({ lessonId: lesson.id, answers: lesson.quiz!.map((_, i) => picked[lesson.id]?.[i] ?? -1) })
                      }
                      className="rounded-lg bg-[var(--accent)] px-4 py-2 text-sm font-medium text-black disabled:opacity-60"
                    >
                      Submit answers
                    </button>
                    {quizResult[lesson.id] ? (
                      <span className="text-sm" role="status">
                        {quizResult[lesson.id].passed
                          ? `Passed: ${quizResult[lesson.id].correct}/${quizResult[lesson.id].total} correct. Lesson complete.`
                          : `${quizResult[lesson.id].correct}/${quizResult[lesson.id].total} correct. You need 70% to pass. Review the lesson and try again.`}
                      </span>
                    ) : null}
                    {quiz.isError ? <span className="text-sm">Could not submit. Try again.</span> : null}
                  </div>
                ) : (
                  <p className="text-sm text-[var(--fg-muted)]">Sign in to take the quiz and save your progress.</p>
                )}
                {done.has(lesson.id) && active < lessons.length - 1 ? (
                  <button type="button" onClick={() => setActive((i) => i + 1)} className="rounded-lg border border-[var(--border)] px-4 py-2 text-sm">
                    Next lesson
                  </button>
                ) : null}
              </div>
            ) : null}
            <div className="mt-6 flex flex-wrap items-center gap-3">
              {signedIn && !(lesson.quiz && lesson.quiz.length > 0) ? (
                <button
                  type="button"
                  disabled={complete.isPending}
                  onClick={() =>
                    complete.mutate(lesson.id, {
                      onSuccess: () => setActive((i) => Math.min(i + 1, lessons.length - 1)),
                    })
                  }
                  className="rounded-lg bg-[var(--accent)] px-4 py-2 text-sm font-medium text-black disabled:opacity-60"
                >
                  {done.has(lesson.id) ? "Next lesson" : "Complete and continue"}
                </button>
              ) : null}
              {complete.isError ? (
                <span className="text-sm text-[var(--danger,#ef4444)]">Could not save progress. Try again.</span>
              ) : null}
            </div>
          </article>
        ) : null}
      </div>
    </Shell>
  );
}

function Shell({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen overflow-x-hidden bg-[var(--bg)] text-[var(--fg)]">
      <SiteHeader active="courses" />
      <main id="main-content" className="mx-auto max-w-5xl px-4 py-12 sm:px-6" tabIndex={-1}>
        {children}
      </main>
      <SiteFooter />
    </div>
  );
}
