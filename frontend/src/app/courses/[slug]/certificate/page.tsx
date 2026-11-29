"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";
import { apiFetch } from "@/lib/api/client";
import { useAuthOptional } from "@/providers/auth-provider";

type Cert = { name: string; course_title: string; lesson_count: number; completed_at: string };

export default function CertificatePage() {
  const { slug } = useParams<{ slug: string }>();
  const auth = useAuthOptional();
  const signedIn = Boolean(auth?.isAuthenticated);
  const cert = useQuery({
    queryKey: ["course-certificate", slug],
    enabled: signedIn,
    retry: false,
    queryFn: () => apiFetch<Cert>(`/courses/${slug}/certificate`),
  });

  if (!signedIn) {
    return (
      <Message>
        <Link href={`/login?next=/courses/${slug}/certificate`} className="text-[var(--accent)]">
          Sign in
        </Link>{" "}
        to see your certificate.
      </Message>
    );
  }
  if (cert.isLoading) return <Message>Loading…</Message>;
  if (cert.isError || !cert.data) {
    return (
      <Message>
        Finish every lesson in the course to get the certificate.{" "}
        <Link href={`/courses/${slug}`} className="text-[var(--accent)]">
          Back to the course
        </Link>
      </Message>
    );
  }
  const c = cert.data;
  const date = c.completed_at ? new Date(c.completed_at).toLocaleDateString("en-GB", { dateStyle: "long" }) : "";

  return (
    <div className="min-h-screen bg-[var(--bg)] px-4 py-10 text-[var(--fg)] print:bg-white print:text-black">
      <div className="mx-auto max-w-3xl rounded-2xl border-2 border-[var(--accent)] bg-[var(--surface-2)] p-10 text-center print:border-black print:bg-white">
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[var(--accent)] print:text-black">
          QuantForg
        </p>
        <h1 className="mt-4 text-3xl font-semibold">Certificate of completion</h1>
        <p className="mt-8 text-sm text-[var(--fg-muted)] print:text-black">This certifies that</p>
        <p className="mt-2 text-3xl font-semibold">{c.name}</p>
        <p className="mt-6 text-sm text-[var(--fg-muted)] print:text-black">completed all {c.lesson_count} lessons of</p>
        <p className="mt-2 text-xl font-medium">{c.course_title}</p>
        {date ? <p className="mt-8 text-sm">{date}</p> : null}
        <p className="mt-8 text-xs text-[var(--fg-muted)] print:text-black">
          Issued for completing the course lessons and quizzes. It is not a trading qualification or financial advice.
        </p>
      </div>
      <div className="mx-auto mt-6 flex max-w-3xl justify-center gap-3 print:hidden">
        <button type="button" onClick={() => window.print()} className="rounded-lg bg-[var(--accent)] px-4 py-2 text-sm font-medium text-black">
          Print or save as PDF
        </button>
        <Link href={`/courses/${slug}`} className="rounded-lg border border-[var(--border)] px-4 py-2 text-sm">
          Back to the course
        </Link>
      </div>
    </div>
  );
}

function Message({ children }: { children: React.ReactNode }) {
  return <div className="min-h-screen bg-[var(--bg)] p-10 text-center text-sm text-[var(--fg)]">{children}</div>;
}
