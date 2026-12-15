const $ = (id) => document.getElementById(id);
const state = { files: [], selected: -1, busy: false, history: loadHistory(), authClient: null, session: null, authMode: "signin", authEnabled: false };
const AUTH_REDIRECT_URL = "https://inkwell-web-pm57.onrender.com/";
const MAX_HISTORY = 12;

function loadHistory() {
  try { return JSON.parse(localStorage.getItem("inkwell-history") || "[]"); }
  catch { return []; }
}
function saveHistory() {
  try { localStorage.setItem("inkwell-history", JSON.stringify(state.history.slice(0, MAX_HISTORY))); }
  catch { toast("Browser storage is full. Exported file was still downloaded."); }
}
function toast(message) {
  const el = $("toast"); el.textContent = message; el.classList.add("show");
  clearTimeout(toast.timer); toast.timer = setTimeout(() => el.classList.remove("show"), 2600);
}
function sizeLabel(n) {
  if (n < 1024) return n + " B";
  if (n < 1024 * 1024) return (n / 1024).toFixed(1) + " KB";
  return (n / 1024 / 1024).toFixed(1) + " MB";
}
function safeName(name) { return name.replace(/[\\/:*?"<>|]+/g, "_").replace(/\s+/g, " ").trim() || "document"; }
function addFiles(fileList) {
  for (const file of fileList) {
    if (state.files.some(x => x.file.name === file.name && x.file.size === file.size && x.file.lastModified === file.lastModified)) continue;
    state.files.push({ file, status: "Waiting", markdown: "", error: "" });
  }
  renderQueue();
  $("file-input").value = "";
}
function renderQueue() {
  $("stat-queued").textContent = state.files.length;
  $("stat-done").textContent = state.files.filter(x => x.status === "Converted").length;
  $("queue-count").textContent = state.files.length;
  $("queue-list").innerHTML = "";
  if (!state.files.length) {
    $("queue-list").innerHTML = '<div class="empty-state"><div class="empty-symbol">▤</div><strong>Your workspace is clear</strong><span>Add a document to get started.</span></div>';
  } else {
    state.files.forEach((entry, index) => {
      const row = document.createElement("div");
      row.className = "queue-item" + (index === state.selected ? " selected" : "");
      const statusClass = entry.status === "Converted" ? "done" : entry.status === "Failed" ? "failed" : "";
      row.innerHTML = '<div class="file-glyph">▤</div><div class="file-info"><div class="file-name"></div><div class="file-detail"></div></div><div class="file-status ' + statusClass + '"></div>';
      row.querySelector(".file-name").textContent = entry.file.name;
      row.querySelector(".file-detail").textContent = sizeLabel(entry.file.size);
      row.querySelector(".file-status").textContent = entry.status;
      row.addEventListener("click", () => selectFile(index));
      $("queue-list").appendChild(row);
    });
  }
  $("convert-btn").disabled = state.busy || !state.files.some(x => x.status === "Waiting" || x.status === "Failed");
  $("clear-btn").disabled = state.busy || !state.files.length;
  $("copy-btn").disabled = state.selected < 0 || !state.files[state.selected]?.markdown;
  $("export-btn").disabled = state.selected < 0 || !state.files[state.selected]?.markdown;
}
function selectFile(index) {
  state.selected = index;
  const entry = state.files[index];
  $("preview").textContent = entry.markdown || (entry.error ? "Conversion failed\n\n" + entry.error : "This file is waiting to be converted.");
  $("preview-meta").innerHTML = entry.status === "Converted" ? 'LIVE PREVIEW <span>READY</span>' : 'LIVE PREVIEW <span>' + entry.status.toUpperCase() + '</span>';
  renderQueue();
}
async function convertQueue() {
  if (state.busy) return;
  const pending = state.files.map((x, i) => ({x, i})).filter(({x}) => x.status === "Waiting" || x.status === "Failed");
  if (!pending.length) return;
  state.busy = true; renderQueue();
  $("progress-fill").style.width = "0%";
  let finished = 0, successes = 0;
  for (const {x, i} of pending) {
    x.status = "Converting";
    $("progress-label").textContent = "Converting " + x.file.name;
    renderQueue();
    try {
      const form = new FormData(); form.append("file", x.file, x.file.name);
      const headers = state.session?.access_token ? { Authorization: "Bearer " + state.session.access_token } : {};
      const response = await fetch("/api/convert", { method: "POST", body: form, headers });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "Conversion failed.");
      x.markdown = payload.markdown; x.error = ""; x.status = "Converted"; successes++;
    } catch (err) {
      x.error = err.message || String(err); x.status = "Failed";
    }
    finished++;
    $("progress-fill").style.width = Math.round(finished / pending.length * 100) + "%";
    if (state.selected === i || state.selected < 0) selectFile(i); else renderQueue();
  }
  state.busy = false;
  $("progress-label").textContent = "Finished · " + successes + " converted · " + (finished - successes) + " failed";
  renderQueue();
  toast(successes + " of " + finished + " file(s) converted.");
}
function exportSelected() {
  const entry = state.files[state.selected];
  if (!entry?.markdown) return;
  const base = safeName(entry.file.name).replace(/\.[^.]+$/, "");
  const filename = $("keep-names").checked ? base + ".md" : "output.md";
  const blob = new Blob([entry.markdown], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a"); link.href = url; link.download = filename; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  state.history.unshift({ id: Date.now() + Math.random(), filename, source: entry.file.name, date: new Date().toLocaleString(), markdown: entry.markdown });
  state.history = state.history.slice(0, MAX_HISTORY); saveHistory();
  toast("Exported " + filename);
}
async function copySelected() {
  const entry = state.files[state.selected];
  if (!entry?.markdown) return;
  try { await navigator.clipboard.writeText(entry.markdown); toast("Markdown copied to clipboard."); }
  catch { toast("Clipboard access is unavailable in this browser."); }
}
function renderHistory() {
  const list = $("history-list"); list.innerHTML = "";
  if (!state.history.length) { list.innerHTML = '<div class="history-empty">No exports yet. Convert a document and export its Markdown to see it here.</div>'; return; }
  state.history.forEach((item, index) => {
    const row = document.createElement("div"); row.className = "history-row";
    const details = document.createElement("div");
    const name = document.createElement("div"); name.className = "history-name"; name.textContent = item.filename;
    const date = document.createElement("div"); date.className = "history-date"; date.textContent = item.source + " · " + item.date;
    details.append(name, date);
    const button = document.createElement("button"); button.className = "button button-small"; button.textContent = "Download again";
    button.addEventListener("click", () => {
      const blob = new Blob([item.markdown], {type:"text/markdown;charset=utf-8"});
      const url = URL.createObjectURL(blob); const a = document.createElement("a");
      a.href = url; a.download = item.filename; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
    });
    row.append(details, button); list.appendChild(row);
  });
}
function switchPage(page) {
  document.querySelectorAll(".nav-link").forEach(x => x.classList.toggle("active", x.dataset.page === page));
  $("converter-page").classList.toggle("hidden", page !== "converter");
  $("history-page").classList.toggle("hidden", page !== "history");
  $("about-page").classList.toggle("hidden", page !== "about");
  $("compress-page").classList.toggle("hidden", page !== "compress");
  $("crumb").innerHTML = page === "history" ? 'LIBRARY <b>/</b> RECENT EXPORTS' : page === "about" ? 'INKWELL <b>/</b> ABOUT' : page === "compress" ? 'FILE TOOLS <b>/</b> COMPRESSION' : 'WORKSPACE <b>/</b> CONVERTER';
  if (page === "history") renderHistory();
}

$("browse-btn").addEventListener("click", () => $("file-input").click());
$("dropzone").addEventListener("click", () => $("file-input").click());
$("dropzone").addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") $("file-input").click(); });
$("file-input").addEventListener("change", e => addFiles(e.target.files));
["dragenter","dragover"].forEach(type => $("dropzone").addEventListener(type, e => { e.preventDefault(); $("dropzone").classList.add("dragover"); }));
["dragleave","drop"].forEach(type => $("dropzone").addEventListener(type, e => { e.preventDefault(); $("dropzone").classList.remove("dragover"); }));
$("dropzone").addEventListener("drop", e => addFiles(e.dataTransfer.files));
$("convert-btn").addEventListener("click", convertQueue);
$("copy-btn").addEventListener("click", copySelected);
$("export-btn").addEventListener("click", exportSelected);
$("clear-btn").addEventListener("click", () => { state.files = []; state.selected = -1; $("preview").innerHTML = '<span class="placeholder">Your converted Markdown will appear here. Select a file from the queue to inspect its output.</span>'; $("progress-fill").style.width = "0%"; $("progress-label").textContent = "Ready when you are"; $("preview-meta").innerHTML = 'LIVE PREVIEW <span>MARKDOWN</span>'; renderQueue(); });
$("clear-history").addEventListener("click", () => { state.history = []; saveHistory(); renderHistory(); });
document.querySelectorAll(".nav-link").forEach(x => x.addEventListener("click", () => switchPage(x.dataset.page)));
renderQueue();

function showWorkspace() {
  $("auth-screen").classList.add("hidden");
  $("app-shell").classList.remove("hidden");
}
function showAuth() {
  $("app-shell").classList.add("hidden");
  $("auth-screen").classList.remove("hidden");
}
function setAuthMode(mode) {
  state.authMode = mode;
  const signup = mode === "signup";
  $("auth-title").textContent = signup ? "Create your space." : "Welcome back.";
  $("auth-subtitle").textContent = signup ? "A fresh workspace is one step away." : "Sign in to continue to Inkwell.";
  $("auth-submit").innerHTML = signup ? 'Create account <span>→</span>' : 'Sign in <span>→</span>';
  $("auth-toggle").textContent = signup ? "Already have an account? Sign in" : "Create an account";
  $("auth-password").autocomplete = signup ? "new-password" : "current-password";
}
async function initAuth() {
  try {
    const response = await fetch("/api/config");
    const config = await response.json();
    state.authEnabled = !!config.auth_enabled;
    if (state.authEnabled && window.supabase?.createClient) {
      state.authClient = window.supabase.createClient(config.supabase_url, config.supabase_anon_key);
      const { data } = await state.authClient.auth.getSession();
      state.session = data.session;
      if (state.session) showWorkspace();
      state.authClient.auth.onAuthStateChange((_event, session) => {
        state.session = session;
        if (session) showWorkspace();
        else if (state.authEnabled) showAuth();
      });
      $("guest-btn").classList.add("hidden");
      $("auth-note").textContent = "Your account is secured by Supabase authentication. Your exported files remain in this browser.";
    } else {
      $("auth-note").textContent = "Account sign-in is not connected yet. You can continue as a guest while the account system is being configured.";
      showAuth();
    }
  } catch {
    $("auth-note").textContent = "Could not load account settings. You can still continue as a guest.";
    showAuth();
  }
}
$("auth-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!state.authClient) {
    toast("Account sign-in is not configured yet. Continue as a guest for now.");
    return;
  }
  const email = $("auth-email").value.trim();
  const password = $("auth-password").value;
  $("auth-submit").disabled = true;
  try {
    const action = state.authMode === "signup"
      ? state.authClient.auth.signUp({ email, password, options: { emailRedirectTo: AUTH_REDIRECT_URL } })
      : state.authClient.auth.signInWithPassword({ email, password });
    const { data, error } = await action;
    if (error) throw error;
    if (state.authMode === "signup" && !data.session) {
      toast("Check your email to confirm your account, then sign in.");
      setAuthMode("signin");
    } else {
      state.session = data.session;
      showWorkspace();
      toast("Welcome to Inkwell.");
    }
  } catch (error) {
    toast(error.message || "Authentication failed.");
  } finally {
    $("auth-submit").disabled = false;
  }
});
$("auth-toggle").addEventListener("click", () => setAuthMode(state.authMode === "signin" ? "signup" : "signin"));
$("auth-reset").addEventListener("click", async () => {
  if (!state.authClient) return toast("Password recovery becomes available when account sign-in is configured.");
  const email = $("auth-email").value.trim();
  if (!email) return toast("Enter your email address first.");
  const { error } = await state.authClient.auth.resetPasswordForEmail(email, { redirectTo: AUTH_REDIRECT_URL });
  toast(error ? error.message : "Password reset email sent.");
});
$("guest-btn").addEventListener("click", () => showWorkspace());
$("auth-about").addEventListener("click", () => {
  showWorkspace();
  switchPage("about");
});
$("logout-btn").addEventListener("click", async () => {
  if (state.authClient && state.session) {
    const { error } = await state.authClient.auth.signOut();
    if (error) return toast(error.message);
  }
  state.session = null;
  showAuth();
});
initAuth();

let deferredInstallPrompt = null;
window.addEventListener("beforeinstallprompt", (event) => {
  event.preventDefault();
  deferredInstallPrompt = event;
  const installButton = $("install-app");
  if (installButton) installButton.classList.remove("hidden");
});
window.addEventListener("appinstalled", () => {
  deferredInstallPrompt = null;
  const installButton = $("install-app");
  if (installButton) installButton.classList.add("hidden");
  toast("Inkwell has been installed on this device.");
});
const installButton = $("install-app");
if (installButton) {
  installButton.addEventListener("click", async () => {
    if (!deferredInstallPrompt) {
      toast("To install Inkwell, use the install icon in your browser's address bar.");
      return;
    }
    deferredInstallPrompt.prompt();
    await deferredInstallPrompt.userChoice;
    deferredInstallPrompt = null;
    installButton.classList.add("hidden");
  });
}
if ("serviceWorker" in navigator && location.protocol.startsWith("http")) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/service-worker.js").catch((error) => {
      console.warn("Inkwell offline support could not be enabled:", error);
    });
  });
}

