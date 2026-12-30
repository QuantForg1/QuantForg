-- Telegram channel posts for the public gold signal (one row per signal).
CREATE TABLE IF NOT EXISTS public.signal_channel_posts (
    signal_id text PRIMARY KEY,
    message_id bigint,
    side text NOT NULL,
    timeframe text NOT NULL,
    status text NOT NULL DEFAULT 'RUNNING',
    breakeven_sent boolean NOT NULL DEFAULT false,
    posted_at timestamptz NOT NULL DEFAULT now(),
    closed_at timestamptz
);
ALTER TABLE public.signal_channel_posts ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.signal_channel_posts FROM anon, authenticated;
