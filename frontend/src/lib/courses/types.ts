export type CourseSummary = {
  id: string;
  slug: string;
  title: string;
  summary: string;
  level: "beginner" | "intermediate" | "advanced";
  cover_url: string | null;
  status: "draft" | "published";
  updated_at: string;
  lesson_count: number;
  total_minutes: number;
};

export type Lesson = {
  id: string;
  position: number;
  title: string;
  body: string;
  video_url: string | null;
  duration_min: number;
  quiz?: { q: string; options: string[] }[];
};

export type CourseDetail = { course: CourseSummary; lessons: Lesson[] };

export const LEVEL_LABEL: Record<CourseSummary["level"], string> = {
  beginner: "Beginner",
  intermediate: "Intermediate",
  advanced: "Advanced",
};

export function formatMinutes(total: number): string {
  if (total < 60) return `${total} min`;
  const h = Math.floor(total / 60);
  const m = total % 60;
  return m ? `${h} h ${m} min` : `${h} h`;
}
