"""Branded licence activation screen shown before the main window.

The old gate used QInputDialog, which looked like a raw Windows script
prompt and gave no hint about what the key is or where to get one. This
dialog explains the gate, offers a paste shortcut and a purchase link, and
reports a bad key inline instead of popping an error box.
"""

import time

from PySide6.QtCore import QRectF, Qt, QUrl
from PySide6.QtGui import (
    QBrush,
    QColor,
    QDesktopServices,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
)
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.license import PREFIX, verify_and_register
from ui import languages
from ui.settings_dialog import load_config, save_config

BUY_URL = "https://github.com/mahmoodhasan3031-collab/reelio"

# The download history only exists once MainWindow runs, which happens after
# activation. Say so instead of leaving a blank app behind the gate.
# Kept here (rather than ui/languages.py) because this change is scoped to
# the activation flow.
_HISTORY_HINT = {
    "en": "Activate to see your download history.",
    "bn": "আপনার ডাউনলোডের ইতিহাস দেখতে সক্রিয় করুন।",
}

# Self-contained styling: the gate runs before MainWindow applies a theme,
# so it cannot rely on the app's global QSS.
_STYLE = """
#activateRoot { background-color: #ffffff; }
#activateHead {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                                stop:0 #eff6ff, stop:1 #f5f3ff);
    border: none;
    border-bottom: 1px solid #e2e8f0;
}
#activateCard { background-color: #ffffff; border: none; }
#activateTitle {
    color: #0f172a;
    font-size: 20px;
    font-weight: 800;
}
#activateLead {
    color: #334155;
    font-size: 13px;
}
#activateMuted {
    color: #64748b;
    font-size: 12px;
}
#activateFieldLabel {
    color: #475569;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1px;
}
QLineEdit#activateKey {
    background-color: #f8fafc;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    border-radius: 10px;
    padding: 10px 12px;
    font-family: Consolas, "Courier New", monospace;
    font-size: 13px;
    selection-background-color: #3b82f6;
    selection-color: #ffffff;
}
QLineEdit#activateKey:focus { border: 1px solid #3b82f6; background-color: #ffffff; }
#activateError {
    color: #dc2626;
    font-size: 12px;
    font-weight: 600;
}
QPushButton#activatePaste {
    background-color: #f1f5f9;
    color: #1e293b;
    border: 1px solid #e2e8f0;
    border-radius: 9px;
    padding: 9px 14px;
    font-weight: 600;
}
QPushButton#activatePaste:hover { background-color: #e2e8f0; }
QPushButton#activateBuy {
    background-color: transparent;
    color: #2563eb;
    border: 1px solid #bfdbfe;
    border-radius: 9px;
    padding: 9px 14px;
    font-weight: 600;
}
QPushButton#activateBuy:hover { background-color: #eff6ff; }
QPushButton#activateGo {
    background-color: #2563eb;
    color: #ffffff;
    border: none;
    border-radius: 10px;
    padding: 11px 22px;
    font-size: 13px;
    font-weight: 700;
}
QPushButton#activateGo:hover { background-color: #1d4ed8; }
QPushButton#activateGo:pressed { background-color: #1e40af; }
QPushButton#activateQuit {
    background-color: transparent;
    color: #64748b;
    border: none;
    padding: 9px 12px;
    font-weight: 600;
}
QPushButton#activateQuit:hover { color: #0f172a; }
"""


class _Logo(QWidget):
    """Brand mark painted in code so the build needs no image assets."""

    def __init__(self, size: int = 72, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)

        rect = QRectF(2, 2, self.width() - 4, self.height() - 4)
        grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
        grad.setColorAt(0.0, QColor("#3b82f6"))
        grad.setColorAt(1.0, QColor("#8b5cf6"))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(grad))
        p.drawRoundedRect(rect, 18, 18)

        # Film strip punched holes down both sides.
        p.setBrush(QColor(255, 255, 255, 90))
        hole_w, hole_h = rect.width() * 0.11, rect.height() * 0.10
        for i in range(3):
            y = rect.top() + rect.height() * (0.18 + i * 0.26)
            p.drawRoundedRect(QRectF(rect.left() + rect.width() * 0.10, y, hole_w, hole_h), 2, 2)
            p.drawRoundedRect(
                QRectF(rect.right() - rect.width() * 0.21, y, hole_w, hole_h), 2, 2
            )

        # Play triangle in the middle.
        triangle = QPainterPath()
        cx, cy = rect.center().x(), rect.center().y()
        w, h = rect.width() * 0.30, rect.height() * 0.34
        triangle.moveTo(cx - w * 0.55, cy - h / 2)
        triangle.lineTo(cx - w * 0.55, cy + h / 2)
        triangle.lineTo(cx + w * 0.75, cy)
        triangle.closeSubpath()
        p.setBrush(QColor("#ffffff"))
        p.drawPath(triangle)
        p.setPen(QPen(QColor(255, 255, 255, 60), 1))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(rect, 18, 18)


