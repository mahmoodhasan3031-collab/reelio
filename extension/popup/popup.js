// Reelio popup: scans the active tab, lets the user pick media, sends it to
// the app, and shows the live queue. Falls back to a demo view when opened
// outside an extension context (useful for design previews).

import {
  MSG,
  QUALITIES,
  KIND_LABELS,
  getSettings,
  hostOf,
  fileName,
  humanBytes,
} from "../lib/shared.js";

const DEMO = !(globalThis.chrome && chrome.runtime && chrome.runtime.id);

const $ = (id) => document.getElementById(id);

const state = {
  tab: null,
  tabMode: "media",
  items: [],
  selected: new Set(),
  settings: null,
  online: false,
  jobs: [],
  pending: [],
  history: [],
  appVersion: "",
  busy: false,
  timer: null,
};

const SHORT_KIND = {
  page: "PAGE",
  video: "VID",
  audio: "AUD",
  stream: "HLS",
  image: "IMG",
  archive: "ZIP",
  document: "DOC",
  program: "EXE",
  link: "LINK",
};

function toast(text, ok = true) {
  const el = $("toast");
  el.textContent = text;
  el.className = `toast show ${ok ? "ok" : "bad"}`;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => {
    el.className = "toast";
  }, 2400);
}

function sendMessage(message) {
  return new Promise((resolve) => {
    try {
      chrome.runtime.sendMessage(message, (res) => {
        if (chrome.runtime.lastError) {
          resolve({ ok: false, error: chrome.runtime.lastError.message });
          return;
        }
        resolve(res || { ok: false });
      });
    } catch (err) {
      resolve({ ok: false, error: String(err) });
    }
  });
}

// ---- state loading ------------------------------------------------------

async function loadState() {
  if (DEMO) return;
  const res = await sendMessage({ type: MSG.state });
  if (!res || !res.ok) {
    state.online = false;
    return;
  }
  state.settings = res.settings;
  state.online = res.online;
  state.jobs = res.jobs || [];
  state.pending = res.pending || [];
  state.history = res.history || [];
  state.appVersion = res.appVersion || "";
  document.body.dataset.theme = res.settings.theme === "light" ? "light" : "dark";
  fillQualities(res.qualities || QUALITIES);
}

function fillQualities(qualities) {
  const select = $("quality");
  if (select.options.length === qualities.length) return;
  select.innerHTML = "";
  qualities.forEach((q) => {
    const option = document.createElement("option");
    option.value = q.value;
    option.textContent = q.label;
    select.appendChild(option);
  });
  const preferred = (state.settings && state.settings.defaultQuality) || "best";
  select.value = preferred;
}

async function scanTab() {
  if (DEMO) return;
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  state.tab = tab || null;
  if (!tab || !/^https?:\/\//i.test(tab.url || "")) {
    state.items = [];
    return;
  }
  let res;
  try {
    res = await chrome.tabs.sendMessage(tab.id, { type: MSG.scan });
  } catch {
    try {
      await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ["content.js"] });
      res = await chrome.tabs.sendMessage(tab.id, { type: MSG.scan });
    } catch {
      res = null;
    }
  }
  state.items = (res && res.items) || [];
  state.selected = new Set(
    state.items.filter((item) => item.kind !== "image").slice(0, 12).map((item) => item.url)
  );
  $("pageTitle").textContent = (res && res.title) || tab.title || "Untitled page";
  $("pageHost").textContent = (res && res.host) || hostOf(tab.url);
}

// ---- rendering ----------------------------------------------------------

function renderMedia() {
  const list = $("mediaList");
  list.innerHTML = "";
  const fragment = document.createDocumentFragment();

  state.items.forEach((item) => {
    const li = document.createElement("li");
    li.className = `row${state.selected.has(item.url) ? " selected" : ""}`;
    li.dataset.url = item.url;

    const check = document.createElement("input");
    check.type = "checkbox";
    check.checked = state.selected.has(item.url);
    check.addEventListener("click", (event) => event.stopPropagation());
    check.addEventListener("change", () => {
      if (check.checked) state.selected.add(item.url);
      else state.selected.delete(item.url);
      li.classList.toggle("selected", check.checked);
      updateCounts();
    });

    const kind = document.createElement("span");
    kind.className = `kind ${item.kind}`;
    kind.textContent = SHORT_KIND[item.kind] || "LINK";

    const meta = document.createElement("div");
    meta.className = "meta";
    const label = document.createElement("div");
    label.className = "label";
    label.textContent = item.label || fileName(item.url);
    label.title = item.url;
    const sub = document.createElement("div");
    sub.className = "sub";
    sub.textContent = [KIND_LABELS[item.kind] || item.kind, item.meta, hostOf(item.url)]
      .filter(Boolean)
      .join(" · ");
    meta.append(label, sub);

    li.append(check, kind, meta);
    li.addEventListener("click", () => {
      check.checked = !check.checked;
      check.dispatchEvent(new Event("change"));
    });
    fragment.appendChild(li);
  });

  list.appendChild(fragment);
  $("mediaEmpty").classList.toggle("hidden", state.items.length > 0);
  $("checkAll").checked =
    state.items.length > 0 && state.selected.size === state.items.length;
  updateCounts();
}

