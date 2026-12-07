-- ITE operations tables are backend-only. Keep browser roles denied.
-- The server accesses these tables using service_role or direct Postgres.
DO $$
DECLARE t text;
DECLARE tables text[] := ARRAY[
  'ite_ops_active_config',
  'ite_ops_alerts',
  'ite_ops_audit_log',
  'ite_ops_config_versions',
  'ite_ops_health_snapshots',
  'ite_ops_mode_transitions'
];
BEGIN
  FOREACH t IN ARRAY tables LOOP
    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I', t || '_authenticated_deny', t);
    EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I', t || '_anon_deny', t);
    EXECUTE format('CREATE POLICY %I ON public.%I FOR ALL TO authenticated USING (false) WITH CHECK (false)', t || '_authenticated_deny', t);
    EXECUTE format('CREATE POLICY %I ON public.%I FOR ALL TO anon USING (false) WITH CHECK (false)', t || '_anon_deny', t);
  END LOOP;
END $$;
