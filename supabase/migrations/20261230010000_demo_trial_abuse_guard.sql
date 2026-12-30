-- One free demo trial per customer, per demo MT5 account, and at most two per
-- network in 30 days (client address stored only as a keyed hash).
ALTER TABLE public.demo_trials ADD COLUMN IF NOT EXISTS ip_hash TEXT;
ALTER TABLE public.demo_trials ADD COLUMN IF NOT EXISTS account_key TEXT;
CREATE INDEX IF NOT EXISTS demo_trials_ip_hash ON public.demo_trials (ip_hash);
CREATE TABLE IF NOT EXISTS public.demo_trial_accounts (
    account_key TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    claimed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.demo_trial_accounts ENABLE ROW LEVEL SECURITY;
