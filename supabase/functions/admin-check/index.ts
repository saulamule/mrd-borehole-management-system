import { createClient } from "npm:@supabase/supabase-js@2";

const allowedOrigins = (Deno.env.get("PORTAL_ALLOWED_ORIGINS") ?? "")
  .split(",")
  .map((origin) => origin.trim())
  .filter(Boolean);

function originAllowed(req: Request): boolean {
  const origin = req.headers.get("Origin");
  return !origin || allowedOrigins.includes(origin);
}

function corsHeaders(req: Request): Record<string, string> {
  const headers: Record<string, string> = {
    "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
    "Access-Control-Allow-Methods": "GET, OPTIONS",
    "Vary": "Origin",
  };
  const origin = req.headers.get("Origin");
  if (origin && allowedOrigins.includes(origin)) headers["Access-Control-Allow-Origin"] = origin;
  return headers;
}

Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") {
    if (!originAllowed(req)) return new Response("Origin not allowed", { status: 403 });
    return new Response("ok", { headers: corsHeaders(req) });
  }
  if (!originAllowed(req)) {
    return Response.json({ error: "Origin not allowed" }, { status: 403 });
  }
  if (req.method !== "GET") {
    return Response.json({ error: "Method not allowed" }, { status: 405, headers: corsHeaders(req) });
  }

  const url = Deno.env.get("SUPABASE_URL");
  const anonKey = Deno.env.get("SUPABASE_ANON_KEY");
  const authHeader = req.headers.get("Authorization");
  if (!url || !anonKey || !authHeader) {
    return Response.json({ error: "Authentication required" }, { status: 401, headers: corsHeaders(req) });
  }

  const supabase = createClient(url, anonKey, {
    global: { headers: { Authorization: authHeader } },
    auth: { persistSession: false, autoRefreshToken: false },
  });
  const { data: userData, error: userError } = await supabase.auth.getUser();
  if (userError || !userData.user) {
    return Response.json({ error: "Invalid session" }, { status: 401, headers: corsHeaders(req) });
  }

  const { data: isAdmin, error } = await supabase.rpc("is_current_user_admin");
  if (error || isAdmin !== true) {
    return Response.json({ error: "Administrator access required" }, { status: 403, headers: corsHeaders(req) });
  }
  return Response.json({ authenticated: true, role: "administrator" }, { headers: corsHeaders(req) });
});
