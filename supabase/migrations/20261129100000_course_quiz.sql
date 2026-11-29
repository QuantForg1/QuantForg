-- Optional per-lesson quiz. Answers stay server side and are never returned publicly.
ALTER TABLE public.course_lessons
  ADD COLUMN IF NOT EXISTS quiz jsonb NOT NULL DEFAULT '[]'::jsonb;
