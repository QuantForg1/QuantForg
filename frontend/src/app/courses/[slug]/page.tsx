import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { CourseLanding } from "@/components/academy/course-landing";
import { JsonLd } from "@/components/academy/json-ld";
import { LEVEL_SCHEMA, SITE, clip, fetchCourse } from "@/lib/courses/server";
import { lessonRef } from "@/lib/courses/types";

export const revalidate = 600;

type Params = { params: Promise<{ slug: string }> };

export async function generateMetadata({ params }: Params): Promise<Metadata> {
  const { slug } = await params;
  const data = await fetchCourse(slug);
  if (!data) return { title: "Course not found · QuantForg Academy", robots: { index: false } };
  const c = data.course;
  const long = `${c.title}: Free Course with Certificate`;
  const title = long.length <= 60 ? long : `${c.title} | Free Course`.length <= 60 ? `${c.title} | Free Course` : c.title;
  const description = clip(c.subtitle ? `${c.subtitle}. ${c.summary}` : c.summary);
  return {
    title: { absolute: title },
    description,
    alternates: { canonical: `/courses/${c.slug}` },
    openGraph: { type: "website", title: c.title, description, url: `/courses/${c.slug}`, siteName: "QuantForg" },
    twitter: { card: "summary_large_image", title: c.title, description },
    robots: { index: true, follow: true },
  };
}

export default async function CoursePage({ params }: Params) {
  const { slug } = await params;
  const data = await fetchCourse(slug);
  if (!data) notFound();
  const c = data.course;
  const url = `${SITE}/courses/${c.slug}`;
  const lessons = data.lessons.filter((l) => l.kind !== "exam");
  const course = {
    "@context": "https://schema.org",
    "@type": "Course",
    "@id": `${url}#course`,
    name: c.title,
    description: clip(c.summary, 300),
    url,
    inLanguage: "en",
    isAccessibleForFree: true,
    educationalLevel: LEVEL_SCHEMA[c.level] ?? c.level,
    provider: { "@type": "Organization", name: "QuantForg", sameAs: SITE },
    teaches: c.outcomes ?? [],
    coursePrerequisites: c.prerequisites ?? [],
    timeRequired: `PT${Math.max(1, Math.round(c.total_minutes))}M`,
    educationalCredentialAwarded: "QuantForg Academy certificate of completion",
    hasPart: lessons.map((l) => ({
      "@type": "LearningResource",
      name: l.title,
      url: `${url}/learn/${lessonRef(l)}`,
      timeRequired: `PT${l.duration_min}M`,
    })),
  };
  const crumbs = {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: [
      { "@type": "ListItem", position: 1, name: "Academy", item: `${SITE}/courses` },
      { "@type": "ListItem", position: 2, name: c.title, item: url },
    ],
  };
  return (
    <>
      <JsonLd data={course} />
      <JsonLd data={crumbs} />
      <CourseLanding initial={data} />
    </>
  );
}
