-- Courses foundation. Client roles cannot read or write these tables;
-- all access goes through the backend API.

CREATE TABLE IF NOT EXISTS public.courses (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  slug text NOT NULL UNIQUE,
  title text NOT NULL,
  summary text NOT NULL DEFAULT '',
  level text NOT NULL DEFAULT 'beginner',
  cover_url text,
  status text NOT NULL DEFAULT 'draft',
  created_by uuid REFERENCES public.users (id) ON DELETE SET NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT courses_title_check CHECK (char_length(title) BETWEEN 3 AND 140),
  CONSTRAINT courses_summary_check CHECK (char_length(summary) <= 600),
  CONSTRAINT courses_level_check CHECK (level IN ('beginner', 'intermediate', 'advanced')),
  CONSTRAINT courses_status_check CHECK (status IN ('draft', 'published'))
);

CREATE TABLE IF NOT EXISTS public.course_lessons (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  course_id uuid NOT NULL REFERENCES public.courses (id) ON DELETE CASCADE,
  position integer NOT NULL DEFAULT 0,
  title text NOT NULL,
  body text NOT NULL DEFAULT '',
  video_url text,
  duration_min integer NOT NULL DEFAULT 5,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT course_lessons_title_check CHECK (char_length(title) BETWEEN 2 AND 160),
  CONSTRAINT course_lessons_body_check CHECK (char_length(body) <= 20000),
  CONSTRAINT course_lessons_duration_check CHECK (duration_min BETWEEN 1 AND 600)
);

CREATE INDEX IF NOT EXISTS course_lessons_course_idx
  ON public.course_lessons (course_id, position);

CREATE TABLE IF NOT EXISTS public.course_progress (
  user_id uuid NOT NULL REFERENCES public.users (id) ON DELETE CASCADE,
  lesson_id uuid NOT NULL REFERENCES public.course_lessons (id) ON DELETE CASCADE,
  course_id uuid NOT NULL REFERENCES public.courses (id) ON DELETE CASCADE,
  completed_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, lesson_id)
);

CREATE INDEX IF NOT EXISTS course_progress_user_course_idx
  ON public.course_progress (user_id, course_id);

ALTER TABLE public.courses ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.course_lessons ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.course_progress ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON public.courses FROM anon, authenticated;
REVOKE ALL ON public.course_lessons FROM anon, authenticated;
REVOKE ALL ON public.course_progress FROM anon, authenticated;
