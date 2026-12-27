"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Camera, CheckCircle2, ImagePlus, Trash2 } from "lucide-react";
import { useRef, useState } from "react";
import { avatarSrc } from "@/components/profile/user-avatar";
import { apiFetch } from "@/lib/api/client";
import { getRuntimeApiBaseUrl } from "@/lib/env";
import { getAccessToken } from "@/lib/auth/session";

type Slot = {
  lesson_id: string | null;
  lesson_title: string;
  slot: string;
  brief: string;
  media: { id: string; src: string; alt: string; caption: string; credit: string } | null;
};

/** Owner uploads real, licensed photos into the slots lessons ask for. */
export function PhotoSlots({ courseId }: { courseId: string }) {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["photo-slots", courseId], queryFn: () => apiFetch<{ slots: Slot[] }>(`/courses/studio/${courseId}/photo-slots`) });
  const slots = q.data?.slots ?? [];
  const filled = slots.filter((s) => s.media).length;
  return (
    <section className="space-y-3 rounded-xl border border-[var(--border)] p-5">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h3 className="flex items-center gap-2 text-sm font-semibold"><Camera className="size-4 text-[var(--accent)]" aria-hidden />Real photos</h3>
          <p className="mt-1 max-w-xl text-xs text-[var(--fg-muted)]">
            Upload photos you have the right to use (your own, bought stock, or free-licence sites such as Unsplash or Pexels). Each slot shows what the lesson needs. Empty slots stay hidden from learners.
          </p>
        </div>
        <span className="text-xs text-[var(--fg-muted)]">{filled} of {slots.length} filled</span>
      </div>
      <ul className="divide-y divide-[var(--border)] rounded-lg border border-[var(--border)]">
        {slots.map((s) => <SlotRow key={`${s.lesson_id}-${s.slot}`} courseId={courseId} s={s} onDone={() => { void qc.invalidateQueries({ queryKey: ["photo-slots", courseId] }); void qc.invalidateQueries({ queryKey: ["course"] }); }} />)}
      </ul>
    </section>
  );
}

function SlotRow({ courseId, s, onDone }: { courseId: string; s: Slot; onDone: () => void }) {
  const input = useRef<HTMLInputElement>(null);
  const [alt, setAlt] = useState(s.media?.alt ?? "");
  const [caption, setCaption] = useState(s.media?.caption ?? "");
  const [credit, setCredit] = useState(s.media?.credit ?? "");
  const [err, setErr] = useState("");
  const upload = useMutation({
    mutationFn: async (file: File) => {
      if (file.size > 3 * 1024 * 1024) throw new Error("Photos must be 3 MB or smaller.");
      if (!alt.trim()) throw new Error("Describe the photo first (alt text).");
      const fd = new FormData();
      fd.append("file", file);
      fd.append("slot", s.slot);
      if (s.lesson_id) fd.append("lesson_id", s.lesson_id);
      fd.append("alt", alt.trim());
      fd.append("caption", caption.trim());
      fd.append("credit", credit.trim());
      const token = getAccessToken();
      const res = await fetch(`${getRuntimeApiBaseUrl()}/courses/studio/${courseId}/media`, { method: "POST", body: fd, headers: token ? { Authorization: `Bearer ${token}` } : undefined });
      if (!res.ok) {
        const j = (await res.json().catch(() => ({}))) as { error?: { message?: string }; detail?: string };
        throw new Error(j.error?.message || j.detail || "Upload failed.");
      }
    },
    onSuccess: () => { setErr(""); onDone(); },
    onError: (e: Error) => setErr(e.message),
  });
  const remove = useMutation({ mutationFn: () => apiFetch(`/courses/studio/media/${s.media?.id}`, { method: "DELETE" }), onSuccess: onDone });
  const field = "h-9 w-full rounded-md border border-[var(--border)] bg-transparent px-2.5 text-xs";
  return (
    <li className="grid gap-3 p-3 sm:grid-cols-[8rem_1fr]">
      <div className="relative aspect-[16/10] overflow-hidden rounded-md border border-dashed border-[var(--border)] bg-[var(--surface-2)]">
        {s.media ? (
          // eslint-disable-next-line @next/next/no-img-element -- owner preview
          <img src={avatarSrc(s.media.src) ?? s.media.src} alt={s.media.alt} className="absolute inset-0 size-full object-cover" />
        ) : (
          <ImagePlus className="absolute inset-0 m-auto size-6 text-[var(--fg-subtle)]" aria-hidden />
        )}
      </div>
      <div className="min-w-0 space-y-2">
        <p className="text-xs font-semibold text-[var(--fg)]">
          {s.lesson_title} <span className="font-normal text-[var(--fg-subtle)]">· {s.slot}</span>
          {s.media ? <CheckCircle2 className="ml-1 inline size-3.5 text-[var(--success)]" aria-label="Uploaded" /> : null}
        </p>
        <p className="text-xs text-[var(--fg-muted)]">{s.brief}</p>
        <div className="grid gap-2 sm:grid-cols-3">
          <input value={alt} onChange={(e) => setAlt(e.target.value)} placeholder="Alt text (required)" className={field} maxLength={300} />
          <input value={caption} onChange={(e) => setCaption(e.target.value)} placeholder="Caption" className={field} maxLength={300} />
          <input value={credit} onChange={(e) => setCredit(e.target.value)} placeholder="Credit, e.g. Jane Doe / Unsplash" className={field} maxLength={200} />
        </div>
        <div className="flex items-center gap-2">
          <input ref={input} type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={(e) => { const f = e.target.files?.[0]; if (f) upload.mutate(f); e.target.value = ""; }} />
          <button type="button" onClick={() => input.current?.click()} disabled={upload.isPending} className="h-8 rounded-md bg-[var(--accent)] px-3 text-xs font-semibold text-[var(--accent-fg)] disabled:opacity-50">
            {upload.isPending ? "Uploading…" : s.media ? "Replace photo" : "Upload photo"}
          </button>
          {s.media ? (
            <button type="button" onClick={() => remove.mutate()} className="inline-flex h-8 items-center gap-1 rounded-md border border-[var(--border)] px-3 text-xs"><Trash2 className="size-3.5" aria-hidden />Remove</button>
          ) : null}
          {err ? <span className="text-xs text-[var(--danger)]">{err}</span> : null}
        </div>
      </div>
    </li>
  );
}
