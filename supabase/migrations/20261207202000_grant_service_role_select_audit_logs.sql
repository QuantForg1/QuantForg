-- PostgREST insert() returns the inserted row; service_role needs SELECT
-- as well as INSERT for the audit writer's default return representation.
GRANT SELECT ON TABLE public.audit_logs TO service_role;
