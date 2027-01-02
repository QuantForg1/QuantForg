-- Public profiles, demo competition, prop firm companion and copy trading were
-- removed from QuantForg. Drop their tables, but only while they are empty, so
-- this can never delete anyone's data.
do $$
declare
  t text;
  n bigint;
begin
  foreach t in array array[
    'copy_executions', 'copy_signals', 'copy_followers', 'copy_control',
    'competition_results', 'competition_entries',
    'prop_challenges', 'public_profiles'
  ] loop
    if to_regclass('public.' || t) is not null then
      execute format('select count(*) from public.%I', t) into n;
      if n = 0 then
        execute format('drop table public.%I', t);
      else
        raise notice '% kept: % rows', t, n;
      end if;
    end if;
  end loop;
end $$;
