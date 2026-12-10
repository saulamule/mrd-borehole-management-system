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
  if (!url || !anonKey) {
    return Response.json({ error: "Service configuration unavailable" }, { status: 503, headers: corsHeaders(req) });
  }

  const supabase = createClient(url, anonKey, {
    auth: { persistSession: false, autoRefreshToken: false },
  });
  const { data, error } = await supabase.rpc("get_current_public_release");
  if (error) {
    return Response.json({ error: "Public information is temporarily unavailable" }, { status: 503, headers: corsHeaders(req) });
  }
  if (!data) {
    return Response.json({ status: "no_published_release", data: null }, { headers: corsHeaders(req) });
  }
  return Response.json({ status: "published", data }, {
    headers: { ...corsHeaders(req), "Cache-Control": "public, max-age=300, stale-while-revalidate=60" },
  });
});
