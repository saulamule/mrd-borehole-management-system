# Portal application foundation

The portal has separate public and administrator entry points:

- `portal/index.html`: public information site.
- `portal/admin/index.html`: private administrator sign-in and operational workspace shell.
- `portal/supabase-config.js`: browser-safe project URL and publishable key placeholders.

## Public site
- Calls the `public-release` Edge Function.
- Displays only the latest approved public snapshot.
- Renders the JSON payload as text, never as HTML.
- Does not load operational records or administrator authentication UI.

## Administrator portal
- Uses Supabase Auth password sign-in.
- Calls the `admin-check` Edge Function after sign-in and on restored sessions.
- Shows the operational workspace shell only when the backend confirms the active administrator role.
- No public registration or direct browser access to operational tables is implemented.

## Configure after project approval

1. Create the MRD-owned Supabase project in **Oceania (Sydney), AWS `ap-southeast-2`**.
2. Configure Authentication to allow only the designated administrator account; disable public sign-ups.
3. Copy the project URL and publishable key into `supabase-config.js`.
4. Set the Edge Function secret `PORTAL_ALLOWED_ORIGINS` to a comma-separated exact allowlist of the approved public-site and private-portal HTTPS origins. Include local development origins only in a non-production project.
5. Deploy the reviewed database migration and Edge Functions.
6. Configure approved Auth redirect URLs, enable MFA and verify the administrator account and public release endpoint.

Only the Supabase URL and publishable key belong in the browser configuration. Never put a secret key or `service_role` key in this directory, GitHub Pages, or browser code.

## Current limitations

- No live project is configured.
- No operational CRUD, map data, deployment editing, resource allocation or file upload is connected.
- The private modules are navigation/UI scaffolds, not operational forms.
- This directory is not the production GitHub Pages entry point.
