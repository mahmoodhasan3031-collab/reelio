import os
from pathlib import Path

os.environ["PATH"] = (
    os.environ.get("PATH", "")
    + os.pathsep
    + str(Path(__file__).resolve().parent.parent / "tools" / "bin")
)

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QFrame,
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
from ui.custom_widgets import JobCard, SpeedProgressBar, SpeedSparkline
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
        self.setMinimumSize(980, 640)
        self.resize(1120, 700)

        central = QWidget()
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---- Sidebar -------------------------------------------------
        self.sidebar = QFrame()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(200)
        side = QVBoxLayout(self.sidebar)
        side.setContentsMargins(12, 18, 12, 14)
        side.setSpacing(4)

        brand = QLabel("🎬  Reelio")
        brand.setObjectName("brand")
        side.addWidget(brand)
        side.addSpacing(14)

        self.btn_nav_downloads = QPushButton("⬇  Downloads")
        self.btn_nav_downloads.setObjectName("navBtn")
        self.btn_nav_downloads.setCheckable(True)
        self.btn_nav_downloads.setChecked(True)
        self.btn_nav_downloads.setCursor(Qt.PointingHandCursor)
        side.addWidget(self.btn_nav_downloads)

        self.btn_settings = QPushButton("⚙  Settings")
        self.btn_settings.setObjectName("navBtn")
        self.btn_settings.setCheckable(True)
        self.btn_settings.setCursor(Qt.PointingHandCursor)
        side.addWidget(self.btn_settings)

        side.addStretch(1)
        version = QLabel("v1.0.0")
        version.setObjectName("version")
        side.addWidget(version)

        root.addWidget(self.sidebar)

        # ---- Main content --------------------------------------------
        content = QFrame()
        content.setObjectName("contentCard")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(20, 20, 20, 14)
        layout.setSpacing(12)

        top = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Paste URL here")
        self.btn_add = QPushButton("Add")
        self.btn_download = QPushButton("Download")
        top.addWidget(self.url_input, 1)
        top.addWidget(self.btn_add)
        top.addWidget(self.btn_download)
        layout.addLayout(top)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["File Name", "Status", "Progress", "Actions"])
        self.table.setShowGrid(False)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        layout.addWidget(self.table, 1)

        bottom = QHBoxLayout()
        self.sparkline = SpeedSparkline()
        self.total_speed_label = QLabel("Total Speed: 0.0 MB/s")
        self.total_speed_label.setObjectName("totalSpeed")
        bottom.addWidget(self.sparkline)
        bottom.addWidget(self.total_speed_label)
        bottom.addStretch(1)
        layout.addLayout(bottom)

        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("statusLabel")
        layout.addWidget(self.status_label)

        root.addWidget(content, 1)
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
        self.btn_settings.clicked.connect(self.on_nav_settings)
        self.btn_nav_downloads.clicked.connect(self.btn_nav_downloads.setChecked)

    # ---- navigation -------------------------------------------------

    def on_nav_settings(self):
        # The Settings nav button opens the dialog; "Downloads" stays
        # the active view since it is the only one so far.
        self.btn_settings.setChecked(False)
        self.btn_nav_downloads.setChecked(True)
        self.on_settings_clicked()

    # ---- jobs --------------------------------------------------------

    def add_job(self, url: str, status: str = "pending"):
        row = self.table.rowCount()
        self.table.insertRow(row)

        if url.lower().endswith(ENGINE_A_EXTENSIONS):
            dest = os.path.join(
                self.download_folder, url.split("/")[-1] or "download.bin"
            )
        else:
            dest = "media_download.mp4"
        jid = self.queue.add(url, dest)

        url_item = QTableWidgetItem(url)
        url_item.setData(Qt.UserRole, jid)
        self.table.setItem(row, 0, url_item)
        self.table.setItem(row, 1, QTableWidgetItem(status))
        self.table.setItem(row, 2, QTableWidgetItem("0%"))

        name = os.path.basename(dest) or url
        self.table.setCellWidget(row, 0, JobCard(url, name))
        self.table.setCellWidget(row, 2, SpeedProgressBar())
        self._add_action_buttons(row, jid)
        self.table.setRowHeight(row, 58)

        self.queue.start(jid, self._on_progress)
        return row

    def _add_action_buttons(self, row: int, jid: str):
        panel = QWidget()
        lay = QHBoxLayout(panel)
        lay.setContentsMargins(2, 0, 2, 0)
        lay.setSpacing(2)
        for symbol, tooltip, handler in (
            ("⏸", "Pause", self.queue.pause),
            ("▶", "Resume", self.queue.resume),
            ("✖", "Cancel", self.queue.cancel),
        ):
            btn = QPushButton(symbol)
            btn.setObjectName("iconBtn")
            btn.setToolTip(tooltip)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _, h=handler, j=jid: h(j))
            lay.addWidget(btn)
        self.table.setCellWidget(row, 3, panel)

    def update_job(self, row: int, status: str = None, progress: int = None):
        if status is not None:
            self.table.item(row, 1).setText(status)
        if progress is not None:
            self.table.item(row, 2).setText(f"{progress}%")
            bar = self.table.cellWidget(row, 2)
            if isinstance(bar, SpeedProgressBar):
                bar.set_progress(progress)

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

    # ---- progress ----------------------------------------------------

    def _on_progress(self, jid, done, total):
        # Runs on the download thread — no widget access here.
        # _refresh_table (QTimer, GUI thread) renders queue state.
        self._latest[jid] = (done, total)

    def _refresh_table(self):
        jobs = {j["id"]: j for j in self.queue.list_jobs()}
        total_bps = 0.0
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
            speed = j.get("speed", 0.0) or 0.0
            if j["status"] == "running":
                total_bps += speed
            bar = self.table.cellWidget(row, 2)
            if isinstance(bar, SpeedProgressBar):
                bar.set_progress(pct, speed)
        self.total_speed_label.setText(f"Total Speed: {total_bps / 1048576:.1f} MB/s")
        self.sparkline.add_sample(total_bps)
