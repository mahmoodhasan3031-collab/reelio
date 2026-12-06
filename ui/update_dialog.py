"""Upgrade prompt shown when GitHub has a newer Reelio release.

The dialog owns the download so the main window stays untouched: it streams
the installer on a background thread, reports progress, then hands over to
the setup and quits the running app.
"""

import threading

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from core import updater
from ui import languages
from ui.icons import get_icon, get_pixmap
from ui.themes import DARK_VARS, LIGHT_QSS, LIGHT_VARS

_QSS = """
QDialog#updateDialog {{ background-color: {bg}; }}

#updateHeader {{
    background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:1,
                                stop:0 #11998E, stop:1 #38EF7D);
    border-radius: 10px;
}}
#updateEyebrow {{
    color: rgba(255, 255, 255, 0.85);
    font-size: 8pt;
    font-weight: 800;
}}
#updateHeadline {{ color: #FFFFFF; font-size: 18pt; font-weight: 800; }}
#updateVersion {{ color: #FFFFFF; font-size: 10pt; font-weight: 700; }}

#updateMsg {{ color: {text}; font-size: 10.5pt; }}

#notesBox {{
    background-color: {input_bg};
    border: 1px solid {border};
    border-radius: 8px;
    color: {muted};
    padding: 8px;
    font-size: 9.5pt;
}}
#updateStatus {{ color: {muted}; font-size: 9pt; }}

QProgressBar {{
    background-color: {progress_bg};
    border: none;
    border-radius: 5px;
}}
QProgressBar::chunk {{
    border-radius: 5px;
    background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0,
                                stop:0 #11998E, stop:1 #38EF7D);
}}

QPushButton#primaryUpdate {{
    background-color: #11998E;
    color: #FFFFFF;
    border: none;
    border-radius: 8px;
    padding: 0 20px;
    font-weight: 700;
    min-height: 38px;
}}
QPushButton#primaryUpdate:hover {{ background-color: #14B8A6; }}
QPushButton#primaryUpdate:pressed {{ background-color: #0E7C7B; }}
QPushButton#primaryUpdate:disabled {{ background-color: {progress_bg}; color: {faint}; }}

QPushButton#laterUpdate {{
    background-color: transparent;
    color: {muted};
    border: 1px solid {border_strong};
    border-radius: 8px;
    padding: 0 18px;
    font-weight: 600;
    min-height: 38px;
}}
QPushButton#laterUpdate:hover {{ color: {text}; border-color: {accent}; }}
QPushButton#laterUpdate:disabled {{ color: {faint}; border-color: {border}; }}
"""


class _DownloadWorker(QObject):
    """Streams the installer off the GUI thread; results arrive as signals."""

    progressed = Signal(int, int)
    finished = Signal(str)
    failed = Signal(str)

    def __init__(self, url: str, parent=None):
        super().__init__(parent)
        self.url = url

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        try:
            path = updater.download_update(self.url, self.progressed.emit)
        except Exception as e:
            self.failed.emit(str(e) or e.__class__.__name__)
            return
        self.finished.emit(path)


def _theme_vars(widget) -> dict:
    """Light palette when the owner window uses the light theme."""
    sheet = widget.styleSheet() if widget is not None else ""
    return LIGHT_VARS if sheet == LIGHT_QSS else DARK_VARS


