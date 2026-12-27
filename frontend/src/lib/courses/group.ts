import type { CourseDetail, Lesson } from "@/lib/courses/types";

export type ModuleGroup = { id: string; title: string; summary: string; lessons: Lesson[] };

export function groupLessons(data: CourseDetail): ModuleGroup[] {
  const mods = data.modules ?? [];
  if (!mods.length) return [{ id: "all", title: "Lessons", summary: "", lessons: data.lessons }];
  const groups = mods.map((m) => ({ id: m.id, title: m.title, summary: m.summary, lessons: data.lessons.filter((l) => l.module_id === m.id) }));
  const loose = data.lessons.filter((l) => !l.module_id || !mods.some((m) => m.id === l.module_id));
  if (loose.length) groups.push({ id: "other", title: "More lessons", summary: "", lessons: loose });
  return groups.filter((g) => g.lessons.length);
}

