import { createClient } from "https://esm.sh/@supabase/supabase-js@2.95.0";
import { SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY } from "./supabase-config.js";

const status = document.getElementById("connection-status");
const output = document.getElementById("public-release");
const configured = typeof SUPABASE_URL === "string" &&
  SUPABASE_URL.startsWith("https://") &&
  !SUPABASE_URL.includes("YOUR_PROJECT_REF") &&
  typeof SUPABASE_PUBLISHABLE_KEY === "string" &&
  SUPABASE_PUBLISHABLE_KEY.length > 20 &&
  !SUPABASE_PUBLISHABLE_KEY.includes("YOUR_SUPABASE");

if (!configured) {
  status.textContent = "Backend not configured";
  output.textContent = "Connect the approved MRD Supabase project to load public information.";
} else {
  const supabase = createClient(SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, {
    auth: { persistSession: false, autoRefreshToken: false },
  });
  status.textContent = "Public feed connected";
  const { data, error } = await supabase.functions.invoke("public-release", { method: "GET" });
  if (error) output.textContent = "Approved public information is currently unavailable.";
  else if (data?.status !== "published" || !data?.data) output.textContent = "No approved public information release is currently available.";
  else output.textContent = JSON.stringify(data.data, null, 2);
}
