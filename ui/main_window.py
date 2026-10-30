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
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.queue import Queue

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
        layout.addWidget(self.table)

        self.status_label = QLabel("Ready")
        layout.addWidget(self.status_label)

        self.setCentralWidget(central)

        self.queue = Queue("reelio.db", max_concurrent=2)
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
        self.table.setCellWidget(row, 3, QPushButton("⋮"))

        if url.lower().endswith(ENGINE_A_EXTENSIONS):
            dest = url.split("/")[-1] or "download.bin"
        else:
            dest = "media_download.mp4"
        jid = self.queue.add(url, dest)
        url_item.setData(Qt.UserRole, jid)
        self.queue.start(jid, self._on_progress)
        return row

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
        QMessageBox.information(self, "Settings", "Settings coming soon")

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
