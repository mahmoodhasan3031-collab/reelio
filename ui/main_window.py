import os
from pathlib import Path

os.environ["PATH"] = (
    os.environ.get("PATH", "")
    + os.pathsep
    + str(Path(__file__).resolve().parent.parent / "tools" / "bin")
)

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.queue import Queue
from ui.settings_dialog import SettingsDialog, load_config
from ui.themes import DARK_QSS, LIGHT_QSS

ENGINE_A_EXTENSIONS = (
    ".mp4",
    ".zip",
    ".exe",
    ".pdf",
    ".bin",
    ".7z",
    ".rar",
    ".iso",
    ".mp3",
    ".dat",
)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Reelio — Download Manager")
        self.setMinimumSize(900, 600)

        central = QWidget()
        layout = QVBoxLayout(central)

        top = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Paste URL here")
        self.btn_add = QPushButton("Add")
        self.btn_download = QPushButton("Download")
        self.btn_settings = QPushButton("Settings")
        top.addWidget(self.url_input, 1)
        top.addWidget(self.btn_add)
        top.addWidget(self.btn_download)
        top.addWidget(self.btn_settings)
        layout.addLayout(top)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["URL", "Status", "Progress", "Actions"])
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        layout.addWidget(self.table)

        self.status_label = QLabel("Ready")
        layout.addWidget(self.status_label)

        self.setCentralWidget(central)

        self.config = load_config()
        self.download_folder = self.config.get("download_folder") or os.getcwd()
        os.makedirs(self.download_folder, exist_ok=True)
        self._apply_theme(self.config.get("theme"))

        self.queue = Queue("reelio.db", max_concurrent=2, out_dir=self.download_folder)
        self._latest = {}
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._refresh_table)
        self.timer.start(1000)  # 1 second refresh

        self.btn_add.clicked.connect(self.on_add_clicked)
        self.btn_download.clicked.connect(self.on_add_clicked)
        self.btn_settings.clicked.connect(self.on_settings_clicked)

    def add_job(self, url: str, status: str = "pending"):
        row = self.table.rowCount()
        self.table.insertRow(row)
        url_item = QTableWidgetItem(url)
        self.table.setItem(row, 0, url_item)
        self.table.setItem(row, 1, QTableWidgetItem(status))
        self.table.setItem(row, 2, QTableWidgetItem("0%"))

        if url.lower().endswith(ENGINE_A_EXTENSIONS):
            dest = os.path.join(
                self.download_folder, url.split("/")[-1] or "download.bin"
            )
        else:
            dest = "media_download.mp4"
        jid = self.queue.add(url, dest)
        url_item.setData(Qt.UserRole, jid)
        self._add_action_buttons(row, jid)
        self.queue.start(jid, self._on_progress)
        return row

    def _add_action_buttons(self, row: int, jid: str):
        panel = QWidget()
        lay = QHBoxLayout(panel)
        lay.setContentsMargins(2, 0, 2, 0)
        lay.setSpacing(2)
        pause_btn = QPushButton("Pause")
        resume_btn = QPushButton("Resume")
        cancel_btn = QPushButton("Cancel")
        pause_btn.clicked.connect(lambda: self.queue.pause(jid))
        resume_btn.clicked.connect(lambda: self.queue.resume(jid))
        cancel_btn.clicked.connect(lambda: self.queue.cancel(jid))
        for b in (pause_btn, resume_btn, cancel_btn):
            lay.addWidget(b)
        self.table.setCellWidget(row, 3, panel)

    def update_job(self, row: int, status: str = None, progress: int = None):
        if status is not None:
            self.table.item(row, 1).setText(status)
        if progress is not None:
            self.table.item(row, 2).setText(f"{progress}%")

    def on_add_clicked(self):
        url = self.url_input.text().strip()
        if not url:
            return
        self.add_job(url)
        self.url_input.clear()

    def on_settings_clicked(self):
        dlg = SettingsDialog(self.config, self)
        dlg.settings_saved.connect(self._apply_settings)
        dlg.exec()

    def _apply_settings(self, cfg: dict):
        self.config = cfg
        self.download_folder = cfg.get("download_folder") or os.getcwd()
        os.makedirs(self.download_folder, exist_ok=True)
        self.queue.out_dir = self.download_folder
        self._apply_theme(cfg.get("theme"))
        self.status_label.setText(
            f"Settings saved — downloads go to: {self.download_folder}"
        )

    def _apply_theme(self, theme):
        t = (theme or "system").lower()
        if t == "dark":
            self.setStyleSheet(DARK_QSS)
        elif t == "light":
            self.setStyleSheet(LIGHT_QSS)
        else:
            self.setStyleSheet("")

    def _on_progress(self, jid, done, total):
        # Runs on the download thread — no widget access here.
        # _refresh_table (QTimer, GUI thread) renders queue state.
        self._latest[jid] = (done, total)

    def _refresh_table(self):
        jobs = {j["id"]: j for j in self.queue.list_jobs()}
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if item is None:
                continue
            jid = item.data(Qt.UserRole)
            if not jid or jid not in jobs:
                continue
            j = jobs[jid]
            status_text = j["status"]
            if status_text == "failed" and j.get("error"):
                status_text = f"failed: {j['error'][:60]}"
            self.table.item(row, 1).setText(status_text)
            done, total = j.get("done", 0), j.get("total", 0)
            if j["status"] == "done":
                pct = 100
            elif total > 0:
                pct = int(done * 100 / total)
            else:
                pct = 0
            self.table.item(row, 2).setText(f"{pct}%")
