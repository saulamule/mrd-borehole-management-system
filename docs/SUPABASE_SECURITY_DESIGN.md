# Supabase security and environment decision record

## Confirmed architecture

- Backend: Supabase PostgreSQL + Supabase Auth + Edge Functions.
- Visibility: split public information website and private operations portal.
- Initial access: one designated MRD administrator.
- Repository: public GitHub source repository; production operational data must not be committed there.
- Existing Google Drive integration: read-only source ingestion during transition.

## Hosting region decision

**Selected target region: Oceania (Sydney), AWS `ap-southeast-2`.** This records the user's direction for the MRD project and is the region to select when the MRD-owned Supabase project is provisioned.

Supabase lists Sydney as a specific AWS region. The selected region determines the location of the primary Postgres database, Auth service and Storage origin. Supabase also documents processing outside the selected region for certain platform operations, including account and billing information, support access, telemetry/logs and global content delivery. Region selection is therefore not, by itself, a complete data-residency guarantee.

Before production data is loaded, MRD ICT/security and the project owner must still confirm:
1. Formal authority to host the relevant operational and community data in an overseas cloud service.
2. Which data classes may be hosted in Supabase.
3. Acceptable hosting and processing jurisdictions, including support, logs, backups and storage delivery.
4. Contractual terms, DPA, subprocessors and any required government security review.
5. Backup retention, recovery point objective (RPO), recovery time objective (RTO), and data deletion/retention requirements.

Do not create the production project or import operational data until these remaining approvals and controls are recorded. Supabase project regions cannot be changed in place; changing region later requires creating a new project and migrating.

## Split-publication controls

Public:
- Aggregated national/divisional statistics after approval.
- General drought programme updates and approved community assistance information.
- Sanitised reports and maps with coordinates generalised or removed where required.

Private:
- Exact borehole and community coordinates unless specifically cleared.
- Household/person-level counts or records where restricted.
- Staff names/contact details, team rosters and deployment movements.
- Vessel/vehicle movements, security-sensitive logistics, internal field notes and draft reports.
- Detailed procurement and supplier information where not approved for public release.

The public site reads only an explicitly approved JSON snapshot. It must not query private tables or include private source files in its static build.

## Technical controls

- Operational data is in the non-exposed `app_private` schema.
- RLS is enabled on all operational tables; browser roles have no direct table grants.
- Edge Functions must validate the Supabase user JWT and check the active administrator profile before privileged operations.
- Never expose `service_role` or secret keys in HTML, JavaScript bundles, GitHub Pages, repository files, client logs or screenshots.
- Use a publishable/anon key only for public-safe functions and Auth; it is not an authorisation substitute.
- Add MFA for administrators, secure session handling, audit logging, rate limits and monitored alerts before production.
- Edge Functions enforce an exact origin allowlist from the `PORTAL_ALLOWED_ORIGINS` secret. Set this to the approved public/private portal origins before deployment; do not use wildcard origins in production.
- Test anonymous, signed-in non-admin and administrator access separately.
- Back up Storage objects separately from database backups and perform restore drills.

## Initial administrator provisioning

1. Create the first Auth identity through the Supabase Dashboard after project approval.
2. Verify the person's identity through MRD's approved process.
3. Insert the Auth UUID, approved display name and administrator role into `app_private.profiles` using a controlled database session.
4. Enable MFA and verify access using the `admin-check` Edge Function.
5. Do not create a public self-registration flow.

## Data migration gate

No bulk import until:
- Master workbook ownership and authoritative field definitions are confirmed.
- Borehole asset identifiers and community keys are reconciled.
- Duplicate and invalid coordinate handling is approved.
- Field ownership/conflict rules prevent spreadsheet refreshes overwriting newer operational updates.
- Import batches are idempotent, auditable and reversible.
- A staging import has passed reconciliation against the existing dashboard.
