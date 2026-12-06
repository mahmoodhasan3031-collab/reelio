// Reelio service worker (Manifest V3).
//
// Owns every side effect: talking to the app, the offline queue, badge,
// notifications, context menus, keyboard commands and the omnibox keyword.
// The popup and options page are thin front-ends over these messages.

import {
  VERSION,
  DEFAULT_SETTINGS,
  KEYS,
  MSG,
  QUALITIES,
  baseUrl,
  getHistory,
  getPending,
  getSettings,
  addHistory,
  matchesSites,
  qualityFor,
  setPending,
  setSettings,
} from "./lib/shared.js";

const RETRY_ALARM = "reelio-retry";
const SEND_TIMEOUT_MS = 4000;
const STATUS_TIMEOUT_MS = 2500;
const MAX_BATCH = 60;
const BADGE_COLOR = "#11998E";

// ---- networking ---------------------------------------------------------

async function fetchWithTimeout(url, options = {}, timeout = SEND_TIMEOUT_MS) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeout);
  try {
    return await fetch(url, { cache: "no-store", ...options, signal: controller.signal });
  } finally {
    clearTimeout(timer);
  }
}

function addUrl(settings, job) {
  const url = new URL("/add", baseUrl(settings));
  url.searchParams.set("url", job.url);
  const quality = job.quality || qualityFor(settings, job.url) || "best";
  url.searchParams.set("quality", quality);
  if (job.kind) url.searchParams.set("kind", job.kind);
  return url.href;
}

async function sendToApp(job, settings) {
  const res = await fetchWithTimeout(addUrl(settings, job));
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const text = (await res.text()).trim();
  if (text.toLowerCase().startsWith("error")) throw new Error(text);
  return true;
}

function normalizeJobs(jobs) {
  const seen = new Set();
  const out = [];
  for (const job of Array.isArray(jobs) ? jobs : []) {
    const url = String((job && job.url) || "").trim();
    if (!url || !/^https?:\/\//i.test(url)) continue;
    if (seen.has(url)) continue;
    seen.add(url);
    out.push({
      url,
      quality: job.quality ? String(job.quality) : "",
      kind: job.kind ? String(job.kind) : "",
    });
    if (out.length >= MAX_BATCH) break;
  }
  return out;
}

// ---- offline queue ------------------------------------------------------

async function enqueue(jobs, settingsArg) {
  const list = normalizeJobs(jobs);
  if (!list.length) return { ok: true, sent: 0, queued: 0 };

  const settings = settingsArg || (await getSettings());
  let sent = 0;
  const failed = [];
  for (const job of list) {
    try {
      await sendToApp(job, settings);
      sent += 1;
    } catch {
      failed.push({ ...job, added: Date.now() });
    }
  }

  if (failed.length) {
    const pending = await getPending();
    await setPending([...pending, ...failed]);
    if (settings.notify) {
      notify(
        "Reelio is not running",
        `${failed.length} link(s) saved. They will be sent automatically when Reelio starts.`
      );
    }
  } else if (settings.notify && list.length > 1) {
    notify("Sent to Reelio", `${sent} download(s) queued in the app.`);
  }

  if (sent) await addHistory(list.filter((job) => !failed.some((f) => f.url === job.url)));
  await updateBadge();
  return { ok: true, sent, queued: failed.length };
}

async function flushPending() {
  const pending = await getPending();
  if (!pending.length) {
    await updateBadge();
    return { ok: true, sent: 0, left: 0 };
  }
  const settings = await getSettings();
  const left = [];
  const sentJobs = [];
  for (const job of pending) {
    try {
      await sendToApp(job, settings);
      sentJobs.push(job);
    } catch {
      left.push(job);
    }
  }
  await setPending(left);
  if (sentJobs.length) {
    await addHistory(sentJobs);
    if (settings.notify) {
      notify("Reelio is back", `${sentJobs.length} queued download(s) sent.`);
    }
  }
  await updateBadge();
  return { ok: true, sent: sentJobs.length, left: left.length };
}

async function updateBadge() {
  const pending = await getPending();
  const count = pending.length;
  try {
    await chrome.action.setBadgeBackgroundColor({ color: BADGE_COLOR });
    await chrome.action.setBadgeText({ text: count ? String(count) : "" });
    await chrome.action.setTitle({
      title: count
        ? `Reelio — ${count} link(s) waiting for the app`
        : "Reelio — download this page",
    });
  } catch {
    /* badge unavailable while the worker shuts down */
  }
}

function notify(title, message) {
  try {
    chrome.notifications.create(`reelio-${Date.now()}`, {
      type: "basic",
      iconUrl: chrome.runtime.getURL("icons/icon128.png"),
      title,
      message,
      priority: 1,
    });
  } catch {
    /* notifications permission missing */
  }
}

// ---- app status ---------------------------------------------------------

async function appStatus(settings) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), STATUS_TIMEOUT_MS);
  try {
    const res = await fetch(`${baseUrl(settings)}/status`, {
      cache: "no-store",
      signal: controller.signal,
    });
    if (!res.ok) return { online: false, jobs: [], version: "" };
    const data = await res.json();
    return {
      online: data.ok !== false,
      jobs: Array.isArray(data.jobs) ? data.jobs : [],
      version: data.version || "",
    };
  } catch {
    return { online: false, jobs: [], version: "" };
  } finally {
    clearTimeout(timer);
  }
}

