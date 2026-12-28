-- Public, verifiable course certificates (one per user per course).
CREATE TABLE IF NOT EXISTS public.course_certificates (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  code text NOT NULL UNIQUE,
  user_id uuid NOT NULL,
  course_id uuid NOT NULL REFERENCES public.courses (id) ON DELETE CASCADE,
  name text NOT NULL,
  issued_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (user_id, course_id)
);
ALTER TABLE public.course_certificates ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.course_certificates FROM anon, authenticated;