class UpdateDialog(QDialog):
    def __init__(self, info: dict, lang: dict, parent=None):
        super().__init__(parent)
        self.info = info
        self.lang = lang or {}
        self._worker = None

        self.setObjectName("updateDialog")
        self.setWindowTitle(self._t("update_available_title"))
        self.setWindowIcon(get_icon("logo"))
        self.setMinimumWidth(540)
        self.setWindowFlag(Qt.WindowContextHelpButtonHint, False)
        self.setStyleSheet(_QSS.format(**_theme_vars(parent)))

        self._build_ui()

    # ---- i18n -----------------------------------------------------------

    def _t(self, key: str) -> str:
        return self.lang.get(key) or languages.ENGLISH.get(key) or key

    # ---- layout ---------------------------------------------------------

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        header = QFrame()
        header.setObjectName("updateHeader")
        head = QHBoxLayout(header)
        head.setContentsMargins(20, 16, 20, 16)
        head.setSpacing(14)

        mark = QLabel()
        mark.setPixmap(get_pixmap("logo", 46))
        mark.setFixedSize(46, 46)
        mark.setScaledContents(True)
        head.addWidget(mark)

        titles = QVBoxLayout()
        titles.setSpacing(2)
        eyebrow = QLabel(self._t("update_available_title").upper())
        eyebrow.setObjectName("updateEyebrow")
        headline = QLabel("Reelio")
        headline.setObjectName("updateHeadline")
        version = QLabel(str(self.info.get("version") or ""))
        version.setObjectName("updateVersion")
        titles.addWidget(eyebrow)
        titles.addWidget(headline)
        titles.addWidget(version)
        head.addLayout(titles, 1)

        outer.addSpacing(18)
        row = QHBoxLayout()
        row.setContentsMargins(18, 0, 18, 0)
        row.addWidget(header)
        outer.addLayout(row)

        body = QVBoxLayout()
        body.setContentsMargins(22, 16, 22, 18)
        body.setSpacing(12)

        msg = QLabel(
            self._t("update_available_msg").format(
                version=self.info.get("version") or ""
            )
        )
        msg.setObjectName("updateMsg")
        msg.setWordWrap(True)
        body.addWidget(msg)

        notes = (self.info.get("notes") or "").strip()
        if notes:
            box = QTextEdit()
            box.setObjectName("notesBox")
            box.setReadOnly(True)
            try:
                box.setMarkdown(notes)
            except Exception:
                box.setPlainText(notes)
            # Height follows the notes (two short lines should not leave a
            # big empty card), capped so long release notes still scroll.
            box.document().setTextWidth(440)
            wanted = int(box.document().size().height()) + 26
            box.setFixedHeight(max(70, min(168, wanted)))
            body.addWidget(box)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(10)
        self.progress.setVisible(False)
        body.addWidget(self.progress)

        self.status = QLabel("")
        self.status.setObjectName("updateStatus")
        self.status.setWordWrap(True)
        self.status.setVisible(False)
        body.addWidget(self.status)

        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        buttons.addStretch(1)
        self.btn_later = QPushButton(self._t("btn_later"))
        self.btn_later.setObjectName("laterUpdate")
        # "&&" keeps a literal ampersand: Qt reads a lone "&" as a mnemonic.
        self.btn_now = QPushButton(self._t("btn_update_now").replace("&", "&&"))
        self.btn_now.setObjectName("primaryUpdate")
        self.btn_now.setIcon(get_icon("download"))
        self.btn_now.setDefault(True)
        for btn in (self.btn_later, self.btn_now):
            btn.setCursor(Qt.PointingHandCursor)
            btn.setMinimumWidth(118)
        buttons.addWidget(self.btn_later)
        buttons.addWidget(self.btn_now)
        body.addLayout(buttons)

        outer.addLayout(body)

        self.btn_later.clicked.connect(self.reject)
        self.btn_now.clicked.connect(self._start_download)

        self._fit()

    def _fit(self):
        """Size to the layout's own hint so nothing gets squeezed.

        QDialog.adjustSize() can settle below the layout hint when a
        word-wrapped label shrinks, which painted the notes card under the
        buttons. Asking the layout directly keeps every row at its size.
        """
        lay = self.layout()
        if lay is None:
            return
        lay.activate()
        height = max(lay.sizeHint().height(), lay.minimumSize().height())
        # Also floor the minimum: a later resize must not squeeze the rows.
        self.setMinimumHeight(height)
        self.resize(540, height)

    # ---- download flow --------------------------------------------------

    def _start_download(self):
        self.btn_now.setDisabled(True)
        self.btn_later.setDisabled(True)
        self.progress.setVisible(True)
        self.progress.setRange(0, 0)  # busy until the first chunk lands
        self.status.setVisible(True)
        self.status.setText(self._t("downloading_update").format(percent=0))
        self._fit()

        self._worker = _DownloadWorker(self.info.get("url") or "", self)
        self._worker.progressed.connect(self._on_progress)
        self._worker.finished.connect(self._on_downloaded)
        self._worker.failed.connect(self._on_failed)
        self._worker.start()

    def _on_progress(self, done: int, total: int):
        if total > 0:
            percent = int(done * 100 / total)
            self.progress.setRange(0, 100)
            self.progress.setValue(percent)
        else:
            percent = int(done / 1048576)
        self.status.setText(self._t("downloading_update").format(percent=percent))

    def _on_downloaded(self, path: str):
        self.progress.setRange(0, 100)
        self.progress.setValue(100)
        if updater.launch_installer(path):
            # The setup replaces the exe; leave memory so it can.
            self.accept()
            app = QApplication.instance()
            if app is not None:
                app.quit()
        else:
            self._on_failed(path)

    def _on_failed(self, error: str):
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.status.setText(self._t("update_failed").format(error=error[:200]))
        self.btn_now.setDisabled(False)
        self.btn_later.setDisabled(False)
        self._fit()
