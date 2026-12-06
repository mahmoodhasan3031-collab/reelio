// Reelio Bridge options page.

import {
  VERSION,
  KEYS,
  DEFAULT_SETTINGS,
  baseUrl,
  getHistory,
  getPending,
  getSettings,
  setSettings,
} from "../lib/shared.js";

const $ = (id) => document.getElementById(id);

const FIELDS = {
  host: () => $("host").value.trim() || "127.0.0.1",
  port: () => {
    const port = Number($("port").value) || 8765;
    return Math.min(65535, Math.max(1, Math.round(port)));
  },
  quality: () => $("quality").value,
  theme: () => $("theme").value,
  notify: () => $("notify").checked,
  overlay: () => $("overlay").checked,
  overlaySide: () => $("overlaySide").value,
  autoSendSites: () =>
    $("autoSendSites")
      .value.split(/\r?\n/)
      .map((line) => line.trim().toLowerCase())
      .filter(Boolean),
  siteRules: () => $("siteRules").value,
};

const EXTENSION_CONTEXT = Boolean(globalThis.chrome && chrome.runtime && chrome.runtime.id);

function toast(text, ok = true) {
  const el = $("toast");
  el.textContent = text;
  el.className = `toast show ${ok ? "ok" : "bad"}`;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => {
    el.className = "toast";
  }, 2600);
}

function setResult(el, text, tone) {
  el.textContent = text;
  el.className = `result${tone ? ` ${tone}` : ""}`;
}

function fill(settings) {
  $("host").value = settings.host || "127.0.0.1";
  $("port").value = settings.port || 8765;
  $("quality").value = settings.defaultQuality || "best";
  $("theme").value = settings.theme === "light" ? "light" : "dark";
  $("notify").checked = settings.notify !== false;
  $("overlay").checked = settings.overlay !== false;
  $("overlaySide").value = settings.overlaySide === "left" ? "left" : "right";
  $("autoSendSites").value = (settings.autoSendSites || []).join("\n");
  $("siteRules").value = settings.siteRules || "";
  $("version").textContent = `v${VERSION}`;
}

async function refreshData() {
  if (!EXTENSION_CONTEXT) return;
  const [pending, history] = await Promise.all([getPending(), getHistory()]);
  $("pendingInfo").textContent = pending.length
    ? `${pending.length} link(s) waiting`
    : "Queue is empty";
  if (!history.length) {
    $("historyInfo").textContent = "No recent sends";
  } else {
    const when = new Date(history[0].at);
    $("historyInfo").textContent = `Last send ${when.toLocaleString()} · ${history.length} in history`;
  }
}

async function save() {
  const patch = {};
  for (const [key, read] of Object.entries(FIELDS)) patch[key] = read();
  const next = await setSettings(patch);
  fill(next);
  toast("Settings saved");
}

async function testConnection() {
  const url = `${baseUrl({ host: FIELDS.host(), port: FIELDS.port() })}/status`;
  const result = $("testResult");
  setResult(result, "Testing…");
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 3000);
  try {
    const res = await fetch(url, { cache: "no-store", signal: controller.signal });
    if (!res.ok) {
      setResult(result, `Reelio answered with HTTP ${res.status}`, "bad");
      return;
    }
    const data = await res.json();
    const jobs = Array.isArray(data.jobs) ? data.jobs.length : 0;
    setResult(result, `Connected — ${jobs} job(s) in the app`, "ok");
  } catch {
    setResult(result, "Reelio is not running (or the port is wrong)", "bad");
  } finally {
    clearTimeout(timer);
  }
}

async function flushPending() {
  if (!EXTENSION_CONTEXT) return;
  await chrome.runtime.sendMessage({ type: "reelio:flush" });
  await refreshData();
  toast("Tried to send the waiting links");
}

async function clearPending() {
  if (!EXTENSION_CONTEXT) return;
  if (!confirm("Drop every waiting link?")) return;
  await chrome.runtime.sendMessage({ type: "reelio:clear-pending" });
  await refreshData();
  toast("Waiting links cleared");
}

async function resetAll() {
  if (!EXTENSION_CONTEXT) return;
  if (!confirm("Reset every Reelio Bridge setting, queued link and history?")) return;
  await chrome.runtime.sendMessage({ type: "reelio:reset" });
  fill(DEFAULT_SETTINGS);
  await refreshData();
  toast("Everything reset");
}

async function init() {
  if (!EXTENSION_CONTEXT) {
    setResult($("saveNote"), "Open this page from the Reelio extension.", "bad");
    return;
  }
  fill(await getSettings());
  await refreshData();

  $("btnSave").addEventListener("click", save);
  $("btnTest").addEventListener("click", testConnection);
  $("btnFlush").addEventListener("click", flushPending);
  $("btnClearPending").addEventListener("click", clearPending);
  $("btnReset").addEventListener("click", resetAll);

  $("theme").addEventListener("change", async () => {
    await setSettings({ theme: $("theme").value });
  });

  chrome.storage.onChanged.addListener((changes, area) => {
    if (area === "local" && (changes[KEYS.pending] || changes[KEYS.history])) {
      refreshData();
    }
  });
}

init();
