# Supabase backend foundation

This directory contains the initial database security boundary for the MRD Borehole & Drought Response Portal.

## Important status

- **Target project region selected: Oceania (Sydney), AWS `ap-southeast-2`.**
- This is a region decision only. It does not provision a Supabase project or constitute a substitute for MRD's formal cloud-hosting, data-classification and cross-border processing approvals.
- This migration is committed as source code only. It has **not** been applied to a Supabase project.
- No Supabase project, organisation, billing plan or credentials have been provisioned.
- Do not place production data into a project until MRD approves cloud hosting, data classification, overseas processing, retention and access arrangements.
- All operational tables live in the non-exposed `app_private` schema. Browser roles receive no table grants.
- Server-side functions must authenticate users and enforce the profile role before performing privileged actions.
- Public pages can retrieve only the latest separately approved payload through `public.get_current_public_release()`.

## Apply later

1. Create an MRD-owned Supabase organisation/project after the remaining data-residency and security approvals.
2. Select **Oceania (Sydney) — `ap-southeast-2`** when creating the project. Supabase project regions cannot be changed in place; a later move requires a new project and migration.
3. Review the DPA, subprocessors, support/logging and global CDN processing, and agree retention and recovery requirements.
4. Install the Supabase CLI and link the approved project.
5. Set the Edge Function secret `PORTAL_ALLOWED_ORIGINS` to a comma-separated exact allowlist of the approved public-site and private-portal HTTPS origins. Include local development origins only in a non-production project.
6. Review the migration with MRD ICT/security and database administration.
7. Apply with `supabase db push` only after written approval.
8. Create the first Auth user in the Supabase Dashboard, then insert that user's UUID into `app_private.profiles` with the administrator role using a controlled, audited procedure.
9. Test anonymous access, authenticated non-admin access, administrator functions, backup and restore before loading any operational records.

## Security model

- `app_private` is not an exposed API schema.
- All operational tables have RLS enabled and grants revoked from `anon`, `authenticated` and `public`.
- Only `service_role` has database grants; this role bypasses RLS and must never be used in a browser.
- Edge Functions using a service key must verify the caller's JWT and check `public.is_current_user_admin()` before any privileged operation.
- The public release function returns only a reviewed JSON payload from a distinct publication table.
- Never publish raw borehole coordinates, personnel details, deployment movements, private field notes or household-level records without explicit release approval.

## Data integration

The existing Google Drive sync remains read-only and unchanged. The private `import_rows` staging table preserves each source row as raw JSON alongside validation results before any operational table is changed. Run `python scripts/validate_borehole_import.py data/boreholes.csv --report borehole_import_validation.csv` as the first pre-import check. The validator is read-only: it does not repair coordinates or import records, and it blocks readiness when a row has errors or unresolved source-field mapping warnings. Review the report, map source workbook columns to stable identifiers, define field ownership and conflict rules, retain import batch lineage, and test idempotency. Do not overwrite newer field updates with a stale workbook refresh.

## Backups

Choose a plan and recovery objective approved by MRD. Supabase daily backup coverage and retention vary by plan; Storage objects need separate backup treatment. Maintain an independent export/restore procedure and test it.
