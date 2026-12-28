import { getRuntimeApiBaseUrl } from "@/lib/env";
import type { CourseDetail, CourseSummary } from "@/lib/courses/types";

/** Server-side reads for public course pages (SEO). */
export const SITE = process.env.NEXT_PUBLIC_APP_URL?.replace(/\/$/, "") || "https://www.quantforg.com";

/**
 * Fetch JSON with retries. Returns null only when the API answers 404 (the
 * thing really does not exist). Transient failures (5xx, network) are retried
 * and then thrown, so ISR keeps the last good page instead of caching a 404.
 */
async function get<T>(path: string, revalidate = 600, attempts = 3): Promise<T | null> {
  let lastError: unknown = null;
  for (let i = 0; i < attempts; i++) {
    try {
      const res = await fetch(`${getRuntimeApiBaseUrl()}${path}`, {
        headers: { Accept: "application/json" },
        next: { revalidate },
      });
      if (res.status === 404) return null;
      if (res.ok) return (await res.json()) as T;
      lastError = new Error(`API ${res.status} for ${path}`);
    } catch (err) {
      lastError = err;
    }
    if (i < attempts - 1) await new Promise((r) => setTimeout(r, 400 * (i + 1)));
  }
  throw lastError instanceof Error ? lastError : new Error(`API failed for ${path}`);
}

/** Like get(), but never throws: for optional extras such as metadata. */
async function soft<T>(fn: () => Promise<T | null>): Promise<T | null> {
  try {
    return await fn();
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

export { soft };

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