function updateCounts() {
  $("mediaCount").textContent = String(state.items.length);
  $("queueCount").textContent = String(state.jobs.length);
  $("btnSend").textContent = state.selected.size ? `Send ${state.selected.size}` : "Send";
  $("btnSend").disabled = state.selected.size === 0;
}

function renderQueue() {
  const list = $("queueList");
  list.innerHTML = "";
  let totalSpeed = 0;
  const fragment = document.createDocumentFragment();

  state.jobs.forEach((job) => {
    const total = Number(job.total) || 0;
    const done = Number(job.done) || 0;
    const pct = job.status === "done" ? 100 : total > 0 ? Math.round((done * 100) / total) : 0;
    const speed = Number(job.speed) || 0;
    if (job.status === "running") totalSpeed += speed;

    const li = document.createElement("li");
    li.className = "job";

    const top = document.createElement("div");
    top.className = "job-top";
    const name = document.createElement("div");
    name.className = "job-name";
    name.textContent = fileName(job.dest || job.url);
    name.title = job.url;
    const chip = document.createElement("span");
    chip.className = `chip ${job.status}`;
    chip.textContent = job.status;
    top.append(name, chip);

    const bar = document.createElement("div");
    bar.className = "bar";
    const fill = document.createElement("i");
    fill.style.width = `${pct}%`;
    bar.appendChild(fill);

    const sub = document.createElement("div");
    sub.className = "job-sub";
    const left = document.createElement("span");
    left.textContent = `${pct}%${job.size_str ? ` of ${job.size_str}` : ""}`;
    const right = document.createElement("span");
    right.textContent =
      job.status === "running" && speed > 0
        ? `${(speed / 1048576).toFixed(1)} MB/s${job.time_left ? ` · ${job.time_left}` : ""}`
        : job.time_left || humanBytes(done);
    sub.append(left, right);

    li.append(top, bar, sub);
    fragment.appendChild(li);
  });

  list.appendChild(fragment);
  $("queueEmpty").classList.toggle("hidden", state.jobs.length > 0);
  $("queueSpeed").textContent = totalSpeed > 0 ? `${(totalSpeed / 1048576).toFixed(1)} MB/s` : "—";
  $("queueCount").textContent = String(state.jobs.length);

  const pendingBox = $("pendingBox");
  pendingBox.classList.toggle("hidden", state.pending.length === 0);
  $("pendingCount").textContent = String(state.pending.length);
  $("appVersion").textContent = state.online
    ? `Reelio app${state.appVersion ? ` v${state.appVersion}` : ""} connected`
    : "Reelio app not running";
}

function renderConnection() {
  const conn = $("conn");
  conn.classList.toggle("online", state.online);
  conn.classList.toggle("offline", !state.online);
  $("connText").textContent = state.online ? "Connected" : "Offline";
  $("offline").classList.toggle("hidden", state.online);
}

function renderAll() {
  renderConnection();
  renderMedia();
  renderQueue();
}

// ---- actions ------------------------------------------------------------

function jobsFrom(urls) {
  const quality = $("quality").value || "best";
  return urls
    .map((url) => {
      const item = state.items.find((entry) => entry.url === url);
      if (!item) return null;
      let kind = item.kind === "page" ? "" : item.kind;
      let q = quality;
      if (item.kind === "image") {
        kind = "thumbnail";
        q = "best";
      } else if (quality === "audio") {
        kind = "audio";
      }
      return { url, quality: q, kind };
    })
    .filter(Boolean);
}

async function sendJobs(jobs, label) {
  if (!jobs.length) {
    toast("Nothing selected", false);
    return;
  }
  if (DEMO) {
    toast(`Demo: would send ${jobs.length} link(s)`);
    return;
  }
  $("btnSend").disabled = true;
  const res = await sendMessage({ type: MSG.send, jobs });
  $("btnSend").disabled = false;
  if (!res || !res.ok) {
    toast("Could not reach the Reelio background", false);
    return;
  }
  const queued = res.queued || 0;
  if (queued) {
    toast(`${res.sent + queued} link(s) saved — Reelio is offline`, false);
    state.online = false;
    await loadState();
  } else {
    toast(label ? `${label}: ${res.sent} sent` : `Sent ${res.sent} link(s) to Reelio`);
    await refresh();
  }
  renderAll();
}

async function refresh() {
  if (DEMO) return;
  await loadState();
  renderConnection();
  renderQueue();
}

async function copySelected() {
  const urls = [...state.selected];
  if (!urls.length) {
    toast("Nothing selected", false);
    return;
  }
  try {
    await navigator.clipboard.writeText(urls.join("\n"));
    toast(`Copied ${urls.length} link(s)`);
  } catch {
    toast("Clipboard blocked", false);
  }
}

