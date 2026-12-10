import { createClient } from "npm:@supabase/supabase-js@2";

const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "GET, OPTIONS",
};

Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: corsHeaders });
  if (req.method !== "GET") {
    return Response.json({ error: "Method not allowed" }, { status: 405, headers: corsHeaders });
  }

  const url = Deno.env.get("SUPABASE_URL");
  const anonKey = Deno.env.get("SUPABASE_ANON_KEY");
  if (!url || !anonKey) {
    return Response.json({ error: "Service configuration unavailable" }, { status: 503, headers: corsHeaders });
  }

  const supabase = createClient(url, anonKey, {
    auth: { persistSession: false, autoRefreshToken: false },
  });
  const { data, error } = await supabase.rpc("get_current_public_release");
  if (error) {
    return Response.json({ error: "Public information is temporarily unavailable" }, { status: 503, headers: corsHeaders });
  }
  if (!data) {
    return Response.json({ status: "no_published_release", data: null }, { headers: corsHeaders });
  }
  return Response.json({ status: "published", data }, {
    headers: { ...corsHeaders, "Cache-Control": "public, max-age=300, stale-while-revalidate=60" },
  });
});
