-- Removes the wallet. Refuses while any client money is recorded.
DO $$BEGIN
    IF EXISTS (SELECT 1 FROM public.broker_wallet_entries) THEN
        RAISE EXCEPTION 'broker wallet holds records; export them first';
    END IF;
END$$;
DROP FUNCTION IF EXISTS public.broker_wallet_decide(uuid, text, uuid, text, text, uuid);
DROP FUNCTION IF EXISTS public.broker_wallet_settle(uuid, text, numeric, text, text, uuid, text);
DROP FUNCTION IF EXISTS public.broker_wallet_request(uuid, text, text, numeric, text, text, boolean, int);
DROP FUNCTION IF EXISTS public.broker_wallet_move(uuid, text, uuid, text, text, numeric);
DROP TABLE IF EXISTS public.broker_wallet_access;
DROP TABLE IF EXISTS public.broker_wallet_entries;
DROP FUNCTION IF EXISTS public.broker_wallet_entries_locked();
DROP TABLE IF EXISTS public.broker_wallet_requests;
DROP TABLE IF EXISTS public.broker_wallets;
