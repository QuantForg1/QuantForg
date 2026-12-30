-- MT5 servers proven by real customer logins on QuantForg workers.
CREATE TABLE IF NOT EXISTS public.broker_verified_servers (
    broker_slug TEXT NOT NULL,
    server TEXT NOT NULL,
    server_key TEXT NOT NULL,
    environment TEXT NOT NULL,
    logins INTEGER NOT NULL DEFAULT 1,
    first_verified_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_verified_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (broker_slug, server_key)
);
ALTER TABLE public.broker_verified_servers ENABLE ROW LEVEL SECURITY;
