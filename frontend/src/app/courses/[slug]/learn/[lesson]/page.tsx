import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { JsonLd } from "@/components/academy/json-ld";
import { LessonPlayer } from "@/components/academy/lesson-player";
import { SITE, clip, fetchCourse } from "@/lib/courses/server";
import { type CourseDetail, lessonRef } from "@/lib/courses/types";

export const revalidate = 600;

type Params = { params: Promise<{ slug: string; lesson: string }> };

function find(data: CourseDetail, ref: string) {
  return data.lessons.find((l) => lessonRef(l) === ref || l.id === ref) ?? null;
}

function describe(data: CourseDetail, ref: string): string {
  const l = find(data, ref);
  if (!l) return data.course.summary;
  const para = (l.blocks ?? []).find((b) => b.type === "paragraph" && typeof b.text === "string");
  if (para) return String(para.text);
  if (l.objectives?.length) return `In this lesson: ${l.objectives.join(" ")}`;
  return data.course.summary;
}

export async function generateMetadata({ params }: Params): Promise<Metadata> {
  const { slug, lesson } = await params;
  const data = await fetchCourse(slug);
  const l = data ? find(data, lesson) : null;
  if (!data || !l) return { title: "Lesson not found · QuantForg Academy", robots: { index: false } };
  const canonical = `/courses/${data.course.slug}/learn/${lessonRef(l)}`;
  const description = clip(describe(data, lesson));
  const options = [`${l.title} | ${data.course.title}`, `${l.title} | QuantForg Academy`, l.title];
  const title = options.find((t) => t.length <= 60) ?? l.title;
  return {
    title: { absolute: title },
    description,
    alternates: { canonical },
    openGraph: { type: "article", title: l.title, description, url: canonical, siteName: "QuantForg" },
    twitter: { card: "summary_large_image", title: l.title, description },
    robots: { index: l.kind !== "exam", follow: true },
  };
}

export default async function LessonPage({ params }: Params) {
  const { slug, lesson } = await params;
  const data = await fetchCourse(slug);
  const l = data ? find(data, lesson) : null;
  if (!data || !l) notFound();
  const courseUrl = `${SITE}/courses/${data.course.slug}`;
  const url = `${courseUrl}/learn/${lessonRef(l)}`;
  const resource = {
    "@context": "https://schema.org",
    "@type": "LearningResource",
    name: l.title,
    description: clip(describe(data, lesson), 300),
    url,
    inLanguage: "en",
    isAccessibleForFree: true,
    learningResourceType: l.kind === "exam" ? "Assessment" : "Lesson",
    timeRequired: `PT${l.duration_min}M`,
    teaches: l.objectives ?? [],
    isPartOf: { "@type": "Course", "@id": `${courseUrl}#course`, name: data.course.title, url: courseUrl },
    provider: { "@type": "Organization", name: "QuantForg", sameAs: SITE },
  };
  const crumbs = {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: [
      { "@type": "ListItem", position: 1, name: "Academy", item: `${SITE}/courses` },
      { "@type": "ListItem", position: 2, name: data.course.title, item: courseUrl },
      { "@type": "ListItem", position: 3, name: l.title, item: url },
    ],
  };
  return (
    <>
      <JsonLd data={resource} />
      <JsonLd data={crumbs} />
      <LessonPlayer initial={data} />
    </>
  );
}
