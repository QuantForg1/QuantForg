-- Affiliate program: commissions on confirmed payments by referred customers.
-- Commissions are written inside the payment confirmation transaction
-- (savepoint), so these tables must exist before the code runs.

CREATE TABLE IF NOT EXISTS public.affiliate_accounts (
    user_id TEXT PRIMARY KEY,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'suspended')),
    payout_method TEXT NOT NULL DEFAULT 'usdt_trc20',
    payout_destination TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.affiliate_accounts ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.affiliate_accounts FROM anon, authenticated;

CREATE TABLE IF NOT EXISTS public.affiliate_commissions (
    id TEXT PRIMARY KEY,
    order_id TEXT NOT NULL UNIQUE,
    affiliate_user_id TEXT NOT NULL,
    customer_user_id TEXT NOT NULL,
    amount_usd NUMERIC NOT NULL,
    rate_pct NUMERIC NOT NULL,
    commission_usd NUMERIC NOT NULL,
    status TEXT NOT NULL DEFAULT 'earned' CHECK (status IN ('earned', 'paid', 'void')),
    available_at TIMESTAMPTZ NOT NULL,
    payout_id TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS affiliate_commissions_affiliate
    ON public.affiliate_commissions (affiliate_user_id, created_at DESC);
ALTER TABLE public.affiliate_commissions ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.affiliate_commissions FROM anon, authenticated;

CREATE TABLE IF NOT EXISTS public.affiliate_payouts (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    amount_usd NUMERIC NOT NULL CHECK (amount_usd > 0),
    payout_method TEXT NOT NULL,
    payout_destination TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'requested'
        CHECK (status IN ('requested', 'paid', 'rejected')),
    note TEXT,
    requested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    processed_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS affiliate_payouts_user
    ON public.affiliate_payouts (user_id, requested_at DESC);
ALTER TABLE public.affiliate_payouts ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.affiliate_payouts FROM anon, authenticated;
