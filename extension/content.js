// Reelio content script: scans the page for downloadable media and renders
// the floating "send to Reelio" overlay. Runs on http(s) pages only.
//
// This file is a classic (non-module) content script: it must not import.
// Keep it idempotent — the service worker may inject it again as a fallback
// for tabs that were open before the extension was installed.

(() => {
  if (window.__reelioBridgeLoaded) return;
  window.__reelioBridgeLoaded = true;

  const ACCENT_A = "#11998E";
  const ACCENT_B = "#38EF7D";

  const SETTINGS_KEY = "reelio.settings";
  const MSG = {
    scan: "reelio:scan",
    send: "reelio:send",
    sendPage: "reelio:send-page",
    sendLinks: "reelio:send-links",
    toast: "reelio:toast",
    overlayToggle: "reelio:overlay-toggle",
  };
  const QUALITIES = [
    ["best", "Best available"],
    ["1080", "1080p"],
    ["720", "720p"],
    ["480", "480p"],
    ["360", "360p"],
    ["audio", "Audio only (MP3)"],
  ];

  const EXT_KIND = new Map();
  const addExts = (kind, exts) => exts.forEach((e) => EXT_KIND.set(e, kind));
  addExts("video", ["mp4", "mkv", "webm", "mov", "avi", "flv", "m4v", "ts", "3gp"]);
  addExts("audio", ["mp3", "m4a", "aac", "flac", "wav", "ogg", "opus"]);
  addExts("image", ["jpg", "jpeg", "png", "gif", "webp", "bmp", "svg", "avif"]);
  addExts("archive", ["zip", "rar", "7z", "tar", "gz", "bz2", "xz", "iso"]);
  addExts("document", ["pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "txt", "epub", "csv"]);
  addExts("program", ["exe", "msi", "apk", "dmg", "deb", "rpm", "appx", "pkg"]);
  addExts("stream", ["m3u8", "mpd"]);

  const PAGE_SITES = [
    /(^|\.)youtube\.com$/,
    /(^|\.)youtu\.be$/,
    /(^|\.)vimeo\.com$/,
    /(^|\.)tiktok\.com$/,
    /(^|\.)instagram\.com$/,
    /(^|\.)facebook\.com$/,
    /(^|\.)twitter\.com$/,
    /(^|\.)x\.com$/,
    /(^|\.)dailymotion\.com$/,
    /(^|\.)twitch\.tv$/,
    /(^|\.)soundcloud\.com$/,
    /(^|\.)reddit\.com$/,
    /(^|\.)bilibili\.com$/,
  ];

  const state = {
    items: [],
    settings: null,
    collapsed: false,
    hidden: false,
    root: null,
    host: null,
  };

  // ---- helpers ---------------------------------------------------------

  function absolute(raw, base) {
    if (!raw) return null;
    const value = String(raw).trim().replace(/^["']|["']$/g, "");
    if (!value || /^(data|blob|javascript|mailto|tel):/i.test(value)) return null;
    if (value.startsWith("#")) return null;
    try {
      const url = new URL(value, base || location.href);
      if (url.protocol !== "http:" && url.protocol !== "https:") return null;
      url.hash = "";
      return url.href;
    } catch {
      return null;
    }
  }

  function extOf(url) {
    try {
      const name = new URL(url).pathname.split("/").pop() || "";
      const dot = name.lastIndexOf(".");
      return dot >= 0 ? name.slice(dot + 1).toLowerCase() : "";
    } catch {
      return "";
    }
  }

  function classify(url) {
    return EXT_KIND.get(extOf(url)) || "";
  }

  function fileName(url) {
    try {
      const u = new URL(url);
      const name = decodeURIComponent((u.pathname.split("/").pop() || "").trim());
      return name || u.hostname;
    } catch {
      return String(url);
    }
  }

  function clock(seconds) {
    const total = Math.round(Number(seconds) || 0);
    if (total <= 0) return "";
    const h = Math.floor(total / 3600);
    const m = Math.floor((total % 3600) / 60);
    const s = total % 60;
    return h
      ? `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`
      : `${m}:${String(s).padStart(2, "0")}`;
  }

  function youtubeInfo() {
    const host = location.hostname.replace(/^www\./, "");
    if (host !== "youtube.com" && host !== "m.youtube.com" && host !== "youtu.be") return null;
    const u = new URL(location.href);
    let id = u.searchParams.get("v");
    if (!id && host === "youtu.be") id = u.pathname.slice(1).split("/")[0];
    if (!id) {
      const m = u.pathname.match(/^\/(shorts|embed|live|v)\/([\w-]{6,})/);
      if (m) id = m[2];
    }
    if (!id) return null;
    return {
      url: `https://www.youtube.com/watch?v=${id}`,
      thumb: `https://i.ytimg.com/vi/${id}/maxresdefault.jpg`,
      playlist: u.searchParams.has("list"),
    };
  }

  function looksLikeMediaSite(host) {
    return PAGE_SITES.some((re) => re.test(host));
  }

  // ---- scanning --------------------------------------------------------

  function scan() {
    const found = new Map();
    const add = (raw, kind, label, meta) => {
      const url = absolute(raw);
      if (!url) return;
      if (found.has(url)) return;
      const resolved = kind || classify(url) || "link";
      if (!kind && resolved === "image" && /(^|\.)(gif|svg)$/i.test(extOf(url))) return;
      found.set(url, {
        url,
        kind: resolved,
        label: label || fileName(url),
        meta: meta || "",
      });
    };

    const yt = youtubeInfo();
    if (yt) {
      add(yt.url, "page", document.title.replace(/\s*-\s*YouTube\s*$/i, "").trim() || "YouTube video", "YouTube");
      add(yt.thumb, "image", "Thumbnail", "1280×720");
    } else if (looksLikeMediaSite(location.hostname.replace(/^www\./, ""))) {
      add(location.href, "page", document.title.trim() || location.hostname, location.hostname);
    }

    // <video> / <audio> and their <source> children.
    document.querySelectorAll("video").forEach((el) => {
      const src = el.currentSrc || el.src;
      const size = el.videoWidth && el.videoHeight ? `${el.videoWidth}×${el.videoHeight}` : "";
      const time = clock(el.duration);
      add(src, "video", el.title || fileName(src || ""), [size, time].filter(Boolean).join(" · "));
      el.querySelectorAll("source[src]").forEach((s) => add(s.src, "video", fileName(s.src)));
      if (el.poster) add(el.poster, "image", "Poster", "");
    });
    document.querySelectorAll("audio").forEach((el) => {
      const src = el.currentSrc || el.src;
      add(src, "audio", el.title || fileName(src || ""), clock(el.duration));
      el.querySelectorAll("source[src]").forEach((s) => add(s.src, "audio", fileName(s.src)));
    });

    // Direct file links (capped: some pages have thousands).
    let linkCount = 0;
    document.querySelectorAll("a[href]").forEach((a) => {
      if (linkCount >= 400) return;
      const kind = classify(a.href);
      if (!kind) return;
      linkCount += 1;
      add(a.href, kind, (a.textContent || "").trim().slice(0, 90) || fileName(a.href));
    });

    // Large inline images.
    let imageCount = 0;
    document.querySelectorAll("img").forEach((img) => {
      if (imageCount >= 24) return;
      const src = img.currentSrc || img.src;
      if (!src) return;
      const w = img.naturalWidth || 0;
      const h = img.naturalHeight || 0;
      if (w && h && (w < 240 || h < 160)) return;
      imageCount += 1;
      add(src, "image", img.alt || fileName(src), w && h ? `${w}×${h}` : "");
    });

    // Open Graph / Twitter card metadata.
    const meta = (selector) => {
      const el = document.querySelector(selector);
      return el ? el.getAttribute("content") : null;
    };
    add(meta('meta[property="og:video:url"]'), "video", "Open Graph video");
    add(meta('meta[property="og:video"]'), "video", "Open Graph video");
    add(meta('meta[property="og:audio"]'), "audio", "Open Graph audio");
    add(meta('meta[property="og:image"]'), "image", "Open Graph image");
    add(meta('meta[name="twitter:image"]'), "image", "Twitter image");
    add(meta('meta[name="twitter:player:stream"]'), "video", "Twitter stream");

    // JSON-LD contentUrl / embedUrl.
    document.querySelectorAll('script[type="application/ld+json"]').forEach((script) => {
      let data;
      try {
        data = JSON.parse(script.textContent || "");
      } catch {
        return;
      }
      const visit = (node, depth) => {
        if (!node || depth > 6 || typeof node !== "object") return;
        if (Array.isArray(node)) {
          node.forEach((child) => visit(child, depth + 1));
          return;
        }
        for (const key of ["contentUrl", "embedUrl", "thumbnailUrl"]) {
          if (typeof node[key] === "string") {
            const kind = key === "thumbnailUrl" ? "image" : classify(node[key]) || "video";
            add(node[key], kind, node.name || fileName(node[key]));
          }
        }
        Object.values(node).forEach((child) => visit(child, depth + 1));
      };
      visit(data, 0);
    });

    // Network resources: catches HLS/DASH manifests and progressive streams
    // that never appear as a DOM element.
    try {
      performance.getEntriesByType("resource").forEach((entry) => {
        const kind = classify(entry.name);
        if (kind === "stream" || kind === "video" || kind === "audio") {
          add(entry.name, kind, fileName(entry.name));
        }
      });
    } catch {
      /* performance API unavailable */
    }

    const order = { page: 0, stream: 1, video: 2, audio: 3, image: 4, archive: 5, document: 6, program: 7, link: 8 };
    state.items = [...found.values()]
      .sort((a, b) => (order[a.kind] ?? 9) - (order[b.kind] ?? 9))
      .slice(0, 80);
    return state.items;
  }

  function bestOf(kinds) {
    return state.items.find((item) => kinds.includes(item.kind));
  }

  function allLinks() {
    return state.items.filter((item) => ["video", "audio", "stream", "archive", "document", "program"].includes(item.kind));
  }

  // ---- settings --------------------------------------------------------

  async function loadSettings() {
    try {
      const stored = await chrome.storage.local.get(SETTINGS_KEY);
      state.settings = Object.assign(
        { overlay: true, overlaySide: "right", defaultQuality: "best", theme: "dark" },
        stored[SETTINGS_KEY] || {}
      );
    } catch {
      state.settings = { overlay: true, overlaySide: "right", defaultQuality: "best", theme: "dark" };
    }
    return state.settings;
  }

  // ---- overlay ---------------------------------------------------------

  const OVERLAY_CSS = `
    :host { all: initial; }
    * { box-sizing: border-box; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; }
    .wrap { position: fixed; z-index: 2147483647; bottom: 86px; display: flex; flex-direction: column; align-items: flex-end; gap: 10px; }
    .wrap.left { align-items: flex-start; }
    .panel {
      width: 268px; border-radius: 16px; padding: 14px; color: #E9EEF7;
      background: linear-gradient(160deg, rgba(16,20,28,.97), rgba(10,13,19,.97));
      border: 1px solid rgba(56,239,125,.16);
      box-shadow: 0 18px 44px rgba(0,0,0,.5), inset 0 1px 0 rgba(255,255,255,.04);
      backdrop-filter: blur(14px);
    }
    .panel.hidden { display: none; }
    .head { display: flex; align-items: center; gap: 8px; margin-bottom: 10px; }
    .logo {
      width: 22px; height: 22px; border-radius: 7px; flex: none;
      background: linear-gradient(135deg, ${ACCENT_A}, ${ACCENT_B});
      display: grid; place-items: center; color: #06210F; font-weight: 800; font-size: 12px;
    }
    .title { font-size: 13px; font-weight: 700; letter-spacing: .2px; }
    .count { margin-left: auto; font-size: 11px; color: #8B97AC; }
    .sub { font-size: 11px; color: #8B97AC; margin: -6px 0 10px; }
    select {
      width: 100%; margin-bottom: 8px; padding: 7px 9px; border-radius: 9px;
      background: #141922; color: #E9EEF7; border: 1px solid #232B38; font-size: 12px;
    }
    .action {
      display: flex; align-items: center; gap: 8px; width: 100%; margin-top: 6px;
      padding: 9px 10px; border-radius: 10px; border: 1px solid #232B38;
      background: #141922; color: #E9EEF7; font-size: 12px; font-weight: 600;
      cursor: pointer; text-align: left; transition: border-color .15s, background .15s;
    }
    .action:hover { border-color: ${ACCENT_A}; background: #17211F; }
    .action .tag { margin-left: auto; font-size: 10px; color: #7F8CA0; font-weight: 500; }
    .action.primary {
      background: linear-gradient(135deg, ${ACCENT_A}, ${ACCENT_B});
      border-color: transparent; color: #052014;
    }
    .action.primary .tag { color: rgba(5,32,20,.7); }
    .action.primary:hover { filter: brightness(1.06); }
    .foot { display: flex; align-items: center; margin-top: 10px; font-size: 10px; color: #6C788B; }
    .foot a { color: #6C788B; text-decoration: none; margin-left: auto; }
    .foot a:hover { color: ${ACCENT_B}; }
    .pill {
      display: flex; align-items: center; gap: 8px; padding: 8px 12px; border-radius: 999px;
      background: linear-gradient(135deg, ${ACCENT_A}, ${ACCENT_B}); color: #052014;
      font-size: 12px; font-weight: 800; cursor: pointer; border: none;
      box-shadow: 0 10px 24px rgba(17,153,142,.35);
    }
    .pill span.n { background: rgba(5,32,20,.16); border-radius: 999px; padding: 1px 7px; font-size: 11px; }
    .toast {
      position: fixed; z-index: 2147483647; bottom: 26px; left: 50%; transform: translateX(-50%);
      padding: 10px 16px; border-radius: 999px; font-size: 12px; font-weight: 600;
      background: #0F141C; color: #E9EEF7; border: 1px solid #232B38;
      box-shadow: 0 12px 30px rgba(0,0,0,.45); opacity: 0; transition: opacity .2s, transform .2s;
    }
    .toast.show { opacity: 1; transform: translateX(-50%) translateY(-4px); }
    .toast.ok { border-color: rgba(56,239,125,.5); color: #B9F6CE; }
    .toast.bad { border-color: rgba(239,91,91,.5); color: #F6C0C0; }
  `;

  function buildOverlay() {
    const host = document.createElement("div");
    host.id = "reelio-overlay-host";
    host.style.all = "initial";
    const shadow = host.attachShadow({ mode: "closed" });
    const style = document.createElement("style");
    style.textContent = OVERLAY_CSS;

    const wrap = document.createElement("div");
    wrap.className = "wrap";

    const panel = document.createElement("div");
    panel.className = "panel";

    const head = document.createElement("div");
    head.className = "head";
    head.innerHTML = `<div class="logo">R</div><div class="title">Reelio</div><div class="count"></div>`;

    const sub = document.createElement("div");
    sub.className = "sub";

    const quality = document.createElement("select");
    QUALITIES.forEach(([value, label]) => {
      const option = document.createElement("option");
      option.value = value;
      option.textContent = label;
      quality.appendChild(option);
    });

    const actions = document.createElement("div");
    const makeAction = (label, tag, cls) => {
      const btn = document.createElement("button");
      btn.className = `action${cls ? ` ${cls}` : ""}`;
      btn.innerHTML = `<span>${label}</span><span class="tag"></span>`;
      btn.querySelector(".tag").textContent = tag || "";
      actions.appendChild(btn);
      return btn;
    };

    const btnBest = makeAction("Download media", "", "primary");
    const btnAudio = makeAction("Audio only (MP3)", "");
    const btnThumb = makeAction("Thumbnail", "");
    const btnAll = makeAction("All links on page", "");
    const btnCopy = makeAction("Copy links", "");

    const foot = document.createElement("div");
    foot.className = "foot";
    foot.innerHTML = `<span>Alt+Shift+D sends the page</span>`;

    panel.append(head, sub, quality, actions, foot);

    const pill = document.createElement("button");
    pill.className = "pill";
    pill.innerHTML = `Reelio <span class="n">0</span>`;

    wrap.append(panel, pill);
    shadow.append(style, wrap, Object.assign(document.createElement("div"), { className: "toast" }));

    state.root = shadow;
    state.panel = panel;
    state.pill = pill;
    state.count = head.querySelector(".count");
    state.pillCount = pill.querySelector("span.n");
    state.sub = sub;
    state.quality = quality;
    state.actions = { btnBest, btnAudio, btnThumb, btnAll, btnCopy };

    quality.value = state.settings.defaultQuality || "best";
    quality.addEventListener("change", () => {
      quality.dataset.touched = "1";
    });

    pill.addEventListener("click", () => {
      panel.classList.toggle("hidden");
      state.collapsed = panel.classList.contains("hidden");
    });

    btnBest.addEventListener("click", () =>
      sendPicked(["page", "stream", "video"], quality.value)
    );
    btnAudio.addEventListener("click", () => sendPicked(["page", "stream", "video", "audio"], "audio"));
    btnThumb.addEventListener("click", () => {
      const thumb = bestOf(["image"]);
      if (thumb) sendJobs([{ url: thumb.url, kind: "thumbnail" }]);
      else toast("No thumbnail found on this page", false);
    });
    btnAll.addEventListener("click", () => {
      const links = allLinks();
      if (!links.length) {
        toast("No download links on this page", false);
        return;
      }
      sendJobs(links.map((item) => ({ url: item.url, quality: quality.value, kind: item.kind })));
    });
    btnCopy.addEventListener("click", async () => {
      const text = state.items.map((item) => item.url).join("\n");
      try {
        await navigator.clipboard.writeText(text);
        toast(`Copied ${state.items.length} link(s)`, true);
      } catch {
        toast("Clipboard is blocked on this page", false);
      }
    });

    document.documentElement.appendChild(host);
    state.host = host;
    return host;
  }

  function refreshOverlay() {
    if (!state.settings || !state.settings.overlay) {
      if (state.host) state.host.remove();
      state.host = null;
      return;
    }
    if (state.hidden) {
      if (state.host) state.host.style.display = "none";
      return;
    }
    if (!state.host) buildOverlay();
    else state.host.style.display = "";

    // Every page has pictures; only show the pill when there is something
    // genuinely downloadable (video, audio, stream, file, or media page).
    const showable = state.items.filter((item) => item.kind !== "image");
    if (!showable.length) {
      if (state.host) state.host.style.display = "none";
      return;
    }
    const wrap = state.root.querySelector(".wrap");
    wrap.classList.toggle("left", state.settings.overlaySide === "left");
    wrap.style.left = state.settings.overlaySide === "left" ? "22px" : "auto";
    wrap.style.right = state.settings.overlaySide === "left" ? "auto" : "22px";

    state.count.textContent = `${state.items.length} found`;
    state.pillCount.textContent = String(state.items.length);
    state.sub.textContent = `Found on ${location.hostname.replace(/^www\./, "")}`;
    const links = allLinks();
    state.actions.btnAll.querySelector(".tag").textContent = links.length ? `${links.length}` : "0";
    state.actions.btnBest.querySelector(".tag").textContent =
      state.items[0] && state.items[0].kind === "page" ? "page" : fileName(state.items[0].url).slice(0, 18);
  }

  // ---- sending ---------------------------------------------------------

  function sendJobs(jobs) {
    if (!jobs.length) {
      toast("Nothing to send", false);
      return;
    }
    try {
      chrome.runtime.sendMessage({ type: MSG.send, jobs }, (res) => {
        if (chrome.runtime.lastError) {
          toast("Reelio background is not responding", false);
          return;
        }
        if (res && res.ok) {
          const queued = res.queued || 0;
          toast(
            queued
              ? `${res.sent + queued} link(s) saved — Reelio is not running`
              : `Sent ${res.sent} link(s) to Reelio`,
            !queued
          );
        } else {
          toast((res && res.error) || "Could not reach Reelio", false);
        }
      });
    } catch {
      toast("Could not reach Reelio", false);
    }
  }

  function sendPicked(kinds, quality) {
    const item = bestOf(kinds);
    if (!item) {
      toast("No downloadable media found here", false);
      return;
    }
    const kind = item.kind === "page" ? "" : item.kind;
    sendJobs([{ url: item.url, quality, kind }]);
  }

  function toast(text, ok) {
    if (!state.root) return;
    const el = state.root.querySelector(".toast");
    el.textContent = text;
    el.className = `toast show ${ok ? "ok" : "bad"}`;
    clearTimeout(toast._timer);
    toast._timer = setTimeout(() => {
      el.className = "toast";
    }, 2600);
  }

  // ---- messaging -------------------------------------------------------

  chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
    if (!msg || !msg.type) return;
    if (msg.type === MSG.scan) {
      const items = scan();
      refreshOverlay();
      sendResponse({
        ok: true,
        items,
        title: document.title,
        url: location.href,
        host: location.hostname.replace(/^www\./, ""),
      });
      return;
    }
    if (msg.type === MSG.sendPage) {
      sendJobs([{ url: location.href, quality: "best" }]);
      return;
    }
    if (msg.type === MSG.sendLinks) {
      const links = allLinks();
      sendJobs(links.map((item) => ({ url: item.url, quality: state.settings.defaultQuality, kind: item.kind })));
      return;
    }
    if (msg.type === MSG.toast) {
      toast(msg.text || "", Boolean(msg.ok));
      return;
    }
    if (msg.type === MSG.overlayToggle) {
      state.hidden = !state.hidden;
      refreshOverlay();
      toast(state.hidden ? "Reelio button hidden" : "Reelio button shown", true);
      return;
    }
  });

  // ---- lifecycle -------------------------------------------------------

  async function boot() {
    if (!/^https?:$/.test(location.protocol)) return;
    await loadSettings();
    scan();
    refreshOverlay();

    let timer = null;
    const observer = new MutationObserver(() => {
      clearTimeout(timer);
      timer = setTimeout(() => {
        if (document.hidden) return;
        scan();
        refreshOverlay();
      }, 1400);
    });
    try {
      observer.observe(document.documentElement, { childList: true, subtree: true });
    } catch {
      /* document not ready */
    }

    document.addEventListener("visibilitychange", () => {
      if (!document.hidden) {
        scan();
        refreshOverlay();
      }
    });
    window.addEventListener("popstate", () => setTimeout(() => {
      scan();
      refreshOverlay();
    }, 400));

    try {
      chrome.storage.onChanged.addListener((changes, area) => {
        if (area !== "local" || !changes[SETTINGS_KEY]) return;
        loadSettings().then(() => {
          scan();
          refreshOverlay();
        });
      });
    } catch {
      /* storage unavailable */
    }
  }

  boot();
})();
