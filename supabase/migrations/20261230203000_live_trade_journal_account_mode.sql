-- Which kind of MT5 account a robot trade was made on, so the public track
-- record can label demo results and never show them as live results.
ALTER TABLE public.live_trade_journal
    ADD COLUMN IF NOT EXISTS account_mode TEXT;

COMMENT ON COLUMN public.live_trade_journal.account_mode IS
  'demo, contest or real, as reported by MT5 when the trade was recorded.';

-- Every row so far was made on the XM demo account (symbol GOLD, from 30 Dec 2026).
UPDATE public.live_trade_journal
   SET account_mode = 'demo'
 WHERE account_mode IS NULL AND symbol = 'GOLD' AND opened_at < '2026-12-31';
