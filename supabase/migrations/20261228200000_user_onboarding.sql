-- Customer goal and first-step markers for the activation checklist.
CREATE TABLE IF NOT EXISTS public.user_onboarding (
    user_id TEXT PRIMARY KEY,
    goal TEXT NOT NULL,
    prop_tool_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.user_onboarding ENABLE ROW LEVEL SECURITY;
