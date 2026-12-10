import { createClient } from "https://esm.sh/@supabase/supabase-js@2.95.0";
import { SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY } from "./supabase-config.js";

const byId = (id) => document.getElementById(id);
const statusEl = byId("connection-status");
const messageEl = byId("auth-message");
const publicReleaseEl = byId("public-release");
const loginForm = byId("login-form");
const loginButton = byId("login-button");
const logoutButton = byId("logout-button");
const operations = byId("operations");

const configured =
  typeof SUPABASE_URL === "string" &&
  SUPABASE_URL.startsWith("https://") &&
  !SUPABASE_URL.includes("YOUR_PROJECT_REF") &&
  typeof SUPABASE_PUBLISHABLE_KEY === "string" &&
  SUPABASE_PUBLISHABLE_KEY.length > 20 &&
  !SUPABASE_PUBLISHABLE_KEY.includes("YOUR_SUPABASE");

let supabase = null;

function setMessage(message, success = false) {
  messageEl.textContent = message;
  messageEl.classList.toggle("success", success);
}

function showAdministratorWorkspace(visible) {
  operations.classList.toggle("hidden", !visible);
  loginForm.classList.toggle("hidden", visible);
  logoutButton.classList.toggle("hidden", !visible);
}

async function verifyAdministrator() {
  const { data, error } = await supabase.functions.invoke("admin-check", { method: "GET" });
  if (error || data?.authenticated !== true || data?.role !== "administrator") {
    showAdministratorWorkspace(false);
    setMessage("This account is not authorised for the MRD administrator workspace.");
    await supabase.auth.signOut();
    return false;
  }
  showAdministratorWorkspace(true);
  setMessage("Administrator identity verified. Operational editing is not enabled in this build.", true);
  return true;
}

async function loadPublicRelease() {
  const { data, error } = await supabase.functions.invoke("public-release", { method: "GET" });
  if (error) {
    publicReleaseEl.textContent = "Approved public information is currently unavailable.";
    return;
  }
  if (data?.status !== "published" || !data?.data) {
    publicReleaseEl.textContent = "No approved public information release is currently available.";
    return;
  }
  publicReleaseEl.textContent = JSON.stringify(data.data, null, 2);
}

if (!configured) {
  statusEl.textContent = "Backend not configured";
  setMessage("Supabase connection details have not been configured. Sign-in is disabled.");
  loginButton.disabled = true;
  publicReleaseEl.textContent = "Connect the approved MRD Supabase project to load published information.";
} else {
  supabase = createClient(SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, {
    auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true },
  });
  statusEl.textContent = "Backend configured";
  await loadPublicRelease();

  const { data: sessionData } = await supabase.auth.getSession();
  if (sessionData.session) await verifyAdministrator();

  supabase.auth.onAuthStateChange((event, session) => {
    if (event === "SIGNED_OUT" || !session) showAdministratorWorkspace(false);
    if (event === "SIGNED_IN" && session) queueMicrotask(() => verifyAdministrator());
  });

  loginForm.addEventListener("submit", async (event) => {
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
    showAdministratorWorkspace(false);
    setMessage("You have been signed out.");
    loginButton.disabled = false;
  });
}