async function buildState() {
  const [settings, pending, history] = await Promise.all([
    getSettings(),
    getPending(),
    getHistory(),
  ]);
  const status = await appStatus(settings);
  return {
    ok: true,
    version: VERSION,
    settings,
    pending,
    history,
    online: status.online,
    appVersion: status.version,
    jobs: status.jobs.slice(0, 12),
    qualities: QUALITIES,
  };
}

// ---- tab helpers --------------------------------------------------------

async function sendToTab(tabId, message) {
  try {
    return await chrome.tabs.sendMessage(tabId, message);
  } catch {
    // Tab predates the install / content script was unloaded: inject and retry.
    try {
      await chrome.scripting.executeScript({ target: { tabId }, files: ["content.js"] });
      return await chrome.tabs.sendMessage(tabId, message);
    } catch (err) {
      return { ok: false, error: String(err) };
    }
  }
}

async function activeTab() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  return tab || null;
}

async function sendPageFromTab(tab) {
  const url = tab && tab.url;
  if (!url || !/^https?:\/\//i.test(url)) {
    notify("Reelio", "This page cannot be downloaded.");
    return { ok: false };
  }
  const settings = await getSettings();
  return enqueue([{ url, quality: qualityFor(settings, url) }], settings);
}

// ---- context menus ------------------------------------------------------

function buildMenus() {
  chrome.contextMenus.removeAll(() => {
    chrome.contextMenus.create({ id: "reelio", title: "Reelio", contexts: ["all"] });
    const child = (id, title, contexts) =>
      chrome.contextMenus.create({ id, parentId: "reelio", title, contexts });
    child("reelio-page", "Send this page", ["page", "frame"]);
    child("reelio-link", "Download this link", ["link"]);
    child("reelio-image", "Download this image", ["image"]);
    child("reelio-video", "Download this video", ["video", "audio"]);
    child("reelio-audio", "Download audio only (MP3)", ["page", "link", "video", "audio"]);
    child("reelio-thumb", "Save page thumbnail", ["page", "link", "video", "image"]);
    child("reelio-links", "Send all links on this page", ["page", "frame"]);
    child("reelio-selection", "Send links in selection", ["selection"]);
  });
}

