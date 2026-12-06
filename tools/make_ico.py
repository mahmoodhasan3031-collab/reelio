"""Render the Reelio brand mark into a multi-resolution Windows icon.

Run from the project root:

    venv\\Scripts\\python.exe tools\\make_ico.py

Reads ``ui/assets/reelio_logo.svg`` (the single source of truth for the
brand) and writes ``ui/assets/reelio.ico`` with every size Windows asks
for: 16 px for the title bar / menus, 24-48 px for the taskbar and Alt-Tab,
256 px for Explorer's large-icon and installer views.

Rendering goes through Qt's SVG engine (already a project dependency) and
Pillow only packs the resulting PNGs into the .ico container, so the icon
is byte-for-byte reproducible from the SVG.
"""

import io
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SVG_PATH = ROOT / "ui" / "assets" / "reelio_logo.svg"
ICO_PATH = ROOT / "ui" / "assets" / "reelio.ico"
SIZES = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)

# Qt needs a platform plugin even when it only paints into an image buffer.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PIL import Image  # noqa: E402
from PySide6.QtCore import QBuffer, QIODevice, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QGuiApplication, QImage, QPainter  # noqa: E402
from PySide6.QtSvg import QSvgRenderer  # noqa: E402


def render_size(renderer: QSvgRenderer, size: int) -> Image.Image:
    """Render the SVG at ``size`` x ``size`` and hand back a PIL image."""
    image = QImage(size, size, QImage.Format_ARGB32)
    image.fill(Qt.transparent)

    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()

    buffer = QBuffer()
    buffer.open(QIODevice.WriteOnly)
    image.save(buffer, "PNG")
    return Image.open(io.BytesIO(bytes(buffer.data()))).convert("RGBA")


def main() -> int:
    if not SVG_PATH.is_file():
        print(f"missing brand asset: {SVG_PATH}", file=sys.stderr)
        return 1

    app = QGuiApplication.instance() or QGuiApplication([])
    renderer = QSvgRenderer(str(SVG_PATH))
    if not renderer.isValid():
        print(f"invalid SVG: {SVG_PATH}", file=sys.stderr)
        return 1

    frames = [render_size(renderer, size) for size in SIZES]

    # Pillow writes the largest frame, then matches each requested size from
    # append_images, embedding small sizes as BMP and 256 px as PNG.
    frames[-1].save(
        ICO_PATH,
        format="ICO",
        sizes=[(size, size) for size in SIZES],
        append_images=frames[:-1],
    )
    app.quit()

    print(f"wrote {ICO_PATH} ({ICO_PATH.stat().st_size:,} bytes, {len(SIZES)} sizes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
