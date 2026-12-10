import { createClient } from "https://esm.sh/@supabase/supabase-js@2.95.0";
import { SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY } from "../supabase-config.js";

const byId = (id) => document.getElementById(id);
const status = byId("connection-status");
const message = byId("auth-message");
const form = byId("login-form");
const loginButton = byId("login-button");
const logoutButton = byId("logout-button");
const workspace = byId("operations");

function setMessage(value, success = false) {
  message.textContent = value;
  message.classList.toggle("success", success);
}
function showWorkspace(visible) {
  workspace.classList.toggle("hidden", !visible);
  form.classList.toggle("hidden", visible);
  logoutButton.classList.toggle("hidden", !visible);
}
const configured = typeof SUPABASE_URL === "string" &&
  SUPABASE_URL.startsWith("https://") &&
  !SUPABASE_URL.includes("YOUR_PROJECT_REF") &&
  typeof SUPABASE_PUBLISHABLE_KEY === "string" &&
  SUPABASE_PUBLISHABLE_KEY.length > 20 &&
  !SUPABASE_PUBLISHABLE_KEY.includes("YOUR_SUPABASE");

if (!configured) {
  status.textContent = "Backend not configured";
  loginButton.disabled = true;
  setMessage("Supabase connection details have not been configured. Sign-in is disabled.");
} else {
  const supabase = createClient(SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, {
    auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true },
  });
  status.textContent = "Authentication service configured";

  async function verifyAdministrator() {
    const { data, error } = await supabase.functions.invoke("admin-check", { method: "GET" });
    if (error || data?.authenticated !== true || data?.role !== "administrator") {
      showWorkspace(false);
      setMessage("This account is not authorised for the MRD administrator workspace.");
      await supabase.auth.signOut();
      return false;
    }
    showWorkspace(true);
    setMessage("Administrator identity verified. Operational editing is not enabled in this build.", true);
    return true;
  }

  const { data: sessionData } = await supabase.auth.getSession();
  if (sessionData.session) await verifyAdministrator();
  supabase.auth.onAuthStateChange((event, session) => {
    if (event === "SIGNED_OUT" || !session) showWorkspace(false);
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    loginButton.disabled = true;
    setMessage("Checking credentials…");
    const email = byId("email").value.trim();
    const password = byId("password").value;
    const { error } = await supabase.auth.signInWithPassword({ email, password });
    if (error) {
      setMessage("Sign-in failed. Check your credentials or contact the MRD system administrator.");
      loginButton.disabled = false;
      return;
    }
    const authorised = await verifyAdministrator();
    if (!authorised) loginButton.disabled = false;
  });

  logoutButton.addEventListener("click", async () => {
    await supabase.auth.signOut();
    showWorkspace(false);
    setMessage("You have been signed out.");
    loginButton.disabled = false;
  });
}
