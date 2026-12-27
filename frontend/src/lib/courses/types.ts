export type Level = "beginner" | "intermediate" | "advanced" | "professional";

export type CourseSummary = {
  id: string;
  slug: string;
  title: string;
  summary: string;
  level: Level;
  cover_url: string | null;
  status: "draft" | "published";
  updated_at: string;
  lesson_count: number;
  total_minutes: number;
  subtitle?: string;
  path?: string;
  position?: number;
  hours?: number | null;
  audience?: string;
  outcomes?: string[];
  prerequisites?: string[];
  theme?: string;
  module_count?: number;
  cover_media?: string | null;
};

export type QuizQuestion = { q: string; options: string[] };

export type Block = { type: string; [key: string]: unknown };

export type Lesson = {
  id: string;
  position: number;
  title: string;
  body: string;
  video_url: string | null;
  duration_min: number;
  quiz?: QuizQuestion[];
  module_id?: string | null;
  key?: string | null;
  kind?: "lesson" | "exam";
  blocks?: Block[];
  objectives?: string[];
};

export type CourseModule = { id: string; key: string; position: number; title: string; summary: string };

export type CourseMedia = {
  id: string;
  lesson_id: string | null;
  slot: string;
  alt: string;
  caption: string;
  credit: string;
  src: string;
};

export type CourseDetail = {
  course: CourseSummary;
  lessons: Lesson[];
  modules?: CourseModule[];
  media?: CourseMedia[];
};

export const LEVEL_LABEL: Record<Level, string> = {
  beginner: "Beginner",
  intermediate: "Intermediate",
  advanced: "Advanced",
  professional: "Professional",
};

export function formatMinutes(total: number): string {
  if (total < 60) return `${total} min`;
  const h = Math.floor(total / 60);
  const m = total % 60;
  return m ? `${h} h ${m} min` : `${h} h`;
}

/** Stable address of a lesson: its key for built-in courses, else its id. */
export function lessonRef(l: Pick<Lesson, "id" | "key">): string {
  return l.key || l.id;
}
