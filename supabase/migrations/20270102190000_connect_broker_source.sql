-- Accounts connected on the Broker page are read for the journal too
-- (source 'broker'). When the reader last tried an account decides its turn.
ALTER TABLE public.connect_accounts ADD COLUMN IF NOT EXISTS last_try_at TIMESTAMPTZ;
