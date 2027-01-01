-- Broker wallet: crypto deposits and withdrawals through the payment provider.
--
-- Replaces practice money. The tables must be empty: any old row makes the new
-- CHECK fail and nothing is changed.
--
-- Clients can deposit only after public_open is true, and the database refuses
-- public_open without the licence details. Until then only staff can deposit,
-- to check the flow with their own money. Withdrawals are never blocked.

DROP FUNCTION IF EXISTS public.broker_wallet_request(uuid, text, text, numeric, text, int);
DROP FUNCTION IF EXISTS public.broker_wallet_decide(uuid, text, uuid, text, uuid);

ALTER TABLE public.broker_wallets
    DROP CONSTRAINT IF EXISTS broker_wallets_mode_check,
    ALTER COLUMN mode SET DEFAULT 'live',
    ADD CONSTRAINT broker_wallets_mode_check CHECK (mode = 'live');

ALTER TABLE public.broker_wallet_requests
    DROP CONSTRAINT IF EXISTS broker_wallet_requests_mode_check,
    DROP CONSTRAINT IF EXISTS broker_wallet_requests_status_check,
    ALTER COLUMN mode SET DEFAULT 'live',
    ADD CONSTRAINT broker_wallet_requests_mode_check CHECK (mode = 'live'),
    ADD CONSTRAINT broker_wallet_requests_status_check CHECK (status IN (
        'waiting', 'review', 'pending', 'processing',
        'completed', 'rejected', 'cancelled', 'expired', 'failed')),
    ADD COLUMN IF NOT EXISTS address text NOT NULL DEFAULT '',
    ADD COLUMN IF NOT EXISTS extra_id text NOT NULL DEFAULT '',
    ADD COLUMN IF NOT EXISTS pay_amount text NOT NULL DEFAULT '',
    ADD COLUMN IF NOT EXISTS paid_amount text NOT NULL DEFAULT '',
    ADD COLUMN IF NOT EXISTS credited numeric(18, 2),
    ADD COLUMN IF NOT EXISTS provider_payment_id text UNIQUE,
    ADD COLUMN IF NOT EXISTS provider_status text NOT NULL DEFAULT '',
    ADD COLUMN IF NOT EXISTS txid text NOT NULL DEFAULT '',
    ADD COLUMN IF NOT EXISTS expires_at timestamptz,
    ADD COLUMN IF NOT EXISTS checked_at timestamptz;

CREATE TABLE IF NOT EXISTS public.broker_wallet_access (
    id boolean PRIMARY KEY DEFAULT true CHECK (id),
    public_open boolean NOT NULL DEFAULT false,
    licensed_entity text NOT NULL DEFAULT '',
    regulator text NOT NULL DEFAULT '',
    licence_number text NOT NULL DEFAULT '',
    register_url text NOT NULL DEFAULT '',
    updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (NOT public_open OR (
        btrim(licensed_entity) <> '' AND btrim(regulator) <> ''
        AND btrim(licence_number) <> '' AND register_url LIKE 'https://%'))
);
INSERT INTO public.broker_wallet_access DEFAULT VALUES ON CONFLICT DO NOTHING;

CREATE OR REPLACE FUNCTION public.broker_wallet_move(
    p_request uuid, p_step text, p_user uuid,
    p_from text, p_to text, p_amount numeric
) RETURNS void LANGUAGE plpgsql SET search_path = '' AS $$
BEGIN
    INSERT INTO public.broker_wallet_entries
        (request_id, step, user_id, account, amount)
    VALUES (p_request, p_step, p_user, p_from, -p_amount),
           (p_request, p_step, p_user, p_to, p_amount);
    UPDATE public.broker_wallets SET
        available = available
            + CASE WHEN p_to = 'client_available' THEN p_amount ELSE 0 END
            - CASE WHEN p_from = 'client_available' THEN p_amount ELSE 0 END,
        held = held
            + CASE WHEN p_to = 'client_held' THEN p_amount ELSE 0 END
            - CASE WHEN p_from = 'client_held' THEN p_amount ELSE 0 END,
        updated_at = now()
    WHERE user_id = p_user;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'WALLET:NOT_FOUND';
    END IF;
END $$;

-- Opens a deposit. No money is added until the provider confirms it.
-- For a withdrawal the amount is set aside at once.
CREATE OR REPLACE FUNCTION public.broker_wallet_request(
    p_user uuid, p_kind text, p_method text, p_amount numeric,
    p_address text, p_key text, p_staff boolean, p_max_open int
) RETURNS SETOF public.broker_wallet_requests
LANGUAGE plpgsql SET search_path = '' AS $$
DECLARE
    w public.broker_wallets;
    r public.broker_wallet_requests;
