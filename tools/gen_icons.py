"""Generate the Reelio icon set as static SVG files.

Run from the project root:

    venv\\Scripts\\python.exe tools\\gen_icons.py

Every icon is a 24x24 stroke drawing in neon cyan (#66FCF1) with a
transparent background, so the same file works on the dark chrome and on
the table rows. The logo is a 64x64 filled mark used as the window icon.
"""

from pathlib import Path

STROKE = "#66FCF1"
OUT_DIR = Path(__file__).resolve().parent.parent / "ui" / "assets" / "icons"

# name -> (stroke width, list of svg body elements)
ICONS = {
    # ---- sidebar ---------------------------------------------------------
    "home": (1.7, [
        '<path d="M3.4 10.6 12 3.6l8.6 7"/>',
        '<path d="M5.8 9.3V20h12.4V9.3"/>',
        '<path d="M9.6 20v-5.3h4.8V20"/>',
    ]),
    "folder": (1.7, [
        '<path d="M3.4 18.2V6.6a1.3 1.3 0 0 1 1.3-1.3h4.1l2.1 2.6h8.1a1.3 1.3 0 0 1 1.3 1.3v9a1.3 1.3 0 0 1-1.3 1.3H4.7a1.3 1.3 0 0 1-1.3-1.3Z"/>',
    ]),
    "video": (1.7, [
        '<rect x="3.4" y="5.4" width="17.2" height="13.2" rx="2.6"/>',
        '<path d="M10.2 9.2 15.4 12l-5.2 2.8Z"/>',
    ]),
    "picture": (1.7, [
        '<rect x="3.4" y="4.9" width="17.2" height="14.2" rx="2.6"/>',
        '<path d="M3.9 16.3l4.2-3.7 3.3 2.9 3.1-2.6 5.6 5"/>',
        '<circle cx="8.7" cy="9.6" r="1.5"/>',
    ]),
    "music": (1.7, [
        '<path d="M9.2 17.6V6.4l9.2-2v11.2"/>',
        '<circle cx="6.9" cy="18" r="2.3"/>',
        '<circle cx="16.1" cy="15.6" r="2.3"/>',
    ]),
    "program": (1.6, [
        '<rect x="7" y="7" width="10" height="10" rx="1.8"/>',
        '<path d="M10.2 3.4v3.6M13.8 3.4v3.6M10.2 17v3.6M13.8 17v3.6"/>',
        '<path d="M3.4 10.2h3.6M3.4 13.8h3.6M17 10.2h3.6M17 13.8h3.6"/>',
    ]),
    "document": (1.7, [
        '<path d="M6.4 3.6h6.9l4.3 4.3v12.5H6.4Z"/>',
        '<path d="M13.1 3.8v4.3h4.4"/>',
        '<path d="M9.2 12.4h5.4M9.2 15.8h5.4"/>',
    ]),
    "settings": (1.6, [
        '<circle cx="12" cy="12" r="3.3"/>',
        '<path d="M12 2.6v2.6M12 18.8v2.6M2.6 12h2.6M18.8 12h2.6"/>',
        '<path d="M5.4 5.4 7.2 7.2M16.8 16.8l1.8 1.8M18.6 5.4l-1.8 1.8M7.2 16.8l-1.8 1.8"/>',
    ]),
    "queue": (1.7, [
        '<path d="M4.2 6.6h11.4M4.2 12h11.4M4.2 17.4h7"/>',
        '<path d="M18.4 9.4 21 12l-2.6 2.6"/>',
    ]),
    "downloading": (1.8, [
        '<path d="M12 3.8v10.4"/>',
        '<path d="M7.6 10.2 12 14.6l4.4-4.4"/>',
        '<path d="M4.6 19.6h14.8"/>',
    ]),
    "paused": (2.4, [
        '<path d="M9.4 5.4v13.2M14.6 5.4v13.2"/>',
    ]),
    "finished": (1.7, [
        '<circle cx="12" cy="12" r="8.5"/>',
        '<path d="M8.2 12.3l2.7 2.7 5-5.3"/>',
    ]),
    "failed": (1.7, [
        '<circle cx="12" cy="12" r="8.5"/>',
        '<path d="M9.3 9.3l5.4 5.4M14.7 9.3l-5.4 5.4"/>',
    ]),
    "cancelled": (1.7, [
        '<circle cx="12" cy="12" r="8.5"/>',
        '<path d="M6.2 17.8 17.8 6.2"/>',
    ]),
    "batch": (1.7, [
        '<rect x="4.2" y="8.6" width="11.2" height="11.2" rx="2"/>',
        '<path d="M8.6 8.6V6.4a2 2 0 0 1 2-2h7.2a2 2 0 0 1 2 2v7.2a2 2 0 0 1-2 2h-2.2"/>',
    ]),
    "playlist": (1.7, [
        '<path d="M4 6.4h11.2M4 11.4h11.2M4 16.4h6.6"/>',
        '<path d="M15.6 13.2 20.4 16l-4.8 2.8Z"/>',
    ]),
    "torrent": (1.7, [
        '<path d="M6.4 15V9.6a5.6 5.6 0 0 1 11.2 0V15"/>',
        '<path d="M6.4 15h3.6M14 15h3.6"/>',
        '<path d="M8.2 15v2.6a1.8 1.8 0 0 0 3.6 0"/>',
    ]),
    "grabber": (1.6, [
        '<circle cx="12" cy="12" r="8.4"/>',
        '<path d="M3.6 12h16.8"/>',
        '<path d="M12 3.6c2.9 3.2 2.9 13.6 0 16.8M12 3.6c-2.9 3.2-2.9 13.6 0 16.8"/>',
    ]),
    "compressed": (1.6, [
        '<rect x="4.4" y="3.6" width="15.2" height="16.8" rx="2"/>',
        '<path d="M10 3.8h4v2.4h-4zM10 6.2h4v2.4h-4zM10 8.6h4v2.4h-4z"/>',
        '<path d="M10.4 11h3.2v2.4h-3.2z"/>',
        '<path d="M12 13.4v3.4"/>',
    ]),
    # ---- toolbar ---------------------------------------------------------
    "add": (2.0, [
        '<path d="M12 4.6v14.8M4.6 12h14.8"/>',
    ]),
    "schedule": (1.7, [
        '<circle cx="12" cy="12" r="8.5"/>',
        '<path d="M12 7.2V12l3.4 2"/>',
    ]),
    "proxy": (1.7, [
        '<path d="M10.2 13.8a3.6 3.6 0 0 0 5.1 0l2.9-2.9a3.6 3.6 0 0 0-5.1-5.1l-1.5 1.5"/>',
        '<path d="M13.8 10.2a3.6 3.6 0 0 0-5.1 0l-2.9 2.9a3.6 3.6 0 0 0 5.1 5.1l1.5-1.5"/>',
    ]),
    "download": (1.8, [
        '<path d="M12 3.8v10.4"/>',
        '<path d="M7.6 10.2 12 14.6l4.4-4.4"/>',
        '<path d="M4.6 19.6h14.8"/>',
    ]),
    "resume": (1.8, [
        '<path d="M8.2 4.9 18.4 12 8.2 19.1Z"/>',
    ]),
    "stop": (1.8, [
        '<rect x="6.4" y="6.4" width="11.2" height="11.2" rx="1.6"/>',
    ]),
    "start_all": (1.9, [
        '<path d="M5.6 5.2 12 12l-6.4 6.8"/>',
        '<path d="M12.6 5.2 19 12l-6.4 6.8"/>',
    ]),
    "pause_all": (2.4, [
        '<path d="M9.4 5.4v13.2M14.6 5.4v13.2"/>',
    ]),
    "delete": (1.7, [
        '<path d="M4.4 7.2h15.2"/>',
        '<path d="M9.6 4.4h4.8"/>',
        '<path d="M6.6 7.2l.9 12.4h9l.9-12.4"/>',
        '<path d="M10.2 10.6v5.6M13.8 10.6v5.6"/>',
    ]),
    "menu": (1.9, [
        '<path d="M4.2 7h15.6M4.2 12h15.6M4.2 17h15.6"/>',
    ]),
}

