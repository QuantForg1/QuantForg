"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";
import { CertificateCard } from "@/components/academy/certificate-card";
import { CertificateShare } from "@/components/academy/certificate-share";
import { apiFetch } from "@/lib/api/client";
import { useAuthOptional } from "@/providers/auth-provider";

type Cert = {
  name: string;
  course_title: string;
  lesson_count: number;
  completed_at: string;
  code?: string;
  issued_at?: string;
  level?: string;
};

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
  const issued = c.issued_at || c.completed_at;
  const level = c.level ? c.level.charAt(0).toUpperCase() + c.level.slice(1) : null;
  const url = c.code && typeof window !== "undefined" ? `${window.location.origin}/certificates/${c.code}` : "";

  return (
    <div className="min-h-screen bg-[var(--bg)] px-4 py-10 text-[var(--fg)] print:bg-white print:p-0 print:text-black">
      <div className="mx-auto max-w-3xl">
        <p className="mb-4 text-center text-sm text-[var(--fg-muted)] print:hidden">Congratulations, you finished the course.</p>
        <CertificateCard c={{ name: c.name, courseTitle: c.course_title, lessonCount: c.lesson_count, issuedAt: issued, code: c.code, level }} />
        <div className="mt-6 space-y-3">
          {c.code && url ? <CertificateShare code={c.code} courseTitle={c.course_title} issuedAt={issued} url={url} /> : null}
          <div className="flex flex-wrap justify-center gap-3 text-sm print:hidden">
            {c.code ? (
              <Link href={`/certificates/${c.code}`} className="text-[var(--accent)]">
                Open your public verification page
              </Link>
            ) : null}
            <Link href={`/courses/${slug}`} className="text-[var(--fg-muted)] hover:text-[var(--fg)]">
              Back to the course
            </Link>
            <Link href="/courses" className="text-[var(--fg-muted)] hover:text-[var(--fg)]">
              Choose your next course
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}

function Message({ children }: { children: React.ReactNode }) {
  return <div className="min-h-screen bg-[var(--bg)] p-10 text-center text-sm text-[var(--fg)]">{children}</div>;
}
