DROP FUNCTION IF EXISTS public.broker_wallet_decide(uuid, text, uuid, text, uuid);
DROP FUNCTION IF EXISTS public.broker_wallet_request(uuid, text, text, numeric, text, int);
DROP FUNCTION IF EXISTS public.broker_wallet_move(uuid, text, uuid, text, text, numeric);
DROP TABLE IF EXISTS public.broker_wallet_entries;
DROP FUNCTION IF EXISTS public.broker_wallet_entries_locked();
DROP TABLE IF EXISTS public.broker_wallet_requests;
DROP TABLE IF EXISTS public.broker_wallets;