SVG_TEMPLATE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
    'width="24" height="24" fill="none" stroke="{stroke}" '
    'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round">\n'
    "{body}\n"
    "</svg>\n"
)

LOGO = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <defs>
    <linearGradient id="reelioMark" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#66FCF1"/>
      <stop offset="1" stop-color="#45A29E"/>
    </linearGradient>
  </defs>
  <rect x="3" y="3" width="58" height="58" rx="15" fill="url(#reelioMark)"/>
  <circle cx="32" cy="32" r="22" fill="none" stroke="#0B0C10" stroke-opacity="0.22" stroke-width="1.6"/>
  <path d="M26 20.4 45.4 32 26 43.6Z" fill="#0B0C10"/>
  <path d="M14.4 32h3.2M46.4 32h3.2" stroke="#0B0C10" stroke-width="2.6" stroke-linecap="round"/>
</svg>
"""


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, (width, body) in ICONS.items():
        svg = SVG_TEMPLATE.format(
            stroke=STROKE, width=width, body="\n".join("  " + e for e in body)
        )
        (OUT_DIR / f"{name}.svg").write_text(svg, encoding="utf-8")
    (OUT_DIR / "logo.svg").write_text(LOGO, encoding="utf-8")
    print(f"wrote {len(ICONS) + 1} icons to {OUT_DIR}")


if __name__ == "__main__":
    main()
