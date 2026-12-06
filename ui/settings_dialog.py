import json
import os
from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ui.languages import BENGALI, ENGLISH

CONFIG_PATH = Path.home() / ".reelio" / "config.json"


def load_config() -> dict:
    try:
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        return cfg if isinstance(cfg, dict) else {}
    except Exception:
        return {}


def save_config(cfg: dict) -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")


class SettingsDialog(QDialog):
    settings_saved = Signal(dict)

    def __init__(self, current: dict = None, parent=None):
        super().__init__(parent)
        current = current or {}
        lang = (current.get("language") or "en").lower()
        tr = BENGALI if lang == "bn" else ENGLISH

        self.setWindowTitle(tr["settings_title"])
        self.setMinimumWidth(420)
        current = current or {}

        layout = QVBoxLayout(self)
        form = QFormLayout()

        folder_row = QWidget()
        row = QHBoxLayout(folder_row)
        row.setContentsMargins(0, 0, 0, 0)
        self.folder_edit = QLineEdit(current.get("download_folder") or os.getcwd())
        browse_btn = QPushButton(tr["browse"])
        browse_btn.clicked.connect(self._browse)
        row.addWidget(self.folder_edit, 1)
        row.addWidget(browse_btn)
        form.addRow(tr["download_folder"], folder_row)

        self.lang_combo = QComboBox()
        self.lang_combo.addItem("English", "en")
        self.lang_combo.addItem("বাংলা", "bn")
        idx = self.lang_combo.findData(lang)
        self.lang_combo.setCurrentIndex(idx if idx >= 0 else 0)
        form.addRow(tr["language"], self.lang_combo)

        self.proxy_edit = QLineEdit((current.get("proxy_url") or "").strip())
        self.proxy_edit.setPlaceholderText("http://127.0.0.1:8080")
        form.addRow(tr["settings_proxy"], self.proxy_edit)

        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Light", "Dark", "System"])
        self.theme_combo.setCurrentText(current.get("theme") or "System")
        form.addRow(tr["theme"], self.theme_combo)

        layout.addLayout(form)

        self.btn_save = QPushButton(tr["save"])
        self.btn_cancel = QPushButton(tr["cancel"])
        self.btn_save.setDefault(True)
        self.btn_save.clicked.connect(self._on_save)
        self.btn_cancel.clicked.connect(self.reject)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(self.btn_save)
        buttons.addWidget(self.btn_cancel)
        layout.addLayout(buttons)

    def _browse(self):
        start = self.folder_edit.text() or os.getcwd()
        folder = QFileDialog.getExistingDirectory(self, "Select Download Folder", start)
        if folder:
            self.folder_edit.setText(folder)

    def values(self) -> dict:
        return {
            "download_folder": self.folder_edit.text().strip() or os.getcwd(),
            "language": self.lang_combo.currentData() or "en",
            "proxy_url": self.proxy_edit.text().strip(),
            "theme": self.theme_combo.currentText(),
        }

    def _on_save(self):
        # Merge into the persisted config instead of replacing it: keys this
        # dialog does not own (license_key, license_activated_at) must survive
        # a settings save, otherwise users would be asked for their key again.
        cfg = load_config()
        cfg.update(self.values())
        save_config(cfg)
        self.settings_saved.emit(cfg)
        self.accept()
