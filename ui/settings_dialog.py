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
        self.setWindowTitle("Settings")
        self.setMinimumWidth(420)
        current = current or {}

        layout = QVBoxLayout(self)
        form = QFormLayout()

        folder_row = QWidget()
        row = QHBoxLayout(folder_row)
        row.setContentsMargins(0, 0, 0, 0)
        self.folder_edit = QLineEdit(current.get("download_folder") or os.getcwd())
        browse_btn = QPushButton("Browse")
        browse_btn.clicked.connect(self._browse)
        row.addWidget(self.folder_edit, 1)
        row.addWidget(browse_btn)
        form.addRow("Download Folder", folder_row)

        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Light", "Dark", "System"])
        self.theme_combo.setCurrentText(current.get("theme") or "System")
        form.addRow("Theme", self.theme_combo)

        layout.addLayout(form)

        self.btn_save = QPushButton("Save")
        self.btn_cancel = QPushButton("Cancel")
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
            "theme": self.theme_combo.currentText(),
        }

    def _on_save(self):
        cfg = self.values()
        save_config(cfg)
        self.settings_saved.emit(cfg)
        self.accept()
