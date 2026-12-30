-- Contact details a customer enters on their profile (shown to owner/admin).
CREATE TABLE IF NOT EXISTS public.user_contact_details (
    user_id uuid PRIMARY KEY REFERENCES public.users(id) ON DELETE CASCADE,
    phone text,
    country_code text,
    region text,
    city text,
    address_line1 text,
    address_line2 text,
    postal_code text,
    updated_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE public.user_contact_details ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.user_contact_details FROM anon, authenticated;