const compressionState = { files: [], busy: false };
function renderCompressionFiles() {
  $("compress-count").textContent = compressionState.files.length;
  $("compress-clear").disabled = compressionState.busy || !compressionState.files.length;
  $("compress-action").disabled = compressionState.busy || !compressionState.files.length;
  const list = $("compress-file-list");
  list.innerHTML = "";
  if (!compressionState.files.length) {
    list.innerHTML = '<div class="empty-state">No files selected yet.</div>';
    return;
  }
  compressionState.files.forEach((file, index) => {
    const row = document.createElement("div");
    row.className = "compress-file-row";
    row.innerHTML = '<div class="file-glyph">▤</div><div class="file-info"><div class="file-name"></div><div class="file-detail"></div></div><button class="remove-file" aria-label="Remove file">×</button>';
    row.querySelector(".file-name").textContent = file.name;
    row.querySelector(".file-detail").textContent = sizeLabel(file.size);
    row.querySelector(".remove-file").addEventListener("click", () => {
      compressionState.files.splice(index, 1);
      renderCompressionFiles();
    });
    list.appendChild(row);
  });
}
function addCompressionFiles(files) {
  for (const file of files) {
    if (!compressionState.files.some(existing => existing.name === file.name && existing.size === file.size && existing.lastModified === file.lastModified)) compressionState.files.push(file);
  }
  renderCompressionFiles();
  $("compress-input").value = "";
}
function showCompressionResult(original, compressed) {
  const saved = original > 0 ? (1 - compressed / original) * 100 : 0;
  $("ratio-value").innerHTML = Math.max(0, saved).toFixed(1) + '<span>%</span>';
  $("ratio-title").textContent = compressed < original ? "Space saved." : compressed === original ? "No size change." : "Archive is larger.";
  $("ratio-description").textContent = compressed < original
    ? "Your files are now " + saved.toFixed(1) + "% smaller in this archive."
    : "These files were already efficiently encoded, so the archive adds a little overhead. No original data was changed.";
  $("original-size").textContent = sizeLabel(original);
  $("compressed-size").textContent = sizeLabel(compressed);
  $("original-bar").style.width = "100%";
  $("compressed-bar").style.width = Math.min(100, compressed / Math.max(1, original) * 100) + "%";
}
async function runCompression() {
  if (compressionState.busy || !compressionState.files.length) return;
  compressionState.busy = true;
  renderCompressionFiles();
  $("compression-progress").classList.remove("hidden");
  $("compression-progress").textContent = "Building your archive…";
  try {
    const format = $("archive-format").value;
    const level = $("compression-level").value;
    const form = new FormData();
    compressionState.files.forEach(file => form.append("files", file, file.name));
    const headers = state.session?.access_token ? { Authorization: "Bearer " + state.session.access_token } : {};
    const response = await fetch("/api/compress?archive_format=" + encodeURIComponent(format) + "&level=" + encodeURIComponent(level), { method: "POST", body: form, headers });
    if (!response.ok) {
      let message = "Compression failed.";
      try { message = (await response.json()).detail || message; } catch {}
      throw new Error(message);
    }
    const blob = await response.blob();
    const original = compressionState.files.reduce((sum, file) => sum + file.size, 0);
    const filename = "Inkwell-Archive." + format;
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url; anchor.download = filename; anchor.click();
    setTimeout(() => URL.revokeObjectURL(url), 1500);
    showCompressionResult(original, blob.size);
    toast("Archive created and downloaded.");
    $("compression-progress").textContent = "Complete · " + filename;
  } catch (error) {
    $("compression-progress").textContent = "Could not create archive.";
    toast(error.message || "Compression failed.");
  } finally {
    compressionState.busy = false;
    renderCompressionFiles();
  }
}
$("compress-input").addEventListener("change", event => addCompressionFiles(event.target.files));
$("compress-dropzone").addEventListener("click", () => $("compress-input").click());
$("compress-dropzone").addEventListener("keydown", event => {
  if (event.key === "Enter" || event.key === " ") { event.preventDefault(); $("compress-input").click(); }
});
$("compress-dropzone").addEventListener("dragover", event => { event.preventDefault(); $("compress-dropzone").classList.add("dragover"); });
$("compress-dropzone").addEventListener("dragleave", () => $("compress-dropzone").classList.remove("dragover"));
$("compress-dropzone").addEventListener("drop", event => {
  event.preventDefault(); $("compress-dropzone").classList.remove("dragover");
  addCompressionFiles(event.dataTransfer.files);
});
$("compress-clear").addEventListener("click", () => { compressionState.files = []; renderCompressionFiles(); });
$("compress-action").addEventListener("click", runCompression);
renderCompressionFiles();