BEGIN
    INSERT INTO public.broker_wallets (user_id) VALUES (p_user)
        ON CONFLICT DO NOTHING;
    -- One change at a time per client.
    SELECT * INTO w FROM public.broker_wallets
        WHERE user_id = p_user FOR UPDATE;
    SELECT * INTO r FROM public.broker_wallet_requests
        WHERE user_id = p_user AND idempotency_key = p_key;
    IF FOUND THEN
        IF r.kind <> p_kind OR r.method <> p_method OR r.amount <> p_amount
           OR (p_kind = 'withdrawal' AND r.address <> p_address) THEN
            RAISE EXCEPTION 'WALLET:KEY_REUSED';
        END IF;
        RETURN NEXT r;
        RETURN;
    END IF;
    IF p_kind = 'deposit' THEN
        IF NOT p_staff AND NOT coalesce(
            (SELECT public_open FROM public.broker_wallet_access), false) THEN
            RAISE EXCEPTION 'WALLET:NOT_OPEN';
        END IF;
        IF (SELECT count(*) FROM public.broker_wallet_requests
             WHERE user_id = p_user AND kind = 'deposit'
               AND status = 'waiting'
               AND created_at > now() - interval '1 hour') >= p_max_open THEN
            RAISE EXCEPTION 'WALLET:TOO_MANY_DEPOSITS';
        END IF;
    ELSE
        IF (SELECT count(*) FROM public.broker_wallet_requests
             WHERE user_id = p_user AND kind = 'withdrawal'
               AND status IN ('pending', 'processing')) >= p_max_open THEN
            RAISE EXCEPTION 'WALLET:TOO_MANY_PENDING';
        END IF;
        IF NOT EXISTS (SELECT 1 FROM public.broker_wallet_requests
             WHERE user_id = p_user AND kind = 'deposit'
               AND status = 'completed' AND method = p_method) THEN
            RAISE EXCEPTION 'WALLET:USE_DEPOSIT_METHOD';
        END IF;
        IF w.available < p_amount THEN
            RAISE EXCEPTION 'WALLET:NOT_ENOUGH_BALANCE';
        END IF;
    END IF;
    INSERT INTO public.broker_wallet_requests
        (reference, user_id, kind, method, amount, status, idempotency_key,
         address)
    VALUES (
        (CASE p_kind WHEN 'deposit' THEN 'D-' ELSE 'W-' END)
            || upper(substr(replace(gen_random_uuid()::text, '-', ''), 1, 12)),
        p_user, p_kind, p_method, p_amount,
        CASE p_kind WHEN 'deposit' THEN 'waiting' ELSE 'pending' END, p_key,
        CASE p_kind WHEN 'deposit' THEN '' ELSE p_address END)
    RETURNING * INTO r;
    IF p_kind = 'withdrawal' THEN
        PERFORM public.broker_wallet_move(r.id, 'hold', p_user,
            'client_available', 'client_held', p_amount);
    END IF;
    RETURN NEXT r;
END $$;

-- Result of a deposit. Credits at most once, whatever arrives together.
CREATE OR REPLACE FUNCTION public.broker_wallet_settle(
    p_request uuid, p_status text, p_credit numeric,
    p_provider_status text, p_paid text, p_actor uuid, p_note text
) RETURNS SETOF public.broker_wallet_requests
LANGUAGE plpgsql SET search_path = '' AS $$
DECLARE
    r public.broker_wallet_requests;
