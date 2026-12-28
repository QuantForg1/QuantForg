-- Copy trading: robot signals, follower accounts (Copy EA), executions, owner control.
CREATE TABLE IF NOT EXISTS public.copy_signals (
    id TEXT PRIMARY KEY,
    signal_ref TEXT UNIQUE NOT NULL,
    robot_ticket TEXT,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL,
    entry NUMERIC NOT NULL,
    sl NUMERIC NOT NULL,
    tp NUMERIC NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    close_reason TEXT,
    test BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    closed_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS copy_signals_created
    ON public.copy_signals (created_at DESC);
CREATE INDEX IF NOT EXISTS copy_signals_ticket ON public.copy_signals (robot_ticket);
ALTER TABLE public.copy_signals ENABLE ROW LEVEL SECURITY;
CREATE TABLE IF NOT EXISTS public.copy_followers (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    label TEXT NOT NULL,
    key_hash TEXT UNIQUE NOT NULL,
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    risk_pct NUMERIC NOT NULL DEFAULT 1,
    max_lot NUMERIC NOT NULL DEFAULT 1,
    daily_loss_pct NUMERIC NOT NULL DEFAULT 5,
    live_ack_at TIMESTAMPTZ,
    login TEXT,
    server TEXT,
    company TEXT,
    currency TEXT,
    trade_mode TEXT,
    balance NUMERIC,
    equity NUMERIC,
    ea_version TEXT,
    last_seen_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS copy_followers_user ON public.copy_followers (user_id);
ALTER TABLE public.copy_followers ENABLE ROW LEVEL SECURITY;
CREATE TABLE IF NOT EXISTS public.copy_executions (
    id TEXT PRIMARY KEY,
    follower_id TEXT NOT NULL,
    signal_id TEXT NOT NULL,
    action TEXT NOT NULL,
    status TEXT NOT NULL,
    ticket TEXT,
    lots NUMERIC,
    price NUMERIC,
    message TEXT,
    at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS copy_executions_follower
    ON public.copy_executions (follower_id, at DESC);
ALTER TABLE public.copy_executions ENABLE ROW LEVEL SECURITY;
CREATE TABLE IF NOT EXISTS public.copy_control (
    id INT PRIMARY KEY,
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    live_enabled BOOLEAN NOT NULL DEFAULT FALSE,
    changed_by TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.copy_control ENABLE ROW LEVEL SECURITY;
