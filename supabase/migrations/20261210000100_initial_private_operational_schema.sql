-- MRD Borehole & Drought Response Portal
-- Initial private operational schema. Apply only to a newly approved Supabase project.
-- All operational access is server-mediated; no browser role receives table grants.

begin;

create schema if not exists app_private;
revoke all on schema app_private from public, anon, authenticated;
grant usage on schema app_private to service_role;

create extension if not exists pgcrypto;

create table app_private.profiles (
  id uuid primary key references auth.users(id) on delete restrict,
  display_name text not null,
  agency text not null default 'MRD',
  role text not null default 'administrator' check (role in ('administrator','operations_manager','field_officer','partner_read_only')),
  is_active boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create unique index profiles_one_active_admin on app_private.profiles(role)
  where role = 'administrator' and is_active;

create table app_private.divisions (
  id uuid primary key default gen_random_uuid(),
  name text not null unique,
  created_at timestamptz not null default now()
);
create table app_private.provinces (
  id uuid primary key default gen_random_uuid(),
  division_id uuid references app_private.divisions(id),
  name text not null,
  unique (division_id, name)
);
create table app_private.tikina (
  id uuid primary key default gen_random_uuid(),
  province_id uuid references app_private.provinces(id),
  name text not null,
  unique (province_id, name)
);
create table app_private.communities (
  id uuid primary key default gen_random_uuid(),
  tikina_id uuid references app_private.tikina(id),
  name text not null,
  latitude numeric(9,6),
  longitude numeric(9,6),
  location_classification text not null default 'restricted'
    check (location_classification in ('public_generalised','restricted')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check (latitude is null or latitude between -90 and 90),
  check (longitude is null or longitude between -180 and 180),
  unique (tikina_id, name)
);

create table app_private.boreholes (
  id uuid primary key default gen_random_uuid(),
  asset_code text not null unique,
  legacy_borehole_number text,
  community_id uuid references app_private.communities(id),
  location_description text not null,
  latitude numeric(9,6),
  longitude numeric(9,6),
  depth_m numeric(8,2),
  preliminary_discharge_lps numeric(10,3),
  construction_year integer,
  functionality_status text not null default 'not_assessed'
    check (functionality_status in ('operational','limited','non_operational','not_assessed')),
  pump_test_status text not null default 'not_tested'
    check (pump_test_status in ('not_tested','scheduled','completed','failed')),
  reticulation_status text not null default 'not_started'
    check (reticulation_status in ('not_started','planned','in_progress','completed','on_hold')),
  data_classification text not null default 'restricted'
    check (data_classification in ('public_approved','restricted','confidential')),
  source_system text,
  source_record_id text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check (latitude is null or latitude between -90 and 90),
  check (longitude is null or longitude between -180 and 180),
  check (depth_m is null or depth_m >= 0),
  check (preliminary_discharge_lps is null or preliminary_discharge_lps >= 0)
);
create index boreholes_community_idx on app_private.boreholes(community_id);
create index boreholes_status_idx on app_private.boreholes(functionality_status, reticulation_status);

create table app_private.borehole_assessments (
  id uuid primary key default gen_random_uuid(),
  borehole_id uuid not null references app_private.boreholes(id) on delete restrict,
  assessment_type text not null check (assessment_type in ('inspection','pump_test','water_quality','flushing','repair','reticulation')),
  assessed_at timestamptz not null,
  assessed_by uuid references app_private.profiles(id),
  result_status text not null,
  yield_lps numeric(10,3),
  static_water_level_m numeric(8,2),
  pumping_water_level_m numeric(8,2),
  notes text,
  evidence_storage_path text,
  created_at timestamptz not null default now(),
  check (yield_lps is null or yield_lps >= 0)
);

create table app_private.work_orders (
  id uuid primary key default gen_random_uuid(),
  work_order_code text not null unique,
  borehole_id uuid references app_private.boreholes(id),
  community_id uuid references app_private.communities(id),
  work_type text not null check (work_type in ('flushing','pump_replacement','repair','pump_test','reticulation','drilling','inspection','other')),
  priority text not null default 'normal' check (priority in ('critical','high','normal','low')),
  status text not null default 'planned' check (status in ('planned','assigned','in_progress','blocked','completed','cancelled')),
  planned_start date,
  planned_end date,
  actual_start timestamptz,
  actual_end timestamptz,
  assigned_lead uuid references app_private.profiles(id),
  scope_notes text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check (planned_end is null or planned_start is null or planned_end >= planned_start)
);

create table app_private.deployments (
  id uuid primary key default gen_random_uuid(),
  deployment_code text not null unique,
  title text not null,
  lead_agency text not null default 'MRD',
  lead_officer uuid references app_private.profiles(id),
  status text not null default 'planned' check (status in ('planned','mobilising','deployed','completed','stood_down','cancelled')),
  planned_departure timestamptz,
  actual_departure timestamptz,
  planned_return timestamptz,
  actual_return timestamptz,
  transport_mode text,
  movement_summary text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create table app_private.deployment_sites (
  id uuid primary key default gen_random_uuid(),
  deployment_id uuid not null references app_private.deployments(id) on delete cascade,
  community_id uuid references app_private.communities(id),
  borehole_id uuid references app_private.boreholes(id),
  site_name text not null,
  planned_activity text,
  status text not null default 'pending' check (status in ('pending','in_progress','completed','blocked','deferred')),
  started_at timestamptz,
  completed_at timestamptz,
  constraint deployment_site_target check (community_id is not null or borehole_id is not null)
);
create table app_private.deployment_updates (
  id uuid primary key default gen_random_uuid(),
  deployment_id uuid not null references app_private.deployments(id) on delete cascade,
  deployment_site_id uuid references app_private.deployment_sites(id) on delete set null,
  update_type text not null default 'progress',
  status text,
  update_text text not null,
  reported_by uuid references app_private.profiles(id),
  reported_at timestamptz not null default now()
);

create table app_private.resources (
  id uuid primary key default gen_random_uuid(),
  resource_code text not null unique,
  resource_type text not null check (resource_type in ('personnel','vehicle','vessel','equipment','material','fuel','other')),
  description text not null,
  unit_of_measure text,
  quantity_available numeric(14,3),
  status text not null default 'available' check (status in ('available','allocated','in_transit','maintenance','depleted','unavailable')),
  owning_agency text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  check (quantity_available is null or quantity_available >= 0)
);
create table app_private.resource_allocations (
  id uuid primary key default gen_random_uuid(),
  resource_id uuid not null references app_private.resources(id),
  deployment_id uuid references app_private.deployments(id),
  work_order_id uuid references app_private.work_orders(id),
  quantity numeric(14,3) not null default 1 check (quantity > 0),
  allocated_at timestamptz not null default now(),
  returned_at timestamptz,
  notes text,
  check (deployment_id is not null or work_order_id is not null)
);

create table app_private.community_water_assessments (
  id uuid primary key default gen_random_uuid(),
  community_id uuid not null references app_private.communities(id),
  assessed_at timestamptz not null,
  water_status text not null check (water_status in ('normal','watch','water_stress','critical','no_supply','not_assessed')),
  source_type text,
  households_affected integer,
  people_affected integer,
  estimated_daily_need_litres numeric(16,2),
  priority text not null default 'normal' check (priority in ('critical','high','medium','low')),
  assessment_notes text,
  assessed_by uuid references app_private.profiles(id),
  source_reference text,
  created_at timestamptz not null default now(),
  check (households_affected is null or households_affected >= 0),
  check (people_affected is null or people_affected >= 0),
  check (estimated_daily_need_litres is null or estimated_daily_need_litres >= 0)
);
create index community_water_latest_idx on app_private.community_water_assessments(community_id, assessed_at desc);

create table app_private.water_deliveries (
  id uuid primary key default gen_random_uuid(),
  community_id uuid not null references app_private.communities(id),
  delivery_type text not null check (delivery_type in ('water_cart','bottled_water','other')),
  delivery_date timestamptz not null,
  quantity numeric(16,2) not null check (quantity > 0),
  unit text not null,
  household_count integer,
  delivered_by text,
  deployment_id uuid references app_private.deployments(id),
  delivery_reference text,
  notes text,
  created_at timestamptz not null default now(),
  check (household_count is null or household_count >= 0)
);

create table app_private.import_batches (
  id uuid primary key default gen_random_uuid(),
  source_system text not null,
  source_file_name text,
  source_file_id text,
  source_modified_at timestamptz,
  started_at timestamptz not null default now(),
  completed_at timestamptz,
  status text not null default 'started' check (status in ('started','validated','imported','rejected','failed')),
  records_seen integer not null default 0,
  records_imported integer not null default 0,
  validation_summary jsonb not null default '{}'::jsonb,
  initiated_by uuid references app_private.profiles(id),
  check (records_seen >= 0 and records_imported >= 0)
);

create table app_private.import_rows (
  id uuid primary key default gen_random_uuid(),
  import_batch_id uuid not null references app_private.import_batches(id) on delete cascade,
  source_row_number integer not null check (source_row_number > 0),
  source_key text,
  raw_payload jsonb not null check (jsonb_typeof(raw_payload) = 'object'),
  normalized_payload jsonb not null default '{}'::jsonb check (jsonb_typeof(normalized_payload) = 'object'),
  validation_status text not null default 'pending'
    check (validation_status in ('pending','valid','warning','rejected','imported')),
  validation_errors jsonb not null default '[]'::jsonb check (jsonb_typeof(validation_errors) = 'array'),
  matched_borehole_id uuid references app_private.boreholes(id),
  imported_at timestamptz,
  created_at timestamptz not null default now(),
  unique (import_batch_id, source_row_number)
);
create index import_rows_batch_status_idx on app_private.import_rows(import_batch_id, validation_status);

create table app_private.audit_events (
  id bigint generated always as identity primary key,
  actor_user_id uuid,
  action text not null,
  entity_type text not null,
  entity_id text,
  occurred_at timestamptz not null default now(),
  request_id text,
  change_summary jsonb not null default '{}'::jsonb
);

-- Public data is deliberately stored as a separately reviewed snapshot.
create table app_private.public_release_snapshots (
  id uuid primary key default gen_random_uuid(),
  release_version text not null unique,
  payload jsonb not null check (jsonb_typeof(payload) = 'object'),
  status text not null default 'draft' check (status in ('draft','published','withdrawn')),
  approved_by uuid references app_private.profiles(id),
  approved_at timestamptz,
  published_at timestamptz,
  created_at timestamptz not null default now(),
  check ((status <> 'published') or (approved_by is not null and approved_at is not null and published_at is not null))
);
create index public_release_current_idx on app_private.public_release_snapshots(status, published_at desc);

-- Every operational table is RLS-enabled and inaccessible to browser roles.
do $$
declare t record;
begin
  for t in
    select tablename from pg_tables where schemaname = 'app_private'
  loop
    execute format('alter table app_private.%I enable row level security', t.tablename);
    execute format('revoke all on table app_private.%I from public, anon, authenticated', t.tablename);
    execute format('grant all on table app_private.%I to service_role', t.tablename);
  end loop;
end $$;

revoke all on all sequences in schema app_private from public, anon, authenticated;
grant usage, select on all sequences in schema app_private to service_role;

create or replace function app_private.set_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

do $$
declare t text;
begin
  foreach t in array array['profiles','communities','boreholes','work_orders','deployments','resources']
  loop
    execute format('create trigger set_updated_at before update on app_private.%I for each row execute function app_private.set_updated_at()', t);
  end loop;
end $$;

-- Safe identity check: caller can only test their own authenticated identity.
create or replace function public.is_current_user_admin()
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (
    select 1 from app_private.profiles p
    where p.id = (select auth.uid())
      and p.role = 'administrator'
      and p.is_active = true
  );
$$;
revoke all on function public.is_current_user_admin() from public, anon;
grant execute on function public.is_current_user_admin() to authenticated;

-- Public endpoint returns only the latest explicitly approved payload.
create or replace function public.get_current_public_release()
returns jsonb
language sql
stable
security definer
set search_path = ''
as $$
  select s.payload
  from app_private.public_release_snapshots s
  where s.status = 'published'
    and s.approved_by is not null
    and s.approved_at is not null
    and s.published_at is not null
  order by s.published_at desc
  limit 1;
$$;
revoke all on function public.get_current_public_release() from public;
grant execute on function public.get_current_public_release() to anon, authenticated;

commit;
