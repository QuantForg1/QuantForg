"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Award, CheckCircle2, RotateCcw, XCircle } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { apiFetch } from "@/lib/api/client";
import type { QuizQuestion } from "@/lib/courses/types";
import { cn } from "@/lib/utils";

type Review = { correct: boolean; explain?: string; answer?: number };
type Result = {
  passed: boolean;
  correct: number;
  total: number;
  pass_mark?: number;
  review?: Review[];
  completed_lesson_ids: string[];
  percent: number;
};

export function LessonQuiz({
  slug,
  lessonId,
  questions,
  exam,
  signedIn,
  onPassed,
  loginHref,
}: {
  slug: string;
  lessonId: string;
  questions: QuizQuestion[];
  exam: boolean;
  signedIn: boolean;
  onPassed: () => void;
  loginHref: string;
}) {
  const qc = useQueryClient();
  const [picked, setPicked] = useState<number[]>(() => questions.map(() => -1));
  const [result, setResult] = useState<Result | null>(null);
  const submit = useMutation({
    mutationFn: () => apiFetch<Result>(`/courses/${slug}/lessons/${lessonId}/quiz`, { method: "POST", body: { answers: picked } }),
    onSuccess: (data) => {
      setResult(data);
      qc.setQueryData(["course-progress", slug], { completed_lesson_ids: data.completed_lesson_ids, percent: data.percent });
      if (data.passed) onPassed();
      if (typeof window !== "undefined") document.getElementById("quiz-result")?.scrollIntoView({ behavior: "smooth", block: "center" });
    },
  });
  const answered = picked.filter((x) => x >= 0).length;
  const locked = Boolean(result);

  return (
    <section className="mt-12 rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-4 sm:p-6" aria-labelledby="quiz-title">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[var(--accent)]">{exam ? "Final exam" : "Knowledge check"}</p>
          <h2 id="quiz-title" className="mt-1 text-xl font-semibold text-[var(--fg)]">{exam ? "Answer all questions" : "Check what you learned"}</h2>
        </div>
        <p className="text-xs text-[var(--fg-muted)]">{questions.length} questions · pass mark {exam ? 80 : 70}%</p>
      </div>
      <ol className="mt-5 space-y-6">
        {questions.map((q, i) => {
          const rev = result?.review?.[i];
          return (
            <li key={i}>
              <p className="font-medium text-[var(--fg)]"><span className="mr-1.5 text-[var(--fg-subtle)]">{i + 1}.</span>{q.q}</p>
              <div role="radiogroup" aria-label={`Question ${i + 1}`} className="mt-2.5 grid gap-2">
                {q.options.map((opt, j) => {
                  const chosen = picked[i] === j;
                  const isAnswer = rev?.answer === j;
                  return (
                    <button
                      key={j}
                      type="button"
                      role="radio"
                      aria-checked={chosen}
                      disabled={locked}
                      onClick={() => setPicked((p) => p.map((v, k) => (k === i ? j : v)))}
                      className={cn(
                        "flex min-h-11 items-center gap-3 rounded-md border px-3 py-2 text-left text-sm transition-colors",
                        chosen ? "border-[var(--accent)] bg-[var(--accent)]/10 text-[var(--fg)]" : "border-[var(--border)] text-[var(--fg-muted)] hover:border-[var(--fg-subtle)]",
                        rev && chosen && !rev.correct && "border-[var(--danger)] bg-[var(--danger)]/10",
                        rev && chosen && rev.correct && "border-[var(--success)] bg-[var(--success)]/10",
                        isAnswer && !chosen && "border-[var(--success)]",
                      )}
                    >
                      <span className={cn("grid size-5 shrink-0 place-items-center rounded-full border text-[10px] font-bold", chosen ? "border-[var(--accent)] bg-[var(--accent)] text-[var(--accent-fg)]" : "border-[var(--border)]")}>
                        {String.fromCharCode(65 + j)}
                      </span>
                      <span className="flex-1">{opt}</span>
                      {rev && chosen ? rev.correct ? <CheckCircle2 className="size-4 text-[var(--success)]" aria-label="Correct" /> : <XCircle className="size-4 text-[var(--danger)]" aria-label="Incorrect" /> : null}
                    </button>
                  );
                })}
              </div>
              {rev?.explain ? (
                <p className={cn("mt-2 rounded-md px-3 py-2 text-sm", rev.correct ? "bg-[var(--success)]/10 text-[var(--fg)]" : "bg-[var(--surface-2)] text-[var(--fg-muted)]")}>{rev.explain}</p>
              ) : rev && !rev.correct ? (
                <p className="mt-2 text-xs text-[var(--fg-muted)]">Not quite. Review this part of the lesson and try again.</p>
              ) : null}
            </li>
          );
        })}
      </ol>

      <div id="quiz-result" className="mt-6">
        {!signedIn ? (
          <p className="rounded-md border border-[var(--border)] p-3 text-sm text-[var(--fg-muted)]">
            <Link href={loginHref.replace("/login", "/register")} className="font-medium text-[var(--accent)]">Create a free account</Link> or{" "}<Link href={loginHref} className="font-medium text-[var(--accent)]">sign in</Link> to submit your answers, save progress and earn the certificate.
          </p>
        ) : result ? (
          <div className={cn("rounded-[var(--radius-os)] border p-4", result.passed ? "border-[var(--success)] bg-[var(--success)]/10" : "border-[var(--warning)] bg-[var(--warning)]/10")}>
            <p className="flex items-center gap-2 font-semibold text-[var(--fg)]">
              {result.passed ? <Award className="size-5 text-[var(--success)]" aria-hidden /> : <RotateCcw className="size-5 text-[var(--warning)]" aria-hidden />}
              {result.correct} of {result.total} correct · {result.passed ? (exam ? "Passed. Your certificate is ready." : "Passed. Lesson complete.") : `You need ${result.pass_mark ?? (exam ? 80 : 70)}% to pass.`}
            </p>
            {!result.passed ? (
              <button type="button" onClick={() => { setResult(null); setPicked(questions.map(() => -1)); }} className="mt-3 inline-flex h-10 items-center gap-2 rounded-md bg-[var(--accent)] px-4 text-sm font-semibold text-[var(--accent-fg)]">
                <RotateCcw className="size-4" aria-hidden /> Try again
              </button>
            ) : exam ? (
              <Link href={`/courses/${slug}/certificate`} className="mt-3 inline-flex h-10 items-center gap-2 rounded-md bg-[var(--accent)] px-4 text-sm font-semibold text-[var(--accent-fg)]">
                <Award className="size-4" aria-hidden /> View certificate
              </Link>
            ) : null}
          </div>
        ) : (
          <button
            type="button"
            disabled={answered < questions.length || submit.isPending}
            onClick={() => submit.mutate()}
            className="h-11 w-full rounded-md bg-[var(--accent)] text-sm font-semibold text-[var(--accent-fg)] disabled:opacity-40 sm:w-auto sm:px-8"
          >
            {submit.isPending ? "Checking…" : answered < questions.length ? `Answer all questions (${answered}/${questions.length})` : "Submit answers"}
          </button>
        )}
        {submit.isError ? <p className="mt-2 text-sm text-[var(--danger)]">Couldn&apos;t submit. Check your connection and try again.</p> : null}
      </div>
    </section>
  );
}
