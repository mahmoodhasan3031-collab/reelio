import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from core.updater import CURRENT_VERSION
from ui.icons import get_icon
from ui.main_window import MainWindow

# Windows groups taskbar buttons by AppUserModelID. Without an explicit one
# the frozen exe inherits python.exe's identity (or none), so the taskbar
# shows the generic Python/host icon instead of the Reelio mark.
APP_ID = "Reelio.DownloadManager.1"


def _asset_dir() -> Path:
    """ui/assets in source tree, and in _internal/... for the frozen build."""
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        return Path(bundle) / "ui" / "assets"
    return Path(__file__).resolve().parent / "ui" / "assets"


def _app_icon() -> QIcon:
    """Multi-resolution .ico for Windows chrome, SVG brand mark as fallback."""
    ico = _asset_dir() / "reelio.ico"
    if ico.is_file():
        return QIcon(str(ico))
    svg = _asset_dir() / "reelio_logo.svg"
    if svg.is_file():
        return QIcon(str(svg))
    return get_icon("logo")


def _set_app_user_model_id() -> None:
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except Exception:
        # Cosmetic only: a failure here never blocks startup.
        pass


def main():
    _set_app_user_model_id()

    app = QApplication(sys.argv)
    app.setApplicationName("Reelio")
    app.setApplicationVersion(CURRENT_VERSION)
    # Fusion gives the QSS themes a consistent base across Windows styles.
    app.setStyle("Fusion")
    # Brand mark for the taskbar, Alt-Tab and window chrome.
    icon = _app_icon()
    app.setWindowIcon(icon)

    # Reelio is free to use: the app opens straight into the main window.
    # The old Ed25519 activation gate (core/license.py, ui/activate_dialog.py)
    # is kept in the tree but is no longer imported or called anywhere.
    window = MainWindow()
    window.setWindowIcon(icon)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
