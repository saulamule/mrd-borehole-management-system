# Administrator Guide — MRD Borehole Management System

## Repository and publication access

The GitHub repository and GitHub Pages website are public. Keep repository write/admin access limited to the designated administrator(s), use two-factor authentication, and do not store passwords, personal access tokens, service-account keys or other credentials in the repository.

The Google Drive source folder must remain restricted. The dedicated service account has Viewer access and the GitHub Actions workflow uses Workload Identity Federation with read-only Drive and Sheets API scopes.

## Official Google Drive sources

The scheduled sync reads these two source files from the dedicated Drive folder:

1. MRD operational master: MRD_El_Nino_Operational_Dashboard_Workbook.xlsx, worksheets Borehole Register, Personnel Plan, Team Deployment, Equipment & Materials, Transport Requirements and Reticulation Costing.
2. Purchasing materials: Copy of Draft ONE STAND PIPE MATERIAL LIST.xlsx, worksheet All Materials.

The two Excel workbooks are read directly from Drive. The master workbook replaces the former separate borehole register and Resources Required source. Do not rename the source files or worksheet tabs without updating the sync configuration.

## Updating source records

1. Open the source file in the restricted Google Drive folder.
2. Update the required values in the appropriate worksheet.
3. Keep the required column headings and worksheet names intact.
4. Allow the scheduled 5-minute sync to run, or start it manually from GitHub: **Actions → Sync MRD Dashboard from Google Drive → Run workflow**.
5. Review the workflow summary and validation results.

The service account reads the source files only. It does not edit or overwrite the Google Drive workbooks.

## Validation and failure handling

- The borehole register must contain the required headings and unique nonblank borehole identifiers where supplied.
- Missing or invalid coordinates are reported. Such records remain in the table but are not plotted.
- Material rows without an amount remain blank; the workflow does not invent supplier prices.
- A missing source file, changed worksheet layout, validation error or Google API failure stops the build.
- Failed builds do not replace the currently deployed dashboard.

## Supabase dashboard data connection

The Village Deployment tab reads approved fields from the Supabase view `public.village_deployments_public`, including optional latitude and longitude for green map markers. Configure these GitHub Actions repository variables so both the manual build and scheduled Google Drive build can inject the public connection details at build time:

- `SUPABASE_URL` — the MRD Supabase project URL.
- `SUPABASE_PUBLISHABLE_KEY` — the project's `sb_publishable_` key.

Location: **Repository Settings → Secrets and variables → Actions → Variables**.

The publishable key is intended for public client applications. Do not add a Supabase secret key or legacy service-role key to the website, repository source, or generated dashboard. The Supabase table must retain Row Level Security. Public browser access should be limited to the approved columns exposed by `village_deployments_public`; source remarks and administrative fields are not included in that view.

The site uses the existing Google Drive snapshot as a fallback if the Supabase request is unavailable. A successful build alone does not enable public website deployment; the separate MRD public-release approval gate still applies.

## Public-release approval

Because the repository and Pages website are public, the synchronisation workflow does not publish new source data by default.

Only after MRD approves the exact fields and figures for public release, set the repository Actions variable:

- Name: MRD_DASHBOARD_PUBLIC_RELEASE_APPROVED
- Value: true

Location: **Repository Settings → Secrets and variables → Actions → Variables**.

When this variable is not set to true, the workflow can read, validate and build the data in the temporary runner, but it skips the Pages artifact upload and deployment. When approval is enabled, the dashboard will automatically deploy after each successful sync.

Only the generated dashboard is published. The source Excel workbooks, Google Sheet and synced CSV/JSON workspace files are not committed to Git.

## Manual recovery

If a source layout changes, review the failed workflow log and restore the required column headings/worksheet names or update the sync script. Do not guess missing coordinates, quantities or supplier prices. The committed data files remain as fallback snapshots; the live sync writes fresh copies only inside the runner workspace.