BEGIN
    SELECT * INTO r FROM public.broker_wallet_requests
        WHERE id = p_request AND kind = 'deposit';
    IF NOT FOUND THEN
        RAISE EXCEPTION 'WALLET:NOT_FOUND';
    END IF;
    PERFORM 1 FROM public.broker_wallets WHERE user_id = r.user_id FOR UPDATE;
    SELECT * INTO r FROM public.broker_wallet_requests
        WHERE id = p_request FOR UPDATE;
    -- Final for everyone; "review" is final for the provider, only a person
    -- (p_actor) can finish it.
    IF r.status IN ('completed', 'rejected')
       OR (r.status = 'review' AND p_actor IS NULL) THEN
        IF p_actor IS NOT NULL THEN
            RAISE EXCEPTION 'WALLET:ALREADY_DECIDED';
        END IF;
        RETURN NEXT r;
        RETURN;
    END IF;
    IF p_actor IS NOT NULL AND (r.status <> 'review'
       OR p_status NOT IN ('completed', 'rejected')) THEN
        RAISE EXCEPTION 'WALLET:ALREADY_DECIDED';
    END IF;
    IF p_status NOT IN ('waiting', 'review', 'completed', 'rejected',
                        'expired', 'failed') THEN
        RAISE EXCEPTION 'WALLET:BAD_STATUS';
    END IF;
    IF p_status = 'completed' AND coalesce(p_credit, 0) <= 0 THEN
        RAISE EXCEPTION 'WALLET:AMOUNT';
    END IF;
    UPDATE public.broker_wallet_requests SET
        status = p_status,
        credited = CASE WHEN p_status = 'completed' THEN p_credit END,
        provider_status = coalesce(nullif(p_provider_status, ''), provider_status),
        paid_amount = coalesce(nullif(p_paid, ''), paid_amount),
        note = coalesce(nullif(p_note, ''), note),
        decided_by = p_actor,
        checked_at = now(),
        decided_at = CASE WHEN p_status IN ('waiting', 'review') THEN NULL
                          ELSE now() END
        WHERE id = p_request RETURNING * INTO r;
    IF p_status = 'completed' THEN
        PERFORM public.broker_wallet_move(r.id, 'credit', r.user_id,
            'provider_' || r.method, 'client_available', p_credit);
    END IF;
    RETURN NEXT r;
END $$;

-- pending -> processing (staff is paying) -> completed with the transaction id.
-- Money goes back on reject or cancel. p_user is given when a client cancels;
-- a client cannot cancel once staff started paying.
CREATE OR REPLACE FUNCTION public.broker_wallet_decide(
    p_request uuid, p_status text, p_actor uuid, p_note text, p_txid text,
    p_user uuid
) RETURNS SETOF public.broker_wallet_requests
LANGUAGE plpgsql SET search_path = '' AS $$
DECLARE
    r public.broker_wallet_requests;
BEGIN
    SELECT * INTO r FROM public.broker_wallet_requests
        WHERE id = p_request AND kind = 'withdrawal'
          AND (p_user IS NULL OR user_id = p_user);
    IF NOT FOUND THEN
        RAISE EXCEPTION 'WALLET:NOT_FOUND';
    END IF;
    PERFORM 1 FROM public.broker_wallets WHERE user_id = r.user_id FOR UPDATE;
    SELECT * INTO r FROM public.broker_wallet_requests
        WHERE id = p_request FOR UPDATE;
    IF NOT ((p_status = 'processing' AND r.status = 'pending')
         OR (p_status = 'completed' AND r.status = 'processing')
         OR (p_status = 'rejected' AND r.status IN ('pending', 'processing'))
         OR (p_status = 'cancelled' AND r.status = 'pending')) THEN
        RAISE EXCEPTION 'WALLET:ALREADY_DECIDED';
    END IF;
    IF p_user IS NOT NULL AND p_status <> 'cancelled' THEN
        RAISE EXCEPTION 'WALLET:BAD_STATUS';
    END IF;
    IF p_status = 'completed' AND btrim(coalesce(p_txid, '')) = '' THEN
        RAISE EXCEPTION 'WALLET:TXID';
    END IF;
    UPDATE public.broker_wallet_requests SET
        status = p_status, decided_by = p_actor, note = coalesce(p_note, ''),
        txid = coalesce(p_txid, ''),
        decided_at = CASE WHEN p_status = 'processing' THEN NULL ELSE now() END
        WHERE id = p_request RETURNING * INTO r;
    IF p_status <> 'processing' THEN
        PERFORM public.broker_wallet_move(r.id, p_status, r.user_id,
            'client_held',
            CASE WHEN p_status = 'completed' THEN 'provider_' || r.method
                 ELSE 'client_available' END, r.amount);
    END IF;
    RETURN NEXT r;
END $$;

ALTER TABLE public.broker_wallet_access ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.broker_wallet_access FROM anon, authenticated;
REVOKE ALL ON FUNCTION
    public.broker_wallet_request(uuid, text, text, numeric, text, text, boolean, int),
    public.broker_wallet_settle(uuid, text, numeric, text, text, uuid, text),
    public.broker_wallet_decide(uuid, text, uuid, text, text, uuid)
    FROM PUBLIC, anon, authenticated;
