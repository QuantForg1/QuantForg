-- Email delivery log for the unified email system (no bodies, no secrets).
CREATE TABLE IF NOT EXISTS public.email_messages (
    id TEXT PRIMARY KEY,
    template_key TEXT NOT NULL,
    category TEXT NOT NULL,
    to_email TEXT NOT NULL,
    user_id TEXT,
    subject TEXT NOT NULL,
    status TEXT NOT NULL,
    provider_id TEXT,
    error TEXT,
    idempotency_key TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS email_messages_created ON public.email_messages (created_at DESC);
CREATE INDEX IF NOT EXISTS email_messages_user ON public.email_messages (user_id, created_at DESC);
CREATE UNIQUE INDEX IF NOT EXISTS email_messages_idem
    ON public.email_messages (idempotency_key) WHERE idempotency_key IS NOT NULL
        AND status = 'sent';
ALTER TABLE public.email_messages ENABLE ROW LEVEL SECURITY;
