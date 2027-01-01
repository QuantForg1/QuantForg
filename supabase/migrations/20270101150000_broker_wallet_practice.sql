-- Broker wallet, practice money only.
-- Every table accepts mode = 'practice' and nothing else: real client money
-- needs a licensed entity and a new, reviewed migration.
-- Balances change only inside the functions below, together with a balanced
-- double-entry record. Entries can never be edited or deleted.

CREATE TABLE IF NOT EXISTS public.broker_wallets (
    user_id uuid NOT NULL,
    mode text NOT NULL DEFAULT 'practice' CHECK (mode = 'practice'),
    currency text NOT NULL DEFAULT 'USD' CHECK (currency = 'USD'),
    available numeric(18, 2) NOT NULL DEFAULT 0 CHECK (available >= 0),
    held numeric(18, 2) NOT NULL DEFAULT 0 CHECK (held >= 0),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, mode)
);

CREATE TABLE IF NOT EXISTS public.broker_wallet_requests (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    reference text NOT NULL UNIQUE,
    user_id uuid NOT NULL,
    mode text NOT NULL DEFAULT 'practice' CHECK (mode = 'practice'),
    kind text NOT NULL CHECK (kind IN ('deposit', 'withdrawal')),
    method text NOT NULL,
    amount numeric(18, 2) NOT NULL CHECK (amount > 0),
    status text NOT NULL
        CHECK (status IN ('pending', 'completed', 'rejected', 'cancelled')),
    idempotency_key text NOT NULL,
    note text NOT NULL DEFAULT '',
    decided_by uuid,
    created_at timestamptz NOT NULL DEFAULT now(),
    decided_at timestamptz,
    UNIQUE (user_id, idempotency_key)
);
CREATE INDEX IF NOT EXISTS broker_wallet_requests_user_idx
    ON public.broker_wallet_requests (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS broker_wallet_requests_pending_idx
    ON public.broker_wallet_requests (created_at) WHERE status = 'pending';

CREATE TABLE IF NOT EXISTS public.broker_wallet_entries (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    request_id uuid NOT NULL REFERENCES public.broker_wallet_requests (id),
    step text NOT NULL,
    user_id uuid NOT NULL,
    account text NOT NULL,
    amount numeric(18, 2) NOT NULL CHECK (amount <> 0),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (request_id, step, account)
);
CREATE INDEX IF NOT EXISTS broker_wallet_entries_user_idx
    ON public.broker_wallet_entries (user_id);

CREATE OR REPLACE FUNCTION public.broker_wallet_entries_locked()
RETURNS trigger LANGUAGE plpgsql SET search_path = '' AS $$
BEGIN
    RAISE EXCEPTION 'WALLET:LEDGER_IS_APPEND_ONLY';
END $$;
DROP TRIGGER IF EXISTS broker_wallet_entries_locked
    ON public.broker_wallet_entries;
CREATE TRIGGER broker_wallet_entries_locked
    BEFORE UPDATE OR DELETE OR TRUNCATE ON public.broker_wallet_entries
    FOR EACH STATEMENT EXECUTE FUNCTION public.broker_wallet_entries_locked();

-- Move money from one account to another: two entries that add up to zero.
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
    WHERE user_id = p_user AND mode = 'practice';
END $$;

CREATE OR REPLACE FUNCTION public.broker_wallet_request(
    p_user uuid, p_kind text, p_method text, p_amount numeric,
    p_key text, p_max_pending int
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
        WHERE user_id = p_user AND mode = 'practice' FOR UPDATE;
    SELECT * INTO r FROM public.broker_wallet_requests
        WHERE user_id = p_user AND idempotency_key = p_key;
    IF FOUND THEN
        IF r.kind <> p_kind OR r.method <> p_method OR r.amount <> p_amount THEN
            RAISE EXCEPTION 'WALLET:KEY_REUSED';
        END IF;
        RETURN NEXT r;
        RETURN;
    END IF;
    IF p_kind = 'withdrawal' THEN
        IF (SELECT count(*) FROM public.broker_wallet_requests
             WHERE user_id = p_user AND kind = 'withdrawal'
               AND status = 'pending') >= p_max_pending THEN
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
         decided_at)
    VALUES (
        (CASE p_kind WHEN 'deposit' THEN 'D-' ELSE 'W-' END)
            || upper(substr(replace(gen_random_uuid()::text, '-', ''), 1, 10)),
        p_user, p_kind, p_method, p_amount,
        CASE p_kind WHEN 'deposit' THEN 'completed' ELSE 'pending' END, p_key,
        CASE p_kind WHEN 'deposit' THEN now() END)
    RETURNING * INTO r;
    IF p_kind = 'deposit' THEN
        PERFORM public.broker_wallet_move(r.id, 'credit', p_user,
            'practice_' || p_method, 'client_available', p_amount);
    ELSE
        PERFORM public.broker_wallet_move(r.id, 'hold', p_user,
            'client_available', 'client_held', p_amount);
    END IF;
    RETURN NEXT r;
END $$;

-- p_user is given when a client cancels their own request.
CREATE OR REPLACE FUNCTION public.broker_wallet_decide(
    p_request uuid, p_status text, p_actor uuid, p_note text, p_user uuid
) RETURNS SETOF public.broker_wallet_requests
LANGUAGE plpgsql SET search_path = '' AS $$
DECLARE
    r public.broker_wallet_requests;
BEGIN
    SELECT * INTO r FROM public.broker_wallet_requests
        WHERE id = p_request AND (p_user IS NULL OR user_id = p_user);
    IF NOT FOUND THEN
        RAISE EXCEPTION 'WALLET:NOT_FOUND';
    END IF;
    PERFORM 1 FROM public.broker_wallets
        WHERE user_id = r.user_id AND mode = 'practice' FOR UPDATE;
    SELECT * INTO r FROM public.broker_wallet_requests
        WHERE id = p_request FOR UPDATE;
    IF r.status <> 'pending' OR r.kind <> 'withdrawal' THEN
        RAISE EXCEPTION 'WALLET:ALREADY_DECIDED';
    END IF;
    IF p_status NOT IN ('completed', 'rejected', 'cancelled') THEN
        RAISE EXCEPTION 'WALLET:BAD_STATUS';
    END IF;
    UPDATE public.broker_wallet_requests
        SET status = p_status, decided_by = p_actor, note = coalesce(p_note, ''),
            decided_at = now()
        WHERE id = p_request RETURNING * INTO r;
    PERFORM public.broker_wallet_move(r.id, p_status, r.user_id, 'client_held',
        CASE WHEN p_status = 'completed' THEN 'practice_' || r.method
             ELSE 'client_available' END, r.amount);
    RETURN NEXT r;
END $$;

ALTER TABLE public.broker_wallets ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.broker_wallet_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.broker_wallet_entries ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.broker_wallets, public.broker_wallet_requests,
    public.broker_wallet_entries FROM anon, authenticated;
REVOKE ALL ON FUNCTION
    public.broker_wallet_move(uuid, text, uuid, text, text, numeric),
    public.broker_wallet_request(uuid, text, text, numeric, text, int),
    public.broker_wallet_decide(uuid, text, uuid, text, uuid),
    public.broker_wallet_entries_locked()
    FROM PUBLIC, anon, authenticated;
