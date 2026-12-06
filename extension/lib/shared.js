// Shared configuration, storage keys and small helpers.
// Used by the service worker, the popup and the options page.

export const VERSION = "2.0.0";

export const DEFAULT_SETTINGS = {
  host: "127.0.0.1",
  port: 8765,
  defaultQuality: "best",
  defaultKind: "video",
  notify: true,
  overlay: true,
  overlaySide: "right",
  theme: "dark",
  autoSendSites: [], // e.g. ["youtube.com"]
  siteRules: "", // one "site=quality" per line
};

export const KEYS = {
  settings: "reelio.settings",
  pending: "reelio.pending",
  history: "reelio.history",
  sentTabs: "reelio.sentTabs",
  overlayHidden: "reelio.overlayHidden",
};

export const MSG = {
  state: "reelio:state", // popup -> worker: settings + queue snapshot
  scan: "reelio:scan", // popup/worker -> content script
  send: "reelio:send", // popup -> worker: [{url, quality, kind}]
  sendPage: "reelio:send-page",
  sendLinks: "reelio:send-links",
  copy: "reelio:copy",
  toast: "reelio:toast", // worker -> content script
  overlayToggle: "reelio:overlay-toggle",
  openOptions: "reelio:open-options",
  ping: "reelio:ping",
};

export const QUALITIES = [
  { value: "best", label: "Best available" },
  { value: "1080", label: "1080p" },
  { value: "720", label: "720p" },
  { value: "480", label: "480p" },
  { value: "360", label: "360p" },
  { value: "audio", label: "Audio only (MP3)" },
];

export const KIND_LABELS = {
  page: "Page",
  video: "Video",
  audio: "Audio",
  stream: "Stream",
  image: "Image",
  archive: "Archive",
  document: "Document",
  program: "Program",
  link: "Link",
};

const EXT_KIND = new Map();
const addExts = (kind, exts) => exts.forEach((e) => EXT_KIND.set(e, kind));
addExts("video", ["mp4", "mkv", "webm", "mov", "avi", "flv", "m4v", "ts", "3gp"]);
addExts("audio", ["mp3", "m4a", "aac", "flac", "wav", "ogg", "opus"]);
addExts("image", ["jpg", "jpeg", "png", "gif", "webp", "bmp", "svg", "avif"]);
addExts("archive", ["zip", "rar", "7z", "tar", "gz", "bz2", "xz", "iso"]);
addExts("document", ["pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "txt", "epub", "csv"]);
addExts("program", ["exe", "msi", "apk", "dmg", "deb", "rpm", "appx", "pkg"]);
addExts("stream", ["m3u8", "mpd"]);

export function extOf(url) {
  try {
    const path = new URL(url).pathname;
    const name = path.split("/").pop() || "";
    const dot = name.lastIndexOf(".");
    return dot >= 0 ? name.slice(dot + 1).toLowerCase() : "";
  } catch {
    return "";
  }
}

export function classify(url) {
  return EXT_KIND.get(extOf(url)) || "";
}

export function hostOf(url) {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return "";
  }
}

export function fileName(url) {
  try {
    const u = new URL(url);
    const raw = decodeURIComponent((u.pathname.split("/").pop() || "").trim());
    return raw || u.hostname;
  } catch {
    return String(url);
  }
}

export function isYouTube(url) {
  const u = String(url || "").toLowerCase();
  return u.includes("youtube.com/") || u.includes("youtu.be/");
}

export function baseUrl(settings) {
  const host = String((settings && settings.host) || "127.0.0.1").trim();
  const port = Number((settings && settings.port) || 8765);
  return `http://${host}:${port}`;
}

export function humanBytes(n) {
  const value = Number(n) || 0;
  if (value <= 0) return "";
  const units = ["B", "KB", "MB", "GB", "TB"];
  let size = value;
  let i = 0;
  while (size >= 1024 && i < units.length - 1) {
    size /= 1024;
    i += 1;
  }
  return `${i === 0 ? Math.round(size) : size.toFixed(1)} ${units[i]}`;
}

export async function getSettings() {
  const stored = await chrome.storage.local.get(KEYS.settings);
  return { ...DEFAULT_SETTINGS, ...(stored[KEYS.settings] || {}) };
}

export async function setSettings(patch) {
  const next = { ...(await getSettings()), ...patch };
  await chrome.storage.local.set({ [KEYS.settings]: next });
  return next;
}

export async function getPending() {
  const stored = await chrome.storage.local.get(KEYS.pending);
  return Array.isArray(stored[KEYS.pending]) ? stored[KEYS.pending] : [];
}

export async function setPending(list) {
  await chrome.storage.local.set({ [KEYS.pending]: list.slice(-100) });
}

export async function getHistory() {
  const stored = await chrome.storage.local.get(KEYS.history);
  return Array.isArray(stored[KEYS.history]) ? stored[KEYS.history] : [];
}

export async function addHistory(jobs) {
  const history = await getHistory();
  const now = Date.now();
  const next = [
    ...jobs.map((j) => ({ url: j.url, quality: j.quality || "", kind: j.kind || "", at: now })),
    ...history,
  ].slice(0, 20);
  await chrome.storage.local.set({ [KEYS.history]: next });
}

export function qualityFor(settings, url) {
  const host = hostOf(url);
  const rules = String(settings.siteRules || "")
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean);
  for (const line of rules) {
    const [site, quality] = line.split("=").map((part) => (part || "").trim().toLowerCase());
    if (!site || !quality) continue;
    if (host === site || host.endsWith(`.${site}`)) return quality;
  }
  return settings.defaultQuality || "best";
}

export function matchesSites(url, sites) {
  const host = hostOf(url);
  return (sites || []).some((site) => {
    const clean = String(site || "").trim().toLowerCase().replace(/^https?:\/\//, "").replace(/\/.*$/, "");
    return clean && (host === clean || host.endsWith(`.${clean}`));
  });
}
