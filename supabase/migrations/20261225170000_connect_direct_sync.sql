-- Direct MT5 connection (login + password through a cloud MT5 provider).
-- QuantForg stores only the provider's account id, never the password.
ALTER TABLE public.connect_accounts ADD COLUMN IF NOT EXISTS provider_ref TEXT;
ALTER TABLE public.connect_accounts ADD COLUMN IF NOT EXISTS provider_region TEXT;
ALTER TABLE public.connect_accounts ADD COLUMN IF NOT EXISTS sync_status TEXT;
ALTER TABLE public.connect_accounts ADD COLUMN IF NOT EXISTS sync_error TEXT;
ALTER TABLE public.connect_accounts ADD COLUMN IF NOT EXISTS history_synced_until TIMESTAMPTZ;
CREATE INDEX IF NOT EXISTS connect_accounts_source ON public.connect_accounts (source);
