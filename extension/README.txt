Reelio Download Manager - Browser Extension
===========================================

This folder is the Reelio browser extension (Chrome / Edge, Manifest V3).
It is not on the Chrome Web Store, so load it manually once per browser:

  1. Start the Reelio app. The extension talks to it on 127.0.0.1:8765.
  2. Open chrome://extensions  (Edge: edge://extensions).
  3. Turn on "Developer mode" (top right).
  4. Click "Load unpacked" and select this folder:
       C:\Program Files\Reelio\extension
  5. Pin the Reelio icon to the toolbar.

Chrome/Edge will keep it installed across restarts. To update it after a
Reelio update, open the extensions page and press "Reload" on the Reelio card.

What it does
------------
- Scans the current page for video, audio, HLS/DASH streams, images, archives
  and documents, and sends the ones you pick to Reelio.
- Quality picker (Best / 1080p / 720p / 480p / 360p / Audio MP3).
- Floating Reelio button on pages that contain media.
- Right-click menu: send page, link, image, video, audio, thumbnail, every
  link on the page, or the links inside a text selection.
- Keyboard: Alt+Shift+D send page, Alt+Shift+L all links,
  Alt+Shift+R show/hide the floating button.
- Address bar keyword: type "reelio", Space, then a URL.
- Works while Reelio is closed: links are queued and sent automatically the
  next time the app starts.

Settings: extension icon -> gear, or the "Browser extension" shortcut in the
Start menu opens this folder.
