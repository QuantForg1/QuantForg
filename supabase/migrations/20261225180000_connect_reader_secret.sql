-- Free self-hosted MT5 reader: the investor password is kept encrypted
-- (AES-256-GCM, app secret) so QuantForg's own MT5 terminal can log in.
ALTER TABLE public.connect_accounts ADD COLUMN IF NOT EXISTS secret_enc TEXT;