class ActivateDialog(QDialog):
    """Ask for, verify, register and persist a Reelio licence key.

    notice_result: the verify_and_register() dict for a *stored* key that
    failed validation at launch. Its reason is shown inline so an expired or
    tampered key explains itself instead of looking like a fresh install.
    """

    def __init__(
        self, config: dict = None, parent=None, notice_result: dict = None
    ):
        super().__init__(parent)
        config = config or {}
        self.config = dict(config)
        lang = (config.get("language") or "en").lower()
        self.lang_code = "bn" if lang == "bn" else "en"
        self.tr = dict(languages.BENGALI if lang == "bn" else languages.ENGLISH)
        self._notice = notice_result

        self.setWindowTitle(self._t("activation_title"))
        self.setObjectName("activateRoot")
        self.setStyleSheet(_STYLE)
        self.setMinimumWidth(500)
        self.setWindowFlag(Qt.WindowContextHelpButtonHint, False)

        self.payload = None
        self._build()

        if self._notice is not None:
            self._set_error(self._notice_text())

        # Pre-fill from the clipboard so a copied key is one click away.
        clipboard_text = QApplication.clipboard().text().strip()
        if clipboard_text.startswith(PREFIX + "."):
            self.key_edit.setText(clipboard_text)

    # ---- i18n -----------------------------------------------------------

    def _t(self, key: str) -> str:
        return self.tr.get(key) or languages.ENGLISH.get(key) or key

    # ---- UI -------------------------------------------------------------

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_header())

        body = QFrame()
        body.setObjectName("activateCard")
        card = QVBoxLayout(body)
        card.setContentsMargins(30, 22, 30, 24)
        card.setSpacing(10)

        lead = QLabel(self._t("activation_welcome"))
        lead.setObjectName("activateLead")
        lead.setWordWrap(True)
        card.addWidget(lead)

        hint = QLabel(self._t("activation_how"))
        hint.setObjectName("activateMuted")
        hint.setWordWrap(True)
        card.addWidget(hint)

        history = QLabel(_HISTORY_HINT.get(self.lang_code, _HISTORY_HINT["en"]))
        history.setObjectName("activateMuted")
        history.setWordWrap(True)
        card.addWidget(history)

        card.addSpacing(8)

        field_label = QLabel(self._t("activation_key_label"))
        field_label.setObjectName("activateFieldLabel")
        card.addWidget(field_label)

        self.key_edit = QLineEdit()
        self.key_edit.setObjectName("activateKey")
        self.key_edit.setPlaceholderText(self._t("activation_placeholder"))
        self.key_edit.setClearButtonEnabled(True)
        self.key_edit.returnPressed.connect(self._on_activate)
        self.key_edit.textEdited.connect(lambda _: self._set_error(None))
        card.addWidget(self.key_edit)

        self.error_label = QLabel("")
        self.error_label.setObjectName("activateError")
        self.error_label.setWordWrap(True)
        self.error_label.setVisible(False)
        card.addWidget(self.error_label)

        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        self.btn_paste = QPushButton(self._t("activation_paste"))
        self.btn_paste.setObjectName("activatePaste")
        self.btn_paste.setCursor(Qt.PointingHandCursor)
        self.btn_paste.clicked.connect(self._paste_from_clipboard)
        self.btn_buy = QPushButton(self._t("activation_buy"))
        self.btn_buy.setObjectName("activateBuy")
        self.btn_buy.setCursor(Qt.PointingHandCursor)
        self.btn_buy.clicked.connect(self._open_buy_page)
        buttons.addWidget(self.btn_paste)
        buttons.addWidget(self.btn_buy)
        buttons.addStretch(1)
        card.addLayout(buttons)

        card.addSpacing(10)

        footer = QHBoxLayout()
        footer.setSpacing(8)
        self.btn_quit = QPushButton(self._t("activation_quit"))
        self.btn_quit.setObjectName("activateQuit")
        self.btn_quit.setCursor(Qt.PointingHandCursor)
        self.btn_quit.clicked.connect(self.reject)
        self.btn_activate = QPushButton(self._t("activation_activate"))
        self.btn_activate.setObjectName("activateGo")
        self.btn_activate.setCursor(Qt.PointingHandCursor)
        self.btn_activate.setDefault(True)
        self.btn_activate.clicked.connect(self._on_activate)
        footer.addWidget(self.btn_quit)
        footer.addStretch(1)
        footer.addWidget(self.btn_activate)
        card.addLayout(footer)

        root.addWidget(body)
        self.key_edit.setFocus(Qt.OtherFocusReason)

    def _build_header(self) -> QWidget:
        header = QFrame()
        header.setObjectName("activateHead")
        header.setFixedHeight(132)
        lay = QHBoxLayout(header)
        lay.setContentsMargins(28, 20, 28, 20)
        lay.setSpacing(16)

        lay.addWidget(_Logo(72), 0, Qt.AlignVCenter)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        title = QLabel(self._t("activation_app"))
        title.setObjectName("activateTitle")
        subtitle = QLabel(self._t("activation_tagline"))
        subtitle.setObjectName("activateMuted")
        text_col.addStretch(1)
        text_col.addWidget(title)
        text_col.addWidget(subtitle)
        text_col.addStretch(1)
        lay.addLayout(text_col, 1)
        return header

    # ---- behaviour ------------------------------------------------------

    def _set_error(self, message):
        self.error_label.setText(message or "")
        self.error_label.setVisible(bool(message))

    def _paste_from_clipboard(self):
        text = QApplication.clipboard().text().strip()
        if not text:
            self._set_error(self._t("activation_clipboard_empty"))
            return
        self.key_edit.setText(text)
        self._set_error(None)
        self.key_edit.setFocus(Qt.OtherFocusReason)
        self.key_edit.setCursorPosition(len(self.key_edit.text()))

    def _open_buy_page(self):
        QDesktopServices.openUrl(QUrl(BUY_URL))

    def _reason_text(self, reason: str, payload: dict = None) -> str:
        mapping = {
            "format": "activation_error_format",
            "bad_payload": "activation_error_invalid",
            "bad_signature": "activation_error_invalid",
            "expired": "activation_error_expired",
            "device_limit": "activation_error_device_limit",
        }
        text = self._t(mapping.get(reason, "activation_error_invalid"))
        expires = (payload or {}).get("expires")
        if reason == "expired" and expires:
            text = f"{text} ({expires})"
        return text

    def _notice_text(self) -> str:
        """Explain why the stored key sent the user back to this screen."""
        result = self._notice or {}
        return self._reason_text(
            result.get("reason", ""), result.get("payload")
        )

    def _persist_license(self, key: str) -> None:
        """Save the activated key so the next launch can skip this dialog.

        Merged into the config on disk (not overwritten) so settings written
        elsewhere — download folder, theme, language, proxy — survive.
        """
        cfg = load_config()
        cfg["license_key"] = key
        cfg["license_activated_at"] = int(time.time())
        save_config(cfg)
        self.config = cfg

    def _on_activate(self):
        key = self.key_edit.text().strip()
        if not key:
            self._set_error(self._t("activation_error_empty"))
            self.key_edit.setFocus(Qt.OtherFocusReason)
            return

        self.btn_activate.setEnabled(False)
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            result = verify_and_register(key)
        finally:
            QApplication.restoreOverrideCursor()
            self.btn_activate.setEnabled(True)

        if not result.get("valid"):
            self._set_error(
                self._reason_text(result.get("reason", ""), result.get("payload"))
            )
            self.key_edit.setFocus(Qt.OtherFocusReason)
            self.key_edit.selectAll()
            return

        self._persist_license(key)
        self.payload = result.get("payload")
        self.accept()
