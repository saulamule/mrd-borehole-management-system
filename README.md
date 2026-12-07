# MRD Borehole Management System — Stage 2

**Repository:** Public GitHub repository (website and repository content are publicly accessible)  
**Administration:** One designated administrator  
**Live source:** Restricted Google Drive folder containing the MRD operational master workbook and separate purchasing materials workbook.

This project provides a single-administrator workflow for maintaining the MRD unreticulated borehole register and generating a read-only GIS and operational dashboard.

## Contents
- `data/boreholes.csv` — fallback/bootstrap snapshot; the live sync rebuilds it from the master workbook in the temporary Actions workspace.
- `data/island_freshwater_strategy.csv` — reviewed Lau and Lomaiviti island freshwater screening, including priority and preferred source pathway.
- `dashboard_template.html` — responsive map and monitoring dashboard template.
- `generate_dashboard.py` — generates `docs/index.html` from the CSV.
- `validate_data.py` — checks required fields, duplicate IDs and coordinate quality.
- `docs/index.html` — current generated dashboard preview.
- `ADMIN_GUIDE.md` — register update and administration instructions.
- `.github/workflows/deploy-dashboard.yml` — validates and builds repository data; Pages publishing is approval-gated.
- `.github/workflows/google-drive-sync.yml` — scheduled read-only Google Drive synchronisation and approval-gated Pages deployment.
- `GOOGLE_DRIVE_SYNC_GUIDE.md` — setup, data-protection and publication instructions.
- `scripts/sync_google_sources.py` — imports the two selected workbooks into the temporary runner workspace.

## Current deployment status
The repository is public. **Public website deployment is intentionally not enabled yet** because the register includes borehole locations and coordinates. GitHub Pages sites are publicly available by default even when their source repository is private. Private Pages access control requires GitHub Enterprise Cloud. Confirm MRD data-release approval and the intended website visibility before enabling deployment.

Before enabling public deployment, confirm that MRD has approved the exact dashboard fields and figures for public release. Configure **Settings → Pages → Source → GitHub Actions**. See the official [GitHub Pages publishing documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).

## Update the source data
1. Open the restricted MRD Borehole Dashboard Data folder in Google Drive.
2. Update `MRD_El_Nino_Operational_Dashboard_Workbook_v2.xlsx` (Borehole Register, Team Deployment, Village Deployment, Equipment & Materials, Transport Requirements and Reticulation Costing), or the separate purchasing workbook (worksheet `All Materials`). The Personnel Plan worksheet is not imported or displayed in the dashboard.
3. The dashboard shows Village Deployment as a separate tab. Its tracker header is read from row 10; the Personnel Plan sheet is intentionally excluded.
4. Keep the source filenames, worksheet names and required column headings unchanged. The sync workflow reads the Excel workbooks directly; they do not need to be converted to Google Sheets.
5. The workflow runs every 5 minutes. To run it manually, open **Actions → Sync MRD Dashboard from Google Drive → Run workflow**.
6. Review the run result. Validation failures stop the build and leave the currently deployed dashboard unchanged.


## Island freshwater strategy
The dashboard includes an **Island Freshwater** view for 50 island and island-group entries across Lau and Lomaiviti. It separates:
- P1: natural freshwater source development and reticulation (with groundwater/spring-led and surface-water/spring-led pathways distinguished).
- P2: targeted hydrogeological investigation and hybrid supply assessment.
- P3: desalination feasibility with rainwater harvesting and storage.
- P4: confirmation of public-service need and ownership before general public investment.

The source evaluation is qualitative and contains no validated island centroid coordinates. The dashboard therefore displays a searchable strategy register and priority lists but does not plot assumed island locations. Update data/island_freshwater_strategy.csv only from a reviewed MRD evaluation; validated GIS coordinates can be added separately when available.

## Validation notes
The master workbook is the source of truth for borehole and operational planning data. Validation warnings are retained for review; missing identifiers and coordinates are not guessed or automatically corrected.

## Limitations
- GitHub Pages is static hosting, not a transactional database.
- The map basemap depends on external tile providers and internet/firewall access.
- In-page editing, approvals, user roles and photo uploads require a backend beyond GitHub Pages.
- Do not add passwords, access tokens, personal information or confidential field notes to the register.
