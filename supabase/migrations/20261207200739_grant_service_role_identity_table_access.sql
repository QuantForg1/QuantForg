-- Server-side identity profile persistence uses the Supabase service_role client.
-- Keep these grants limited to the application identity tables; RLS remains enabled
-- on both tables and anon/authenticated receive no additional privileges.
GRANT SELECT, INSERT, UPDATE ON TABLE public.users TO service_role;
GRANT INSERT ON TABLE public.audit_logs TO service_role;
