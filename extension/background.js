// Reelio extension — background service worker (Manifest V3).
// Sends URLs from the context menu and content scripts to the Reelio app.

const REELIO_ENDPOINT = "http://127.0.0.1:8765/add?url=";

async function sendToReelio(url) {
  if (!url) {
    return;
  }
  try {
    const res = await fetch(REELIO_ENDPOINT + encodeURIComponent(url));
    const text = await res.text();
    console.log(`[Reelio] ${url} -> ${res.status} ${text}`);
  } catch (err) {
    console.error(
      "[Reelio] could not reach the Reelio app — is it running?",
      err
    );
  }
}

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: "reelio-download",
    title: "Download with Reelio",
    contexts: ["link", "page", "video", "image", "audio"],
  });
});

chrome.contextMenus.onClicked.addListener((info) => {
  const url = info.linkUrl || info.srcUrl || info.pageUrl;
  sendToReelio(url);
});

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg && msg.type === "reelio-add" && msg.url) {
    sendToReelio(msg.url).then(() => sendResponse({ ok: true }));
    return true; // keep the channel open for the async response
  }
});
