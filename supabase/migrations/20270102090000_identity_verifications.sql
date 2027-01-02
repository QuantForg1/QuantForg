-- Identity verification (Didit). Keeps only the result: no name, photo,
-- document number or date of birth. Those stay with the verification provider.
CREATE TABLE IF NOT EXISTS public.identity_verifications (
    session_id uuid PRIMARY KEY,
    user_id uuid NOT NULL REFERENCES public.users (id) ON DELETE CASCADE,
    status text NOT NULL DEFAULT 'not_started' CHECK (status IN (
        'not_started', 'in_progress', 'in_review', 'approved', 'declined',
        'expired')),
    -- True only for the provider's live environment; a sandbox pass is no proof.
    live boolean NOT NULL DEFAULT false,
    country text NOT NULL DEFAULT '',
    document_type text NOT NULL DEFAULT '',
    reasons text[] NOT NULL DEFAULT '{}',
    consent_at timestamptz NOT NULL DEFAULT now(),
    created_at timestamptz NOT NULL DEFAULT now(),
    checked_at timestamptz,
    decided_at timestamptz
);
CREATE INDEX IF NOT EXISTS identity_verifications_user_idx
    ON public.identity_verifications (user_id, created_at DESC);
ALTER TABLE public.identity_verifications ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.identity_verifications FROM anon, authenticated;
