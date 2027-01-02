-- MT5 demo accounts opened from QuantForg. A row exists only for a request we
-- sent; login and server are what the broker's MT5 server answered.
CREATE TABLE IF NOT EXISTS public.demo_trading_accounts (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.users (id) ON DELETE CASCADE,
    status text NOT NULL DEFAULT 'opening' CHECK (status IN (
        'opening', 'open', 'failed')),
    company text NOT NULL,
    server text NOT NULL,
    balance numeric(18, 2) NOT NULL CHECK (balance > 0),
    leverage integer NOT NULL CHECK (leverage > 0),
    login text NOT NULL DEFAULT '',
    password_sealed text NOT NULL DEFAULT '',
    investor_sealed text NOT NULL DEFAULT '',
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK (status <> 'open' OR (login <> '' AND password_sealed <> ''))
);
CREATE INDEX IF NOT EXISTS demo_trading_accounts_user_idx
    ON public.demo_trading_accounts (user_id, created_at DESC);
-- One request at a time for each person.
CREATE UNIQUE INDEX IF NOT EXISTS demo_trading_accounts_one_opening
    ON public.demo_trading_accounts (user_id) WHERE status = 'opening';
ALTER TABLE public.demo_trading_accounts ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.demo_trading_accounts FROM anon, authenticated;
