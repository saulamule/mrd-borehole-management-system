# MRD Borehole & Drought Response Portal
## Implementation architecture — foundation release

**Repository:** `saulamule/mrd-borehole-management-system`  
**Working branch:** `feature/integrated-portal-foundation`  
**Confirmed decision (10 December 2026):** Supabase PostgreSQL/Auth/Edge Functions for the backend; split public information website and private operational portal; initial access restricted to one designated MRD administrator. **Target Supabase region selected: Oceania (Sydney), AWS `ap-southeast-2`.**

**Status:** Security schema and endpoint scaffolds committed for review. The target region is recorded, but no live Supabase project has been provisioned and no migration has been applied. Formal MRD cloud/data approval and cross-border processing review remain pre-production gates.

## 1. Objectives

Evolve the existing MRD borehole dashboard into an integrated operational portal covering:
- Borehole assets, pump testing, flushing, repairs, reticulation and maintenance.
- Drought response, community water status, water carting and bottled-water support.
- Field deployments, team assignments, progress updates and operational movements.
- Personnel, equipment, transport, vessels, fuel and materials.
- GIS mapping, management reporting and situation updates.

The current dashboard, data-validation scripts, GIS layers and Google Drive synchronisation are retained as the existing operational foundation. This is an incremental upgrade, not a replacement rebuild.

## 2. Existing repository baseline

The main branch currently contains:
- `dashboard_template.html` and `generate_dashboard.py`: generated, responsive static dashboard.
- `data/boreholes.csv`, purchasing/material data and island freshwater strategy.
- GIS GeoJSON layers and community water-status data.
- Google Drive read-only synchronisation using GitHub Actions and Workload Identity Federation.
- Validation scripts and a GitHub Pages workflow.

The existing source workbook remains the source of truth for its current operational registers. The sync workflow runs on a five-minute schedule (subject to GitHub Actions scheduling delays) and builds data in the runner workspace.

## 3. Target architecture

### Presentation layer
- Separate static entry points: `portal/index.html` for public approved information and `portal/admin/index.html` for the restricted administrator workspace shell. Production hosting and domain separation remain subject to MRD release approval.
- GitHub Pages may host only the public approved information site; the private operational interface must be hosted behind an approved access boundary and must not rely on hidden client-side navigation as its security control.
- Responsive web UI for desktop, tablet and mobile.
- Leaflet for map rendering and Chart.js (or an equivalent maintained chart library) for analytics.
- Public and authenticated areas must be separated. The public site must never contain restricted operational records.

### Application and identity layer
- Supabase Auth for authenticated user identity.
- Supabase Postgres as the operational system of record for new transactional records.
- Supabase project target region: **Oceania (Sydney), AWS `ap-southeast-2`**.
- Supabase Row Level Security (RLS) on every exposed table, with explicit policies and tests.
- Supabase Edge Functions or a trusted server-side service for privileged integration, validation and scheduled ingestion.
- Keep privileged keys and Google credentials server-side only. Never put a service-role/secret key in browser code, static files, Git history or public Actions logs.

### Data integration layer
- Retain the existing Google Drive read-only source ingestion while it remains the approved source for current workbooks.
- Introduce controlled, idempotent ingestion into the database only after field mapping, unique keys, reconciliation rules and audit requirements are agreed.
- Do not silently overwrite field-entered operational updates with spreadsheet refreshes. Define source ownership and conflict rules for every field.
- Preserve source workbook identifiers, source timestamps, import batch IDs and validation outcomes.

### GIS layer
- Retain reviewed GeoJSON/GIS layers as inputs.
- Store validated coordinates in restricted tables where precise site locations are operationally sensitive.
- Publish only approved generalised locations or aggregate statistics to the public map.
- Never invent missing coordinates or publish raw coordinates before MRD data-release approval.

## 4. Functional modules

1. **Executive Overview** — approved national/divisional KPIs, progress, urgent gaps and reporting period.
2. **Borehole Register** — unique asset ID, location, coordinates, construction details, yield, pump-test results, functionality, reticulation and maintenance history.
3. **Drought & Community Water Needs** — community, household/population fields where approved, water status, urgency, source reliability, water carting and bottled-water requirements.
4. **Field Deployments** — team, agency, assigned sites, lead officer, planned/actual dates, status, work completed, constraints and evidence.
5. **Resources & Logistics** — personnel, vehicles, vessels, fuel, equipment, materials, stock, dispatch and return records.
6. **GIS Operations Map** — boreholes, communities, water status, teams and work progress with role-appropriate layers.
7. **Reports & Situation Updates** — daily/weekly reports, divisional summaries, exportable PDF/CSV and audit trail.
8. **Administration** — users, permissions, reference data, import monitoring and audit logs.