// ---- demo data ----------------------------------------------------------

function applyDemo() {
  state.settings = { theme: "dark", defaultQuality: "720" };
  state.online = true;
  state.appVersion = "1.0.0";
  $("pageTitle").textContent = "How CPUs work — full explainer";
  $("pageHost").textContent = "youtube.com";
  state.items = [
    { url: "https://www.youtube.com/watch?v=dQw4w9WgXcQ", kind: "page", label: "How CPUs work — full explainer", meta: "YouTube" },
    { url: "https://cdn.example.com/videos/explainer-1080.mp4", kind: "video", label: "explainer-1080.mp4", meta: "1920×1080 · 12:04" },
    { url: "https://cdn.example.com/hls/master.m3u8", kind: "stream", label: "master.m3u8", meta: "HLS" },
    { url: "https://cdn.example.com/audio/track.mp3", kind: "audio", label: "track.mp3", meta: "4:21" },
    { url: "https://i.ytimg.com/vi/dQw4w9WgXcQ/maxresdefault.jpg", kind: "image", label: "Thumbnail", meta: "1280×720" },
    { url: "https://cdn.example.com/files/slides.zip", kind: "archive", label: "slides.zip", meta: "ZIP" },
  ];
  state.selected = new Set([state.items[0].url, state.items[1].url, state.items[3].url]);
  state.jobs = [
    { url: "https://cdn.example.com/videos/explainer-1080.mp4", dest: "C:/Downloads/Video/explainer-1080.mp4", status: "running", done: 63_000_000, total: 120_000_000, speed: 5_400_000, size_str: "114.44 MB", time_left: "00:11" },
    { url: "https://cdn.example.com/audio/track.mp3", dest: "C:/Downloads/Music/track.mp3", status: "paused", done: 2_100_000, total: 8_400_000, speed: 0, size_str: "8.01 MB" },
    { url: "https://youtu.be/dQw4w9WgXcQ", dest: "C:/Downloads/Video/How CPUs work.mp4", status: "done", done: 240_000_000, total: 240_000_000, speed: 0, size_str: "228.88 MB" },
  ];
  state.pending = [];
  fillQualities(QUALITIES);
  renderAll();
}

// ---- wiring -------------------------------------------------------------

function bind() {
  document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach((other) => other.classList.remove("active"));
      document.querySelectorAll(".panel").forEach((panel) => panel.classList.remove("active"));
      tab.classList.add("active");
      $(`tab-${tab.dataset.tab}`).classList.add("active");
      state.tabMode = tab.dataset.tab;
      if (state.tabMode === "queue") refresh();
    });
  });

  $("checkAll").addEventListener("change", (event) => {
    state.selected = event.target.checked
      ? new Set(state.items.map((item) => item.url))
      : new Set();
    renderMedia();
  });

  $("btnRescan").addEventListener("click", async () => {
    if (DEMO) return;
    await scanTab();
    renderMedia();
    toast(`Found ${state.items.length} item(s)`);
  });

  $("btnSend").addEventListener("click", () =>
    sendJobs(jobsFrom([...state.selected]))
  );
  $("btnCopy").addEventListener("click", copySelected);

  $("btnSendPage").addEventListener("click", () => {
    if (!state.tab || !state.tab.url) {
      toast("No page to send", false);
      return;
    }
    sendJobs([{ url: state.tab.url, quality: $("quality").value, kind: "page" }], "Page");
  });

  $("btnSendLinks").addEventListener("click", () => {
    const links = state.items
      .filter((item) => ["video", "audio", "stream", "archive", "document", "program"].includes(item.kind))
      .map((item) => item.url);
    sendJobs(jobsFrom(links), "Page links");
  });

  $("btnRetry").addEventListener("click", async () => {
    if (DEMO) return;
    await sendMessage({ type: "reelio:flush" });
    await refresh();
    toast(state.online ? "Reelio is back" : "Still offline — saved", state.online);
  });

  $("btnFlush").addEventListener("click", async () => {
    if (DEMO) return;
    await sendMessage({ type: "reelio:flush" });
    await refresh();
  });

  const openOptions = () => {
    if (DEMO) return;
    chrome.runtime.openOptionsPage();
  };
  $("btnOptions").addEventListener("click", openOptions);
  $("btnOptions2").addEventListener("click", openOptions);

  $("quality").addEventListener("change", () => {
    if (state.settings) state.settings.defaultQuality = $("quality").value;
  });

  window.addEventListener("unload", () => clearInterval(state.timer));
}

async function init() {
  bind();
  if (DEMO) {
    applyDemo();
    return;
  }
  const settings = await getSettings();
  state.settings = settings;
  document.body.dataset.theme = settings.theme === "light" ? "light" : "dark";
  await loadState();
  await scanTab();
  fillQualities(QUALITIES);
  renderAll();
  state.timer = setInterval(refresh, 2500);
}

init();
