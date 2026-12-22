-- QuantForg 2.0 trend robot tables (already applied to production on
-- 2026-12-22 via the Supabase connector; idempotent, additive only).
CREATE TABLE IF NOT EXISTS public.trend_live_trades (
    signal_key TEXT PRIMARY KEY,
    timeframe TEXT NOT NULL,
    side TEXT NOT NULL,
    signal_bar_time TIMESTAMPTZ NOT NULL,
    request_id TEXT NOT NULL,
    status TEXT NOT NULL,
    volume NUMERIC,
    entry NUMERIC,
    stop_loss NUMERIC,
    take_profit NUMERIC,
    planned_risk_usd NUMERIC,
    order_ticket BIGINT,
    message TEXT,
    opened_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    closed_at TIMESTAMPTZ,
    profit_usd NUMERIC,
    r_multiple NUMERIC,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.trend_live_trades
    ADD COLUMN IF NOT EXISTS regime TEXT,
    ADD COLUMN IF NOT EXISTS spread_at_entry NUMERIC,
    ADD COLUMN IF NOT EXISTS fill_price NUMERIC,
    ADD COLUMN IF NOT EXISTS slippage NUMERIC;

CREATE TABLE IF NOT EXISTS public.trend_strategy_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_by TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.account_equity_peak (
    id SMALLINT PRIMARY KEY DEFAULT 1 CHECK (id = 1),
    peak_equity NUMERIC NOT NULL,
    observed_equity NUMERIC NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.account_equity_peak ADD COLUMN IF NOT EXISTS peak_at TIMESTAMPTZ;

ALTER TABLE public.trend_live_trades ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.trend_strategy_settings ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.account_equity_peak ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.trend_live_trades FROM anon, authenticated;
REVOKE ALL ON TABLE public.trend_strategy_settings FROM anon, authenticated;
REVOKE ALL ON TABLE public.account_equity_peak FROM anon, authenticated;
