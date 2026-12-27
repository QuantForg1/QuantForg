-- Academy v2: learning paths, modules, structured lesson content,
-- final exams and owner-uploaded lesson photos.
ALTER TABLE public.courses ADD COLUMN IF NOT EXISTS subtitle text NOT NULL DEFAULT '';
ALTER TABLE public.courses ADD COLUMN IF NOT EXISTS path text NOT NULL DEFAULT 'foundation';
ALTER TABLE public.courses ADD COLUMN IF NOT EXISTS position integer NOT NULL DEFAULT 100;
ALTER TABLE public.courses ADD COLUMN IF NOT EXISTS hours numeric(5,1);
ALTER TABLE public.courses ADD COLUMN IF NOT EXISTS audience text NOT NULL DEFAULT '';
ALTER TABLE public.courses ADD COLUMN IF NOT EXISTS outcomes jsonb NOT NULL DEFAULT '[]'::jsonb;
ALTER TABLE public.courses ADD COLUMN IF NOT EXISTS prerequisites jsonb NOT NULL DEFAULT '[]'::jsonb;
ALTER TABLE public.courses ADD COLUMN IF NOT EXISTS theme text NOT NULL DEFAULT 'teal';
ALTER TABLE public.courses ADD COLUMN IF NOT EXISTS builtin_version integer;
ALTER TABLE public.courses DROP CONSTRAINT IF EXISTS courses_level_check;
ALTER TABLE public.courses ADD CONSTRAINT courses_level_check
  CHECK (level IN ('beginner', 'intermediate', 'advanced', 'professional'));

CREATE TABLE IF NOT EXISTS public.course_modules (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  course_id uuid NOT NULL REFERENCES public.courses (id) ON DELETE CASCADE,
  mkey text NOT NULL,
  position integer NOT NULL DEFAULT 0,
  title text NOT NULL,
  summary text NOT NULL DEFAULT '',
  UNIQUE (course_id, mkey)
);
ALTER TABLE public.course_modules ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.course_modules FROM anon, authenticated;

ALTER TABLE public.course_lessons ADD COLUMN IF NOT EXISTS module_id uuid
  REFERENCES public.course_modules (id) ON DELETE SET NULL;
ALTER TABLE public.course_lessons ADD COLUMN IF NOT EXISTS lkey text;
ALTER TABLE public.course_lessons ADD COLUMN IF NOT EXISTS kind text NOT NULL DEFAULT 'lesson';
ALTER TABLE public.course_lessons ADD COLUMN IF NOT EXISTS blocks jsonb NOT NULL DEFAULT '[]'::jsonb;
ALTER TABLE public.course_lessons ADD COLUMN IF NOT EXISTS objectives jsonb NOT NULL DEFAULT '[]'::jsonb;
CREATE UNIQUE INDEX IF NOT EXISTS course_lessons_course_lkey_idx
  ON public.course_lessons (course_id, lkey) WHERE lkey IS NOT NULL;

CREATE TABLE IF NOT EXISTS public.course_media (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  lesson_id uuid REFERENCES public.course_lessons (id) ON DELETE CASCADE,
  course_id uuid REFERENCES public.courses (id) ON DELETE CASCADE,
  slot text NOT NULL,
  mime text NOT NULL,
  bytes bytea NOT NULL,
  alt text NOT NULL DEFAULT '',
  caption text NOT NULL DEFAULT '',
  credit text NOT NULL DEFAULT '',
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX IF NOT EXISTS course_media_slot_idx
  ON public.course_media (coalesce(lesson_id, course_id), slot);
ALTER TABLE public.course_media ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.course_media FROM anon, authenticated;
