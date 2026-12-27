"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { PhotoSlots } from "@/components/academy/photo-slots";
import { useState } from "react";
import { PageHeader } from "@/components/layout/page-header";
import { ApiError, apiFetch } from "@/lib/api/client";
import { CourseDetail, CourseSummary, Lesson } from "@/lib/courses/types";

const field =
  "w-full rounded-lg border border-[var(--border)] bg-[var(--surface-2)] px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-[var(--ring)]";
const btn = "rounded-lg border border-[var(--border)] px-3 py-2 text-sm hover:bg-[var(--surface-2)] disabled:opacity-50";

function errText(e: unknown): string {
  if (e instanceof ApiError) return e.message;
  return e instanceof Error ? e.message : "Something went wrong";
}

export default function CourseStudioPage() {
  const client = useQueryClient();
  const [selected, setSelected] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const list = useQuery({
    queryKey: ["studio-courses"],
    queryFn: () => apiFetch<{ courses: CourseSummary[] }>("/courses/studio/all"),
  });
  const refresh = () => {
    void client.invalidateQueries({ queryKey: ["studio-courses"] });
    void client.invalidateQueries({ queryKey: ["studio-course"] });
  };
  const run = useMutation({
    mutationFn: (fn: () => Promise<unknown>) => fn(),
    onSuccess: () => {
      setMessage(null);
      refresh();
    },
    onError: (e) => setMessage(errText(e)),
  });

  const [title, setTitle] = useState("");
  const [summary, setSummary] = useState("");
  const [level, setLevel] = useState("beginner");

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow="Admin"
        title="Course Studio"
        description="Write free courses for the public Courses page. A course goes live only after you publish it, and it needs at least one lesson."
      />
      {message ? (
        <p role="alert" className="rounded-lg border border-[var(--border)] p-3 text-sm">
          {message}
        </p>
      ) : null}

      <section className="rounded-xl border border-[var(--border)] p-5">
        <h2 className="text-sm font-semibold">New course</h2>
        <div className="mt-3 grid gap-3 sm:grid-cols-2">
          <input className={field} placeholder="Title" value={title} onChange={(e) => setTitle(e.target.value)} />
          <select className={field} value={level} onChange={(e) => setLevel(e.target.value)}>
            <option value="beginner">Beginner</option>
            <option value="intermediate">Intermediate</option>
            <option value="advanced">Advanced</option>
          </select>
          <textarea
            className={`${field} sm:col-span-2`}
            rows={2}
            maxLength={600}
            placeholder="Short summary (what the learner will understand)"
            value={summary}
            onChange={(e) => setSummary(e.target.value)}
          />
        </div>
        <button
          type="button"
          className={`${btn} mt-3`}
          disabled={title.trim().length < 3 || run.isPending}
          onClick={() =>
            run.mutate(async () => {
              const r = await apiFetch<{ id: string }>("/courses/studio", {
                method: "POST",
                body: { title, summary, level },
              });
              setTitle("");
              setSummary("");
              setSelected(r.id);
            })
          }
        >
          Create draft
        </button>
      </section>

      <section className="grid gap-6 lg:grid-cols-[20rem_1fr]">
        <div>
          <h2 className="text-sm font-semibold">All courses</h2>
          {list.isLoading ? (
            <p className="mt-3 text-sm text-[var(--fg-muted)]">Loading…</p>
          ) : list.isError ? (
            <p className="mt-3 text-sm text-[var(--fg-muted)]">
              Courses are not available yet. Apply the courses migration, then reload.
            </p>
          ) : (list.data?.courses.length ?? 0) === 0 ? (
            <p className="mt-3 text-sm text-[var(--fg-muted)]">No courses yet. Create the first one above.</p>
          ) : (
            <ul className="mt-3 space-y-2">
              {list.data?.courses.map((c) => (
                <li key={c.id}>
                  <button
                    type="button"
                    onClick={() => setSelected(c.id)}
                    className={`w-full rounded-lg border px-3 py-2 text-left text-sm ${
                      selected === c.id ? "border-[var(--accent)]" : "border-[var(--border)]"
                    }`}
                  >
                    {c.title}
                    <span className="block text-xs text-[var(--fg-muted)]">
                      {c.status} · {c.lesson_count} lessons
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
        {selected ? (
          <Editor key={selected} id={selected} run={(fn) => run.mutate(fn)} onGone={() => setSelected(null)} />
        ) : (
          <p className="text-sm text-[var(--fg-muted)]">Select a course to edit its lessons.</p>
        )}
      </section>
    </div>
  );
}

function Editor({ id, run, onGone }: { id: string; run: (fn: () => Promise<unknown>) => void; onGone: () => void }) {
  const detail = useQuery({
    queryKey: ["studio-course", id],
    queryFn: () => apiFetch<CourseDetail>(`/courses/studio/${id}`),
  });
  const [lt, setLt] = useState("");
  const [lb, setLb] = useState("");
  const [lv, setLv] = useState("");
  const [ld, setLd] = useState(5);
  const [lq, setLq] = useState("");

  if (!detail.data) return <p className="text-sm text-[var(--fg-muted)]">Loading…</p>;
  const { course, lessons } = detail.data;

  return (
    <div className="space-y-5">
    <PhotoSlots courseId={id} />
    <div className="space-y-5 rounded-xl border border-[var(--border)] p-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold">{course.title}</h2>
          <p className="text-xs text-[var(--fg-muted)]">
            {course.status === "published" ? `Live at /courses/${course.slug}` : "Draft, not visible to the public"}
          </p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            className={btn}
            onClick={() =>
              run(() =>
                apiFetch(`/courses/studio/${id}`, {
                  method: "PATCH",
                  body: { status: course.status === "published" ? "draft" : "published" },
                }),
              )
            }
          >
            {course.status === "published" ? "Unpublish" : "Publish"}
          </button>
          <button
            type="button"
            className={btn}
            onClick={() => {
              if (!window.confirm("Delete this course and all its lessons and progress?")) return;
              run(async () => {
                await apiFetch(`/courses/studio/${id}`, { method: "DELETE" });
                onGone();
              });
            }}
          >
            Delete
          </button>
        </div>
      </div>

      <ol className="space-y-2">
        {lessons.map((l: Lesson, i) => (
          <li key={l.id} className="flex items-center justify-between gap-3 rounded-lg border border-[var(--border)] px-3 py-2 text-sm">
            <span>
              {i + 1}. {l.title}{" "}
              <span className="text-xs text-[var(--fg-muted)]">
                · {l.duration_min} min{l.quiz && l.quiz.length ? ` · quiz ${l.quiz.length}q` : ""}
              </span>
            </span>
            <span className="flex gap-2">
              <button
                type="button"
                className={btn}
                disabled={i === 0}
                onClick={() =>
                  run(async () => {
                    const prev = lessons[i - 1];
                    await apiFetch(`/courses/studio/lessons/${l.id}`, { method: "PATCH", body: { position: prev.position } });
                    await apiFetch(`/courses/studio/lessons/${prev.id}`, { method: "PATCH", body: { position: l.position } });
                  })
                }
                aria-label="Move up"
              >
                ↑
              </button>
              <button
                type="button"
                className={btn}
                onClick={() => {
                  if (window.confirm("Delete this lesson?"))
                    run(() => apiFetch(`/courses/studio/lessons/${l.id}`, { method: "DELETE" }));
                }}
              >
                Delete
              </button>
            </span>
          </li>
        ))}
        {lessons.length === 0 ? <li className="text-sm text-[var(--fg-muted)]">No lessons yet.</li> : null}
      </ol>

      <div className="space-y-3 border-t border-[var(--border)] pt-4">
        <h3 className="text-sm font-semibold">Add lesson</h3>
        <input className={field} placeholder="Lesson title" value={lt} onChange={(e) => setLt(e.target.value)} />
        <textarea
          className={field}
          rows={8}
          maxLength={20000}
          placeholder="Lesson text. Leave a blank line between paragraphs."
          value={lb}
          onChange={(e) => setLb(e.target.value)}
        />
        <textarea
          className={field}
          rows={5}
          maxLength={6000}
          placeholder={"Quiz (optional). One question per block, blank line between blocks.\nFirst line = question, next lines = options, start the correct option with *\n\nWhat does XAUUSD track?\n*Gold priced in US dollars\nSilver priced in euros"}
          value={lq}
          onChange={(e) => setLq(e.target.value)}
        />
        <div className="grid gap-3 sm:grid-cols-2">
          <input className={field} placeholder="Video link (https://…, optional)" value={lv} onChange={(e) => setLv(e.target.value)} />
          <input
            className={field}
            type="number"
            min={1}
            max={600}
            value={ld}
            onChange={(e) => setLd(Number(e.target.value) || 5)}
            aria-label="Minutes"
          />
        </div>
        <button
          type="button"
          className={btn}
          disabled={lt.trim().length < 2}
          onClick={() =>
            run(async () => {
              await apiFetch(`/courses/studio/${id}/lessons`, {
                method: "POST",
                body: { title: lt, body: lb, video_url: lv || null, duration_min: ld, quiz: lq },
              });
              setLt("");
              setLb("");
              setLv("");
              setLd(5);
              setLq("");
            })
          }
        >
          Add lesson
        </button>
      </div>
    </div>
    </div>
  );
}
