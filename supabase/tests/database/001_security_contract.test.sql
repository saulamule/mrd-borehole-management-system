begin;

select plan(16);

select has_schema('app_private', 'Private operational schema exists');
select has_table('app_private', 'profiles', 'Profiles table exists');
select has_table('app_private', 'boreholes', 'Borehole register exists');
select has_table('app_private', 'community_water_assessments', 'Community water assessment table exists');
select has_table('app_private', 'deployments', 'Deployment table exists');
select has_table('app_private', 'public_release_snapshots', 'Publication snapshots table exists');
select has_table('app_private', 'import_rows', 'Private source-row staging table exists');

select ok(
  (select c.relrowsecurity from pg_class c where c.oid = 'app_private.boreholes'::regclass),
  'RLS is enabled on boreholes'
);
select ok(
  (select c.relrowsecurity from pg_class c where c.oid = 'app_private.public_release_snapshots'::regclass),
  'RLS is enabled on public release snapshots'
);
select ok(
  (select c.relrowsecurity from pg_class c where c.oid = 'app_private.import_rows'::regclass),
  'RLS is enabled on private import staging rows'
);

select ok(
  not has_table_privilege('anon', 'app_private.boreholes', 'select'),
  'Anonymous users cannot read boreholes'
);
select ok(
  not has_table_privilege('anon', 'app_private.import_rows', 'select'),
  'Anonymous users cannot read source import rows'
);
select ok(
  not has_table_privilege('authenticated', 'app_private.boreholes', 'select'),
  'Authenticated users cannot directly read boreholes'
);
select ok(
  has_function_privilege('anon', 'public.get_current_public_release()', 'execute'),
  'Anonymous users can call only the approved public release function'
);
select ok(
  not has_function_privilege('anon', 'public.is_current_user_admin()', 'execute'),
  'Anonymous users cannot call the administrator identity function'
);
select ok(
  has_function_privilege('authenticated', 'public.is_current_user_admin()', 'execute'),
  'Authenticated users can test their own administrator status'
);

select * from finish();
rollback;
