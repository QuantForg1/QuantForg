-- The "Get started" card greets a person once, right after they join. Kept on
-- the server so it does not come back on another phone or browser.
CREATE TABLE IF NOT EXISTS public.user_welcome_seen (
    user_id text PRIMARY KEY,
    seen_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE public.user_welcome_seen ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.user_welcome_seen FROM anon, authenticated;
-- Everyone who already has an account has met it.
INSERT INTO public.user_welcome_seen (user_id)
SELECT id::text FROM public.users
ON CONFLICT (user_id) DO NOTHING;
