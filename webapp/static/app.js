const $ = (id) => document.getElementById(id);
const state = { files: [], selected: -1, busy: false, history: loadHistory() };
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
      const response = await fetch("/api/convert", { method: "POST", body: form });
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
  $("crumb").innerHTML = page === "history" ? 'LIBRARY <b>/</b> RECENT EXPORTS' : 'WORKSPACE <b>/</b> CONVERTER';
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
