-- Staff confirm a deposit by hand when they have seen the payment themselves,
-- for example when the provider cannot report it. The transaction id is the
-- proof, and one transaction can pay for one deposit only.
CREATE UNIQUE INDEX IF NOT EXISTS broker_wallet_deposit_txid
    ON public.broker_wallet_requests (lower(txid))
    WHERE kind = 'deposit' AND txid <> '';

CREATE OR REPLACE FUNCTION public.broker_wallet_mark_paid(
    p_request uuid, p_credit numeric, p_txid text, p_actor uuid,
    p_note text, p_owner boolean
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
    -- Once completed or rejected it is final; a later answer from the provider
    -- then changes nothing, so the money is never added twice.
    IF r.status NOT IN ('waiting', 'review', 'expired', 'failed') THEN
        RAISE EXCEPTION 'WALLET:ALREADY_DECIDED';
    END IF;
    -- Without a provider payment the client never had anywhere to pay.
    IF coalesce(r.provider_payment_id, '') = '' THEN
        RAISE EXCEPTION 'WALLET:NEVER_OPENED';
    END IF;
    IF r.user_id = p_actor AND NOT p_owner THEN
        RAISE EXCEPTION 'WALLET:OWN_DEPOSIT';
    END IF;
    IF coalesce(p_credit, 0) <= 0 THEN
        RAISE EXCEPTION 'WALLET:AMOUNT';
    END IF;
    IF btrim(coalesce(p_txid, '')) = '' THEN
        RAISE EXCEPTION 'WALLET:TXID';
    END IF;
    BEGIN
        UPDATE public.broker_wallet_requests SET
            status = 'completed', credited = p_credit, txid = btrim(p_txid),
            note = coalesce(nullif(btrim(p_note), ''), note),
            decided_by = p_actor, decided_at = now(), checked_at = now()
            WHERE id = p_request RETURNING * INTO r;
    EXCEPTION WHEN unique_violation THEN
        RAISE EXCEPTION 'WALLET:TXID_USED';
    END;
    PERFORM public.broker_wallet_move(r.id, 'credit', r.user_id,
        'provider_' || r.method, 'client_available', p_credit);
    RETURN NEXT r;
END $$;
REVOKE ALL ON FUNCTION
    public.broker_wallet_mark_paid(uuid, numeric, text, uuid, text, boolean)
    FROM PUBLIC, anon, authenticated;
