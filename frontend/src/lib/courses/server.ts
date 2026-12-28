import { getRuntimeApiBaseUrl } from "@/lib/env";
import type { CourseDetail, CourseSummary } from "@/lib/courses/types";

/** Server-side reads for public course pages (SEO). Never throws. */
export const SITE = process.env.NEXT_PUBLIC_APP_URL?.replace(/\/$/, "") || "https://www.quantforg.com";

async function get<T>(path: string, revalidate = 600): Promise<T | null> {
  try {
    const res = await fetch(`${getRuntimeApiBaseUrl()}${path}`, {
      headers: { Accept: "application/json" },
      next: { revalidate },
    });
    if (!res.ok) return null;
    return (await res.json()) as T;
  } catch {
    return null;
  }
}

export function fetchCourse(slug: string) {
  return get<CourseDetail>(`/courses/${encodeURIComponent(slug)}`);
}

export async function fetchCourses(): Promise<CourseSummary[]> {
  const data = await get<{ courses: CourseSummary[] }>("/courses");
  return data?.courses ?? [];
}

export type PublicCertificate = {
  code: string;
  name: string;
  issued_at: string;
  course_slug: string;
  course_title: string;
  level: string;
  hours: number | null;
  lesson_count: number;
};

export function fetchCertificate(code: string) {
  return get<PublicCertificate>(`/courses/certificates/${encodeURIComponent(code)}`, 3600);
}

/** Plain text from lesson rich text (**bold**, `code`). */
export function plain(text: string): string {
  return text.replace(/\*\*(.+?)\*\*/g, "$1").replace(/`(.+?)`/g, "$1").replace(/\s+/g, " ").trim();
}

export function clip(text: string, max = 155): string {
  const t = plain(text);
  if (t.length <= max) return t;
  const cut = t.slice(0, max - 1);
  return `${cut.slice(0, cut.lastIndexOf(" ")).replace(/[,;:.]$/, "")}…`;
}

export const LEVEL_SCHEMA: Record<string, string> = {
  beginner: "Beginner",
  intermediate: "Intermediate",
  advanced: "Advanced",
  professional: "Advanced",
};
