"use client";

import { AlertTriangle, BookOpen, Calculator, CheckCircle2, ChevronDown, Info, Lightbulb, Star, XCircle } from "lucide-react";
import { Fragment, useState, type ReactNode } from "react";
import { IllustrativeChart } from "@/components/academy/charts";
import { Diagram } from "@/components/academy/diagrams";
import { avatarSrc } from "@/components/profile/user-avatar";
import type { Block, CourseMedia } from "@/lib/courses/types";
import { cn } from "@/lib/utils";

/** **bold** and `code` inside lesson text. */
export function Rich({ text }: { text: string }) {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return (
    <>
      {parts.map((part, i) =>
        part.startsWith("**") && part.endsWith("**") ? (
          <strong key={i} className="font-semibold text-[var(--fg)]">{part.slice(2, -2)}</strong>
        ) : part.startsWith("`") && part.endsWith("`") ? (
          <code key={i} className="rounded bg-[var(--surface-2)] px-1 py-0.5 text-[0.9em]">{part.slice(1, -1)}</code>
        ) : (
          <Fragment key={i}>{part}</Fragment>
        ),
      )}
    </>
  );
}

const str = (v: unknown) => (typeof v === "string" ? v : "");
const list = (v: unknown) => (Array.isArray(v) ? v : []);

const TONES: Record<string, { icon: typeof Info; color: string; label: string }> = {
  key: { icon: Star, color: "var(--accent)", label: "Key idea" },
  tip: { icon: Lightbulb, color: "var(--success)", label: "Tip" },
  warning: { icon: AlertTriangle, color: "var(--warning)", label: "Warning" },
  pro: { icon: BookOpen, color: "#a78bfa", label: "Professional insight" },
  example: { icon: Calculator, color: "var(--accent)", label: "Example" },
};

function Figure({ children, caption, kind }: { children: ReactNode; caption: string; kind: string }) {
  return (
    <figure className="my-6 overflow-hidden rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)]">
      <div className="p-3 sm:p-5">{children}</div>
      <figcaption className="flex items-start gap-2 border-t border-[var(--border)] px-4 py-2.5 text-xs leading-relaxed text-[var(--fg-muted)]">
        <span className="shrink-0 rounded bg-[var(--surface-2)] px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-[var(--fg-subtle)]">{kind}</span>
        <span>{caption}</span>
      </figcaption>
    </figure>
  );
}

function Exercise({ block, n }: { block: Block; n: number }) {
  const [open, setOpen] = useState(false);
  const [hint, setHint] = useState(false);
  return (
    <div className="my-5 rounded-[var(--radius-os)] border border-[var(--accent)]/35 bg-[var(--accent)]/5 p-4">
      <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[var(--accent)]">Practice {n}</p>
      <p className="mt-1.5 text-[15px] leading-relaxed text-[var(--fg)]"><Rich text={str(block.prompt)} /></p>
      <div className="mt-3 flex flex-wrap gap-2">
        <button type="button" onClick={() => setOpen((v) => !v)} className="inline-flex h-9 items-center gap-1.5 rounded-md bg-[var(--accent)] px-3 text-xs font-semibold text-[var(--accent-fg)]">
          {open ? "Hide answer" : "Show worked answer"}
          <ChevronDown className={cn("size-3.5 transition-transform", open && "rotate-180")} aria-hidden />
        </button>
        {str(block.hint) && !open ? (
          <button type="button" onClick={() => setHint(true)} className="h-9 rounded-md border border-[var(--border)] px-3 text-xs">Hint</button>
        ) : null}
      </div>
      {hint && !open ? <p className="mt-2 text-sm text-[var(--fg-muted)]">{str(block.hint)}</p> : null}
      {open ? <p className="mt-3 rounded-md bg-[var(--bg-elevated)] p-3 text-sm leading-relaxed text-[var(--fg)]"><Rich text={str(block.answer)} /></p> : null}
    </div>
  );
}