## 5. Core data model (initial proposal)

- `profiles`: auth user, display name, agency, role, active status.
- `divisions`, `provinces`, `tikina`, `communities`: controlled geographic reference data.
- `boreholes`: stable borehole asset register.
- `borehole_assessments`: dated inspection, pump test, water quality and functionality observations.
- `work_orders`: flushing, repair, pump replacement, reticulation and construction tasks.
- `deployments`: deployment header, dates, agency and operational status.
- `deployment_teams`, `deployment_sites`, `deployment_updates`: team composition, assigned locations and progress history.
- `resources`, `resource_allocations`, `stock_movements`: equipment, transport and materials.
- `community_water_assessments`: dated water status and assessed needs.
- `water_deliveries`: water carting/bottled-water delivery records and quantities.
- `import_batches`, `import_rows`: source lineage, validation and reconciliation.
- `audit_events`: who changed what and when.

Use UUID primary keys for application records, stable human-readable asset IDs where available, foreign keys, timestamps, units on all quantities, and explicit status enums/reference tables. Avoid embedding multiple operational concepts in free-text fields.

## 6. Access model

Initial deployment remains single-administrator as previously specified. The schema should allow later expansion to:
- Administrator: full configuration and user management.
- Operations manager: approve and coordinate operational records.
- Field officer: update assigned deployments and assessments.
- Read-only partner: view specifically authorised information.

Do not create partner accounts or expose operational modules until MRD authorises the access model. Public users see only the public-release dataset.

## 7. Security and publication controls

The repository is public and GitHub Pages is public. A public Pages site is not a secure location for private operational data. The existing `MRD_DASHBOARD_PUBLIC_RELEASE_APPROVED` publication gate must remain in force.

Before any new website is published:
1. Complete a data classification and MRD release review.
2. Separate public aggregate data from restricted coordinates, personnel, movements and field notes.
3. Enable RLS and test SELECT/INSERT/UPDATE/DELETE policies for anonymous and authenticated users.
4. Confirm that no credentials, personal information or restricted source workbooks are committed.
5. Run validation, build and browser checks.
6. Obtain explicit approval before enabling Pages publication.

The current public dashboard and its existing publication controls must not be weakened during development.

## 8. Delivery sequence

### Stage A — foundation (this branch)
- Record architecture and security boundaries.
- Add separate non-operational public and administrator interface shells without changing the current dashboard generator or production site.
- Preserve the main branch and current publication gate.

### Stage B — front-end migration
- Convert existing dashboard sections into reusable portal modules.
- Retain the existing generated dashboard as a baseline/reference during migration.
- Add responsive navigation, filters, status views and accessible forms.

### Stage C — database and authentication
- Provision the MRD-owned Supabase project in Sydney (`ap-southeast-2`) only after the remaining cloud-hosting, data-classification and cross-border processing approvals are recorded.
- Apply version-controlled SQL migrations, RLS policies and database tests.
- Implement sign-in and role-aware routes.

### Stage D — integration and operational workflows
- Map the current master workbook and GIS files to the data model.
- Implement controlled imports, reconciliation, audit logs and field update workflows.
- Add deployment status transitions and resource allocation workflows.

### Stage E — assurance and release
- Test data integrity, access boundaries, map accuracy, mobile usability, backups and recovery.
- Complete MRD review and approval.
- Publish only the approved public site; keep restricted functions behind authenticated backend services.

## 9. Remaining approvals and design decisions

- MRD confirmation of cloud hosting and permitted data classes.
- Review of cross-border processing, DPA, subprocessors, support/logging and global CDN implications.
- Approved retention, backup, audit and recovery requirements.
- Which fields are public, restricted to MRD, or shareable with NDRMO/RFMF/WAF and other partners.
- Whether Google Drive remains the master for each existing register or ownership moves to the portal.

## 10. Non-goals for this foundation commit

This foundation does not claim to provide live authentication, database persistence, real-time field updates, or a deployed production portal. Those require a provisioned backend, tested access policies, data mapping and MRD approval.
