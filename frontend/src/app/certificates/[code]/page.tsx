import { BadgeCheck, GraduationCap } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { CertificateCard } from "@/components/academy/certificate-card";
import { CertificateShare } from "@/components/academy/certificate-share";
import { SiteFooter } from "@/components/marketing/site-footer";
import { SiteHeader } from "@/components/marketing/site-header";
import { SITE, fetchCertificate } from "@/lib/courses/server";

export const revalidate = 3600;

type Params = { params: Promise<{ code: string }> };

export async function generateMetadata({ params }: Params): Promise<Metadata> {
  const { code } = await params;
  const c = await fetchCertificate(code);
  if (!c) return { title: "Certificate not found · QuantForg", robots: { index: false } };
  const title = `${c.name} completed ${c.course_title} · QuantForg Academy`;
  const description = `Verified QuantForg Academy certificate ${c.code}: ${c.name} completed all ${c.lesson_count} lessons of ${c.course_title}. Start the same free course.`;
  return {
    title,
    description,
    alternates: { canonical: `/certificates/${c.code}` },
    openGraph: { title, description, url: `/certificates/${c.code}`, siteName: "QuantForg" },
    twitter: { card: "summary_large_image", title, description },
    robots: { index: false, follow: true },
  };
}

export default async function PublicCertificatePage({ params }: Params) {
  const { code } = await params;
  const c = await fetchCertificate(code);
  if (!c) notFound();
  const url = `${SITE}/certificates/${c.code}`;
  const level = c.level ? c.level.charAt(0).toUpperCase() + c.level.slice(1) : null;
  return (
    <div className="flex min-h-screen flex-col bg-[var(--bg)] text-[var(--fg)]">
      <div className="print:hidden">
        <SiteHeader />
      </div>
      <main className="mx-auto w-full max-w-3xl flex-1 px-4 py-8 sm:px-6 sm:py-12">
        <p className="mb-4 flex items-center justify-center gap-2 text-sm font-medium text-[var(--success)] print:hidden">
          <BadgeCheck className="size-4" aria-hidden /> Verified certificate issued by QuantForg Academy
        </p>
        <CertificateCard c={{ name: c.name, courseTitle: c.course_title, lessonCount: c.lesson_count, issuedAt: c.issued_at, code: c.code, level }} />
        <div className="mt-6">
          <CertificateShare code={c.code} courseTitle={c.course_title} issuedAt={c.issued_at} url={url} />
        </div>
        <section className="mt-10 rounded-[var(--radius-os)] border border-[var(--border)] bg-[color-mix(in_srgb,var(--accent)_8%,transparent)] p-6 text-center print:hidden">
          <GraduationCap className="mx-auto size-6 text-[var(--accent)]" aria-hidden />
          <h2 className="mt-2 text-lg font-semibold">Earn this certificate yourself</h2>
          <p className="mx-auto mt-1 max-w-md text-sm text-[var(--fg-muted)]">
            {c.course_title} is free: lessons with diagrams, worked examples, quizzes and a final exam.
          </p>
          <div className="mt-4 flex flex-wrap justify-center gap-2">
            <Link href={`/courses/${c.course_slug}`} className="inline-flex h-10 items-center rounded-md bg-[var(--accent)] px-4 text-sm font-semibold text-[var(--accent-fg)]">
              Start the free course
            </Link>
            <Link href="/courses" className="inline-flex h-10 items-center rounded-md border border-[var(--border)] px-4 text-sm font-medium">
              See all courses
            </Link>
          </div>
        </section>
      </main>
      <div className="print:hidden">
        <SiteFooter />
      </div>
    </div>
  );
}