export function LessonBlocks({ blocks, media }: { blocks: Block[]; media: CourseMedia[] }) {
  const practiceNo = new Map<number, number>();
  blocks.forEach((b, i) => {
    if (b.type === "exercise") practiceNo.set(i, practiceNo.size + 1);
  });
  return (
    <div className="text-[15.5px] leading-[1.75] text-[var(--fg-muted)]">
      {blocks.map((b, i) => {
        switch (b.type) {
          case "heading":
            return <h2 key={i} className="mb-3 mt-9 text-xl font-semibold tracking-tight text-[var(--fg)]">{str(b.text)}</h2>;
          case "paragraph":
            return <p key={i} className="my-4"><Rich text={str(b.text)} /></p>;
          case "list":
          case "steps": {
            const Tag = b.type === "steps" ? "ol" : "ul";
            return (
              <div key={i} className="my-5">
                {str(b.title) ? <p className="mb-2 font-semibold text-[var(--fg)]">{str(b.title)}</p> : null}
                <Tag className={cn("space-y-2", b.type === "steps" ? "" : "pl-1")}>
                  {list(b.items).map((item, j) => (
                    <li key={j} className="flex gap-3">
                      {b.type === "steps" ? (
                        <span className="mt-0.5 grid size-6 shrink-0 place-items-center rounded-full bg-[var(--accent)]/15 text-xs font-bold text-[var(--accent)]">{j + 1}</span>
                      ) : (
                        <span className="mt-[0.7em] size-1.5 shrink-0 rounded-full bg-[var(--accent)]" aria-hidden />
                      )}
                      <span><Rich text={str(item)} /></span>
                    </li>
                  ))}
                </Tag>
              </div>
            );
          }
          case "callout": {
            const t = TONES[str(b.tone)] ?? TONES.key;
            return (
              <aside key={i} className="my-6 rounded-[var(--radius-os)] border-l-4 bg-[var(--bg-elevated)] p-4" style={{ borderColor: t.color }}>
                <p className="flex items-center gap-2 text-sm font-semibold" style={{ color: t.color }}>
                  <t.icon className="size-4" aria-hidden /> {str(b.title) || t.label}
                </p>
                <p className="mt-1.5 text-[15px] text-[var(--fg)]"><Rich text={str(b.text)} /></p>
              </aside>
            );
          }
          case "diagram":
            return (
              <Figure key={i} caption={str(b.caption)} kind="Diagram">
                <Diagram name={str(b.name)} props={(b.props as Record<string, unknown>) ?? {}} />
                <span className="sr-only">{str(b.alt)}</span>
              </Figure>
            );
          case "chart":
            return (
              <Figure key={i} caption={str(b.caption)} kind="Chart">
                <IllustrativeChart preset={str(b.preset)} />
                <span className="sr-only">{str(b.alt)}</span>
              </Figure>
            );
          case "photo": {
            const up = media.find((x) => x.slot === str(b.slot));
            const m = up ?? (str(b.src) ? { src: str(b.src), alt: str(b.alt), caption: str(b.caption), credit: str(b.credit) } : null);
            if (!m) return null;
            return (
              <figure key={i} className="my-6 overflow-hidden rounded-[var(--radius-os)] border border-[var(--border)]">
                {/* eslint-disable-next-line @next/next/no-img-element -- owner-uploaded photo served by our API */}
                <img src={avatarSrc(m.src) ?? m.src} alt={m.alt} className="aspect-[16/9] w-full object-cover" loading="lazy" />
                {m.caption || m.credit ? (
                  <figcaption className="px-4 py-2.5 text-xs text-[var(--fg-muted)]">
                    {m.caption}
                    {m.credit ? <span className="text-[var(--fg-subtle)]">{m.caption ? " · " : ""}Photo: {m.credit}</span> : null}
                  </figcaption>
                ) : null}
              </figure>
            );
          }
          case "table":
            return (
              <figure key={i} className="my-6">
                <div className="overflow-x-auto rounded-[var(--radius-os)] border border-[var(--border)]">
                  <table className={cn("w-full text-left text-sm", list(b.headers).length > 2 && "min-w-[480px]")}>
                    <thead className="bg-[var(--surface-2)] text-[var(--fg)]">
                      <tr>{list(b.headers).map((hd, j) => <th key={j} className="px-3 py-2.5 font-semibold">{str(hd)}</th>)}</tr>
                    </thead>
                    <tbody>
                      {list(b.rows).map((row, j) => (
                        <tr key={j} className="border-t border-[var(--border)]">
                          {list(row).map((cell, k) => (
                            <td key={k} className={cn("px-3 py-2.5 align-top", k === 0 && "font-medium text-[var(--fg)]")}><Rich text={str(cell)} /></td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                {str(b.caption) ? <figcaption className="mt-2 text-xs text-[var(--fg-subtle)]">{str(b.caption)}</figcaption> : null}
              </figure>
            );
          case "example":
            return (
              <div key={i} className="my-6 overflow-hidden rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)]">
                <p className="flex items-center gap-2 border-b border-[var(--border)] bg-[var(--surface-2)] px-4 py-2.5 text-sm font-semibold text-[var(--fg)]">
                  <Calculator className="size-4 text-[var(--accent)]" aria-hidden /> Worked example: {str(b.title)}
                </p>
                <div className="space-y-3 p-4 text-sm">
                  <div>
                    <p className="text-[11px] font-semibold uppercase tracking-wide text-[var(--fg-subtle)]">Given</p>
                    <ul className="mt-1 space-y-1">{list(b.given).map((g, j) => <li key={j}><Rich text={str(g)} /></li>)}</ul>
                  </div>
                  <div>
                    <p className="text-[11px] font-semibold uppercase tracking-wide text-[var(--fg-subtle)]">Steps</p>
                    <ol className="mt-1 space-y-1.5">
                      {list(b.steps).map((s, j) => (
                        <li key={j} className="flex gap-2"><span className="font-mono text-xs text-[var(--accent)]">{j + 1}.</span><span className="font-mono text-[13px] text-[var(--fg)]"><Rich text={str(s)} /></span></li>
                      ))}
                    </ol>
                  </div>
                  <p className="rounded-md bg-[var(--accent)]/10 px-3 py-2 font-semibold text-[var(--fg)]"><Rich text={str(b.result)} /></p>
                </div>
              </div>
            );
          case "exercise":
            return <Exercise key={i} block={b} n={practiceNo.get(i) ?? 1} />;
          case "terms":
            return (
              <dl key={i} className="my-6 grid gap-px overflow-hidden rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--border)] sm:grid-cols-2">
                {list(b.items).map((it, j) => {
                  const t = it as Record<string, unknown>;
                  return (
                    <div key={j} className="bg-[var(--bg-elevated)] p-3">
                      <dt className="text-sm font-semibold text-[var(--fg)]">{str(t.term)}</dt>
                      <dd className="mt-0.5 text-sm">{str(t.definition)}</dd>
                    </div>
                  );
                })}
              </dl>
            );
          case "mistakes":
            return (
              <div key={i} className="my-6">
                <p className="mb-2 font-semibold text-[var(--fg)]">Common mistakes</p>
                <ul className="space-y-2">
                  {list(b.items).map((it, j) => {
                    const t = it as Record<string, unknown>;
                    return (
                      <li key={j} className="rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-3 text-sm">
                        <p className="flex gap-2 text-[var(--fg)]"><XCircle className="mt-0.5 size-4 shrink-0 text-[var(--danger)]" aria-hidden />{str(t.mistake)}</p>
                        <p className="mt-1.5 flex gap-2"><CheckCircle2 className="mt-0.5 size-4 shrink-0 text-[var(--success)]" aria-hidden />{str(t.fix)}</p>
                      </li>
                    );
                  })}
                </ul>
              </div>
            );
          case "takeaways":
            return (
              <div key={i} className="my-8 rounded-[var(--radius-os)] border border-[var(--accent)]/40 bg-[var(--accent)]/5 p-5">
                <p className="text-sm font-semibold text-[var(--accent)]">Key takeaways</p>
                <ul className="mt-2 space-y-1.5 text-[15px] text-[var(--fg)]">
                  {list(b.items).map((it, j) => (
                    <li key={j} className="flex gap-2"><CheckCircle2 className="mt-1 size-4 shrink-0 text-[var(--accent)]" aria-hidden /><Rich text={str(it)} /></li>
                  ))}
                </ul>
              </div>
            );
          case "sources":
            return (
              <div key={i} className="my-6 text-sm">
                <p className="mb-1.5 font-semibold text-[var(--fg)]">Further reading</p>
                <ul className="space-y-1">
                  {list(b.items).map((it, j) => {
                    const t = it as Record<string, unknown>;
                    return (
                      <li key={j}>
                        <a href={str(t.url)} target="_blank" rel="noopener noreferrer" className="text-[var(--accent)] hover:underline">{str(t.title)}</a>
                      </li>
                    );
                  })}
                </ul>
              </div>
            );
          default:
            return null;
        }
      })}
    </div>
  );
}