function urlsInText(text) {
  const found = String(text || "").match(/https?:\/\/[^\s<>"')]+/gi) || [];
  return [...new Set(found)].slice(0, MAX_BATCH);
}

chrome.contextMenus.onClicked.addListener(async (info, tab) => {
  const settings = await getSettings();
  const direct = info.linkUrl || info.srcUrl || "";

  switch (info.menuItemId) {
    case "reelio-page":
      if (tab) await sendPageFromTab(tab);
      else await enqueue([{ url: info.pageUrl, quality: qualityFor(settings, info.pageUrl) }], settings);
      break;
    case "reelio-link":
    case "reelio-image":
    case "reelio-video":
      await enqueue([{ url: direct, quality: qualityFor(settings, direct) }], settings);
      break;
    case "reelio-audio":
      await enqueue([{ url: direct || info.pageUrl, quality: "audio", kind: "audio" }], settings);
      break;
    case "reelio-thumb":
      await enqueue(
        [{ url: info.srcUrl || info.pageUrl, quality: "best", kind: "thumbnail" }],
        settings
      );
      break;
    case "reelio-links":
      if (tab) await sendToTab(tab.id, { type: MSG.sendLinks });
      break;
    case "reelio-selection": {
      const urls = urlsInText(info.selectionText);
      if (!urls.length) {
        notify("Reelio", "No links found in the selected text.");
        break;
      }
      await enqueue(urls.map((url) => ({ url, quality: qualityFor(settings, url) })), settings);
      break;
    }
    default:
      break;
  }
});

// ---- keyboard commands --------------------------------------------------

chrome.commands.onCommand.addListener(async (command) => {
  const tab = await activeTab();
  if (!tab) return;
  if (command === "send-page") {
    await sendPageFromTab(tab);
  } else if (command === "send-links") {
    await sendToTab(tab.id, { type: MSG.sendLinks });
  } else if (command === "toggle-overlay") {
    await sendToTab(tab.id, { type: MSG.overlayToggle });
  }
});

// ---- omnibox ------------------------------------------------------------

if (chrome.omnibox) {
  chrome.omnibox.setDefaultSuggestion({ description: "Send “%s” to Reelio" });
  chrome.omnibox.onInputEntered.addListener(async (text) => {
    let url = String(text || "").trim();
    if (!url) return;
    if (!/^https?:\/\//i.test(url)) url = `https://${url}`;
    const settings = await getSettings();
    const result = await enqueue([{ url, quality: qualityFor(settings, url) }], settings);
    if (result.queued) notify("Reelio", "Saved — the app is not running yet.");
  });
}

// ---- auto-send on matching sites ---------------------------------------

chrome.tabs.onUpdated.addListener(async (tabId, changeInfo, tab) => {
  if (changeInfo.status !== "complete" || !tab || !tab.url) return;
  const settings = await getSettings();
  if (!settings.autoSendSites.length) return;
  if (!matchesSites(tab.url, settings.autoSendSites)) return;

  // One send per tab+URL per hour, so reloads do not spam the queue.
  const key = `${tabId}:${tab.url}`;
  const session = chrome.storage.session;
  if (session) {
    const seen = (await session.get(KEYS.sentTabs))[KEYS.sentTabs] || {};
    const now = Date.now();
    for (const [storedKey, at] of Object.entries(seen)) {
      if (now - at > 3600000) delete seen[storedKey];
    }
    if (seen[key]) return;
    seen[key] = now;
    await session.set({ [KEYS.sentTabs]: seen });
  }
  await enqueue([{ url: tab.url, quality: qualityFor(settings, tab.url) }], settings);
});

// ---- messages -----------------------------------------------------------

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (!msg || typeof msg.type !== "string") return undefined;

  const respond = (promise) => {
    Promise.resolve(promise)
      .then((value) => sendResponse(value))
      .catch((err) => sendResponse({ ok: false, error: String(err) }));
    return true;
  };

  if (msg.type === MSG.state) return respond(buildState());
  if (msg.type === MSG.ping) return respond(appStatus(msg.settings || undefined).then((s) => ({ ok: true, ...s })));
  if (msg.type === MSG.send) return respond(enqueue(msg.jobs));
  if (msg.type === MSG.sendPage) {
    return respond(activeTab().then((tab) => sendPageFromTab(tab)));
  }
  if (msg.type === "reelio:flush") return respond(flushPending());
  if (msg.type === "reelio:clear-pending") {
    return respond(setPending([]).then(updateBadge).then(() => ({ ok: true })));
  }
  if (msg.type === "reelio:options") {
    chrome.runtime.openOptionsPage();
    sendResponse({ ok: true });
    return undefined;
  }
  if (msg.type === "reelio:reset") {
    return respond(
      chrome.storage.local
        .set({ [KEYS.settings]: DEFAULT_SETTINGS, [KEYS.pending]: [], [KEYS.history]: [] })
        .then(updateBadge)
        .then(() => ({ ok: true }))
    );
  }
  return undefined;
});

// ---- lifecycle ----------------------------------------------------------

async function ensureAlarm() {
  try {
    const existing = await chrome.alarms.get(RETRY_ALARM);
    if (!existing) chrome.alarms.create(RETRY_ALARM, { periodInMinutes: 1 });
  } catch {
    /* alarms unavailable */
  }
}

chrome.alarms.onAlarm.addListener((alarm) => {
  if (alarm.name === RETRY_ALARM) flushPending();
});

chrome.runtime.onInstalled.addListener(async () => {
  buildMenus();
  await ensureAlarm();
  await updateBadge();
  await setSettings({});
  flushPending();
});

chrome.runtime.onStartup.addListener(async () => {
  buildMenus();
  await ensureAlarm();
  await updateBadge();
  flushPending();
});

ensureAlarm();
updateBadge();
