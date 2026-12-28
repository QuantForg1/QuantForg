import { Award, BadgeCheck } from "lucide-react";

export type CertificateView = {
  name: string;
  courseTitle: string;
  lessonCount: number;
  issuedAt: string;
  code?: string | null;
  level?: string | null;
};

export function formatIssued(iso: string): string {
  if (!iso) return "";
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? "" : d.toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
}

/** Printable certificate. Server-safe (no hooks). */
export function CertificateCard({ c }: { c: CertificateView }) {
  const date = formatIssued(c.issuedAt);
  return (
    <div className="relative overflow-hidden rounded-2xl border border-[color-mix(in_srgb,var(--accent)_55%,transparent)] bg-[radial-gradient(120%_90%_at_50%_0%,color-mix(in_srgb,var(--accent)_16%,transparent),transparent_60%),var(--surface-2)] px-6 py-10 text-center shadow-[0_30px_80px_-40px_rgba(0,0,0,0.7)] sm:px-12 sm:py-14 print:border-black print:bg-white print:text-black print:shadow-none">
      <div className="pointer-events-none absolute inset-3 rounded-xl border border-[color-mix(in_srgb,var(--accent)_25%,transparent)] print:border-black/30" aria-hidden />
      <div className="relative">
        <div className="mx-auto flex size-14 items-center justify-center rounded-full bg-[color-mix(in_srgb,var(--accent)_18%,transparent)] text-[var(--accent)] print:text-black">
          <Award className="size-7" aria-hidden />
        </div>
        <p className="mt-4 text-[11px] font-semibold uppercase tracking-[0.24em] text-[var(--accent)] print:text-black">QuantForg Academy</p>
        <h1 className="mt-3 text-2xl font-semibold tracking-tight text-[var(--fg)] sm:text-3xl print:text-black">Certificate of completion</h1>
        <p className="mt-8 text-sm text-[var(--fg-muted)] print:text-black">This certifies that</p>
        <p className="mt-2 break-words text-3xl font-semibold text-[var(--fg)] sm:text-4xl print:text-black">{c.name}</p>
        <p className="mt-6 text-sm text-[var(--fg-muted)] print:text-black">
          completed all {c.lessonCount} lessons{c.level ? ` of the ${c.level}-level course` : " of"}
        </p>
        <p className="mt-2 text-xl font-semibold text-[var(--fg)] sm:text-2xl print:text-black">{c.courseTitle}</p>
        <div className="mx-auto mt-8 grid max-w-md gap-3 text-xs text-[var(--fg-muted)] sm:grid-cols-2 print:text-black">
          {date ? (
            <div className="rounded-lg border border-[var(--border)] px-3 py-2">
              <span className="block text-[10px] uppercase tracking-wider">Issued</span>
              <span className="text-sm font-medium text-[var(--fg)] print:text-black">{date}</span>
            </div>
          ) : null}
          {c.code ? (
            <div className="rounded-lg border border-[var(--border)] px-3 py-2">
              <span className="block text-[10px] uppercase tracking-wider">Credential ID</span>
              <span className="font-mono text-sm font-medium text-[var(--fg)] print:text-black">{c.code}</span>
            </div>
          ) : null}
        </div>
        {c.code ? (
          <p className="mt-5 inline-flex items-center gap-1.5 text-xs text-[var(--success)] print:text-black">
            <BadgeCheck className="size-4" aria-hidden /> Verify at quantforg.com/certificates/{c.code}
          </p>
        ) : null}
        <p className="mx-auto mt-6 max-w-lg text-[11px] leading-relaxed text-[var(--fg-subtle)] print:text-black">
          Issued for completing the course lessons, quizzes and final exam. It is an education certificate, not a
          regulated trading qualification or financial advice.
        </p>
      </div>
    </div>
  );
}
