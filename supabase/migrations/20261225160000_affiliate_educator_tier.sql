-- Educator partners: the owner can give an affiliate a personal commission
-- rate and the "educator" tier. NULL rate = the platform default.
ALTER TABLE public.affiliate_accounts
    ADD COLUMN IF NOT EXISTS tier TEXT NOT NULL DEFAULT 'affiliate',
    ADD COLUMN IF NOT EXISTS custom_rate_pct NUMERIC;
DO $$ BEGIN
    ALTER TABLE public.affiliate_accounts
        ADD CONSTRAINT affiliate_accounts_tier_check CHECK (tier IN ('affiliate', 'educator'));
EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN
    ALTER TABLE public.affiliate_accounts
        ADD CONSTRAINT affiliate_accounts_rate_check
        CHECK (custom_rate_pct IS NULL OR (custom_rate_pct >= 0 AND custom_rate_pct <= 60));
EXCEPTION WHEN duplicate_object THEN NULL; END $$;
