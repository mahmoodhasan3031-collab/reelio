// Reelio extension — content script for video sites (YouTube, Facebook).
// Injects a floating "⬇ Download" button that sends the page URL to the
// background worker, which forwards it to the Reelio app.

(function () {
  const BUTTON_ID = "reelio-download-btn";

  function inject() {
    if (document.getElementById(BUTTON_ID)) {
      return;
    }
    const btn = document.createElement("button");
    btn.id = BUTTON_ID;
    btn.textContent = "⬇ Download";
    btn.title = "Send this page to Reelio";
    btn.style.cssText = [
      "position: fixed",
      "right: 20px",
      "bottom: 80px",
      "z-index: 2147483647",
      "padding: 10px 16px",
      "border: none",
      "border-radius: 24px",
      "background: linear-gradient(90deg, #22d3ee, #3b82f6, #a855f7)",
      "color: #fff",
      "font: 600 13px/1 'Segoe UI', sans-serif",
      "cursor: pointer",
      "box-shadow: 0 4px 16px rgba(0,0,0,.35)",
    ].join(";");

    btn.addEventListener("click", () => {
      chrome.runtime.sendMessage({ type: "reelio-add", url: location.href });
      btn.textContent = "✓ Sent to Reelio";
      setTimeout(() => {
        btn.textContent = "⬇ Download";
      }, 2000);
    });

    document.documentElement.appendChild(btn);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", inject);
  } else {
    inject();
  }
})();
