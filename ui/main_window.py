import os
from pathlib import Path

os.environ["PATH"] = (
    os.environ.get("PATH", "")
    + os.pathsep
    + str(Path(__file__).resolve().parent.parent / "tools" / "bin")
)

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.queue import Queue
from core.server import LocalServer
from ui.custom_widgets import (
    DownloadDialog,
    JobCard,
    SpeedProgressBar,
    SpeedSparkline,
    StatusBadge,
    category_for,
)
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

COL_NAME, COL_STATUS, COL_PROGRESS, COL_SIZE, COL_RATE, COL_TIME, COL_ACTIONS = range(7)

STATUS_FILTERS = [
    ("⬇  Downloading", "running"),
    ("✔  Completed", "done"),
    ("⏸  Paused", "paused"),
    ("🕘  In Queue", "pending"),
    ("✖  Failed", "failed"),
    ("⊘  Cancelled", "cancelled"),
]

CATEGORY_FILTERS = [
    ("🎬  Video", "video"),
    ("🖼  Pictures", "pictures"),
    ("🎵  Music", "music"),
    ("💽  Programs", "programs"),
    ("🗜  Compressed", "compressed"),
]

GROUP_FILTERS = ["Batch", "Playlist", "Torrent", "Site Grabber"]


def _is_youtube(url: str) -> bool:
    u = (url or "").lower()
    return "youtube.com/" in u or "youtu.be/" in u


class MainWindow(QMainWindow):
    # Emitted from the local HTTP server thread; add_job runs on the GUI
    # thread via Qt's queued connection.
    url_received = Signal(str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Reelio — Download Manager")
        self.setMinimumSize(1080, 680)
        self.resize(1220, 740)

        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_toolbar())

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        body.addWidget(self._build_sidebar())
        body.addWidget(self._build_content(), 1)
        root.addLayout(body, 1)

        self.setCentralWidget(central)
        self.btn_toggle_sidebar.toggled.connect(self.sidebar.setVisible)

        self.config = load_config()
        self.download_folder = self.config.get("download_folder") or os.getcwd()
        os.makedirs(self.download_folder, exist_ok=True)
        self._apply_theme(self.config.get("theme"))

        self.queue = Queue("reelio.db", max_concurrent=2, out_dir=self.download_folder)
        self._latest = {}
        self._filter = ("all", None)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._refresh_table)
        self.timer.start(1000)  # 1 second refresh

        # Local HTTP server for the browser extension.
        self.url_received.connect(self.add_job)
        self.server = None
        try:
            self.server = LocalServer(self.url_received.emit)
            self.server.start()
        except OSError as e:
            self.server = None
            self.status_label.setText(f"Local server unavailable ({e})")

    def closeEvent(self, event):
        if self.server is not None:
            self.server.stop()
        super().closeEvent(event)

    # ---- UI construction ---------------------------------------------

    def _build_toolbar(self) -> QWidget:
        toolbar = QWidget()
        toolbar.setObjectName("toolbar")
        bar = QHBoxLayout(toolbar)
        bar.setContentsMargins(10, 8, 10, 8)
        bar.setSpacing(6)

        def tool_btn(text, checkable=False, checked=False, tooltip=None):
            btn = QPushButton(text)
            btn.setObjectName("toolBtn")
            btn.setCheckable(checkable)
            btn.setChecked(checked)
            btn.setCursor(Qt.PointingHandCursor)
            if tooltip:
                btn.setToolTip(tooltip)
            return btn

        self.btn_home = tool_btn("🏠 Home", checkable=True, checked=True)
        self.btn_toggle_sidebar = tool_btn(
            "☰", checkable=True, checked=True, tooltip="Toggle sidebar"
        )
        self.btn_resume_all = tool_btn("▶ Resume")
        self.btn_stop_all = tool_btn("⏹ Stop")
        self.btn_start_all = tool_btn("⏩ Start All")
        self.btn_pause_all = tool_btn("⏸ Pause All")
        self.btn_delete = tool_btn("🗑 Delete")
        for b in (
            self.btn_home,
            self.btn_toggle_sidebar,
            self.btn_resume_all,
            self.btn_stop_all,
            self.btn_start_all,
            self.btn_pause_all,
            self.btn_delete,
        ):
            bar.addWidget(b)
        bar.addStretch(1)
        self.btn_settings = tool_btn("⚙ Settings")
        bar.addWidget(self.btn_settings)

        self.btn_resume_all.clicked.connect(self.on_resume_all)
        self.btn_stop_all.clicked.connect(self.on_stop_all)
        self.btn_start_all.clicked.connect(self.on_start_all)
        self.btn_pause_all.clicked.connect(self.on_pause_all)
        self.btn_delete.clicked.connect(self.on_delete)
        self.btn_settings.clicked.connect(self.on_settings_clicked)
        return toolbar

    def _build_sidebar(self) -> QFrame:
        self.sidebar = QFrame()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(210)
        side = QVBoxLayout(self.sidebar)
        side.setContentsMargins(12, 14, 12, 12)
        side.setSpacing(8)

        brand = QLabel("🎬  Reelio")
        brand.setObjectName("brand")
        side.addWidget(brand)

        tree = QTreeWidget()
        tree.setObjectName("sidebarTree")
        tree.setHeaderHidden(True)
        tree.setColumnCount(1)
        tree.setIndentation(14)
        side.addWidget(tree, 1)
        self.sidebar_tree = tree

        def branch(parent, text, kind=None, value=None):
            item = QTreeWidgetItem([text])
            item.setData(0, Qt.UserRole, (kind, value))
            if parent is None:
                tree.addTopLevelItem(item)
            else:
                parent.addChild(item)
            return item

        all_item = branch(None, "📥  All Downloads", "all", None)
        tree.setCurrentItem(all_item)

        cat_root = branch(None, "🗂  Categories")
        for text, value in CATEGORY_FILTERS:
            branch(cat_root, text, "category", value)

        status_root = branch(None, "🚦  Status")
        for text, value in STATUS_FILTERS:
            branch(status_root, text, "status", value)

        group_root = branch(None, "👥  Groups")
        for text in GROUP_FILTERS:
            branch(group_root, f"👥  {text}", "group", text.lower())

        for root_item in (cat_root, status_root, group_root):
            root_item.setExpanded(True)

        tree.itemClicked.connect(self._on_filter_clicked)

        version = QLabel("v1.0.0")
        version.setObjectName("version")
        side.addWidget(version)
        return self.sidebar

    def _build_content(self) -> QFrame:
        content = QFrame()
        content.setObjectName("contentCard")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(20, 16, 20, 14)
        layout.setSpacing(12)

        top = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Paste URL here")
        self.btn_add = QPushButton("Add")
        self.btn_batch = QPushButton("Batch")
        self.btn_download = QPushButton("Download")
        top.addWidget(self.url_input, 1)
        top.addWidget(self.btn_add)
        top.addWidget(self.btn_batch)
        top.addWidget(self.btn_download)
        layout.addLayout(top)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ["File Name", "Status", "Progress", "Size", "Transfer Rate", "Time Left", "Actions"]
        )
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(COL_NAME, QHeaderView.Stretch)
        header.setSectionResizeMode(COL_STATUS, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(COL_PROGRESS, QHeaderView.Fixed)
        self.table.setColumnWidth(COL_PROGRESS, 200)
        for col in (COL_SIZE, COL_RATE, COL_TIME, COL_ACTIONS):
            header.setSectionResizeMode(col, QHeaderView.ResizeToContents)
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

        self.btn_add.clicked.connect(self.on_add_clicked)
        self.btn_batch.clicked.connect(self.on_batch_clicked)
        self.btn_download.clicked.connect(self.on_add_clicked)
        self.table.cellDoubleClicked.connect(self._open_job_details)
        return content

    # ---- sidebar filtering -------------------------------------------

    def _on_filter_clicked(self, item, col):
        self._filter = item.data(0, Qt.UserRole) or ("all", None)
        self.sidebar_tree.setCurrentItem(item)
        self._refresh_table()

    # ---- jobs ----------------------------------------------------------

    def _create_job_row(
        self, url: str, status: str = "pending", is_audio: bool = False
    ) -> tuple:
        """Insert the table row and enqueue the job without starting it."""
        row = self.table.rowCount()
        self.table.insertRow(row)

        if url.lower().endswith(ENGINE_A_EXTENSIONS):
            dest = os.path.join(
                self.download_folder, url.split("/")[-1] or "download.bin"
            )
        else:
            dest = "media_download.mp4"
        jid = self.queue.add(url, dest, is_audio=is_audio)

        url_item = QTableWidgetItem(url)
        url_item.setData(Qt.UserRole, jid)
        url_item.setToolTip(url)
        self.table.setItem(row, COL_NAME, url_item)
        self.table.setItem(row, COL_STATUS, QTableWidgetItem(status))
        self.table.setItem(row, COL_PROGRESS, QTableWidgetItem("0%"))
        self.table.setItem(row, COL_SIZE, QTableWidgetItem("—"))
        self.table.setItem(row, COL_RATE, QTableWidgetItem("—"))
        self.table.setItem(row, COL_TIME, QTableWidgetItem("—"))

        name = os.path.basename(dest) or url
        icon, _ = category_for(name)
        self.table.setCellWidget(row, COL_NAME, JobCard(url, name, icon))
        self.table.setCellWidget(row, COL_STATUS, StatusBadge())
        self.table.setCellWidget(row, COL_PROGRESS, SpeedProgressBar())
        self._add_action_buttons(row, jid)
        self.table.setRowHeight(row, 58)
        return row, jid

    def add_job(self, url: str, status: str = "pending", is_audio: bool = False):
        row, jid = self._create_job_row(url, status, is_audio)
        self.queue.start(jid, self._on_progress)
        return row

    def queue_job(self, url: str) -> str:
        """Enqueue a job without starting it; the queue manages concurrency."""
        _, jid = self._create_job_row(url)
        return jid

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
            btn.setFixedSize(28, 28)
            btn.clicked.connect(lambda _, h=handler, j=jid: h(j))
            lay.addWidget(btn)
        self.table.setCellWidget(row, COL_ACTIONS, panel)

    def update_job(self, row: int, status: str = None, progress: int = None):
        if status is not None:
            self.table.item(row, COL_STATUS).setText(status)
            badge = self.table.cellWidget(row, COL_STATUS)
            if isinstance(badge, StatusBadge):
                badge.set_status(status)
        if progress is not None:
            self.table.item(row, COL_PROGRESS).setText(f"{progress}%")
            bar = self.table.cellWidget(row, COL_PROGRESS)
            if isinstance(bar, SpeedProgressBar):
                bar.set_progress(progress)

    def on_add_clicked(self):
        url = self.url_input.text().strip()
        if not url:
            return
        is_audio = self._ask_audio_preference(url) if _is_youtube(url) else False
        self.add_job(url, is_audio=is_audio)
        self.url_input.clear()

    def _ask_audio_preference(self, url: str) -> bool:
        """Ask Video (MP4) vs Audio (MP3) for YouTube URLs. Returns is_audio."""
        box = QMessageBox(self)
        box.setWindowTitle("Reelio")
        box.setText("Download as Video (MP4) or Audio (MP3)?")
        box.setInformativeText(url)
        audio_btn = box.addButton("Audio (MP3)", QMessageBox.YesRole)
        video_btn = box.addButton("Video (MP4)", QMessageBox.NoRole)
        box.setDefaultButton(video_btn)
        box.exec()
        return box.clickedButton() is audio_btn

    def on_batch_clicked(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Batch Download")
        dlg.setMinimumWidth(540)
        lay = QVBoxLayout(dlg)
        edit = QTextEdit()
        edit.setPlaceholderText("Paste multiple URLs here, one per line...")
        edit.setMinimumHeight(200)
        lay.addWidget(edit)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        btn_add_all = QPushButton("Add All")
        btn_add_all.setDefault(True)
        btn_cancel = QPushButton("Cancel")
        btn_add_all.clicked.connect(dlg.accept)
        btn_cancel.clicked.connect(dlg.reject)
        buttons.addWidget(btn_add_all)
        buttons.addWidget(btn_cancel)
        lay.addLayout(buttons)

        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        self._add_batch_urls(edit.toPlainText())

    def _add_batch_urls(self, text: str) -> int:
        urls = [line.strip() for line in text.splitlines() if line.strip()]
        for url in urls:
            self.queue_job(url)
        if urls:
            # Start up to max_concurrent; finishing jobs pull the rest.
            self.queue.start_all()
            self.status_label.setText(f"Batch: queued {len(urls)} job(s)")
        return len(urls)

    def on_settings_clicked(self):
        dlg = SettingsDialog(self.config, self)
        dlg.settings_saved.connect(self._apply_settings)
        dlg.exec()

    # ---- toolbar batch actions -----------------------------------------

    def _jobs_by_status(self, status):
        return [j for j in self.queue.list_jobs() if j["status"] == status]

    def on_resume_all(self):
        for j in self._jobs_by_status("paused"):
            self.queue.resume(j["id"])
        self.status_label.setText("Resumed all paused jobs")

    def on_stop_all(self):
        for j in self._jobs_by_status("running"):
            self.queue.cancel(j["id"])
        self.status_label.setText("Stopped all running jobs")

    def on_start_all(self):
        self.queue.start_all(self._on_progress)
        self.status_label.setText("Started queued jobs")

    def on_pause_all(self):
        for j in self._jobs_by_status("running"):
            self.queue.pause(j["id"])
        self.status_label.setText("Paused all running jobs")

    def on_delete(self):
        row = self.table.currentRow()
        if row < 0:
            return
        item = self.table.item(row, COL_NAME)
        jid = item.data(Qt.UserRole) if item else None
        if not jid:
            return
        self.queue.remove(jid)
        self.table.removeRow(row)
        self.status_label.setText("Deleted selected job")

    # ---- advanced download dialog ---------------------------------------

    def _open_job_details(self, row: int, col: int):
        item = self.table.item(row, COL_NAME)
        if not item:
            return
        jid = item.data(Qt.UserRole)
        job = next((j for j in self.queue.list_jobs() if j["id"] == jid), None)
        if not job:
            return
        dlg = DownloadDialog(job, self.queue, self)
        dlg.exec()

    # ---- settings / theme ------------------------------------------------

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

    # ---- progress ----------------------------------------------------------

    def _on_progress(self, jid, done, total):
        # Runs on the download thread — no widget access here.
        # _refresh_table (QTimer, GUI thread) renders queue state.
        self._latest[jid] = (done, total)

    def _refresh_table(self):
        jobs = {j["id"]: j for j in self.queue.list_jobs()}
        total_bps = 0.0
        filter_kind, filter_value = self._filter
        for row in range(self.table.rowCount()):
            item = self.table.item(row, COL_NAME)
            if item is None:
                continue
            jid = item.data(Qt.UserRole)
            if not jid or jid not in jobs:
                continue
            j = jobs[jid]

            status = j["status"]
            status_text = status
            if status == "failed" and j.get("error"):
                status_text = f"failed: {j['error'][:60]}"
            self.table.item(row, COL_STATUS).setText(status_text)
            badge = self.table.cellWidget(row, COL_STATUS)
            if isinstance(badge, StatusBadge):
                badge.set_status(status)

            done, total = j.get("done", 0), j.get("total", 0)
            if status == "done":
                pct = 100
            elif total > 0:
                pct = int(done * 100 / total)
            else:
                pct = 0
            self.table.item(row, COL_PROGRESS).setText(f"{pct}%")
            speed = j.get("speed", 0.0) or 0.0
            if status == "running":
                total_bps += speed
            bar = self.table.cellWidget(row, COL_PROGRESS)
            if isinstance(bar, SpeedProgressBar):
                bar.set_progress(pct, speed)

            self.table.item(row, COL_SIZE).setText(j.get("size_str") or "—")
            self.table.item(row, COL_RATE).setText(
                f"{speed / 1048576:.1f} MB/s" if speed > 0 else "—"
            )
            self.table.item(row, COL_TIME).setText(j.get("time_left") or "—")

            # sidebar filtering
            visible = True
            if filter_kind == "status":
                visible = status == filter_value
            elif filter_kind == "category":
                _, label = category_for(os.path.basename(j.get("dest") or ""))
                visible = label == filter_value
            elif filter_kind == "group":
                visible = True  # grouping not implemented yet
            self.table.setRowHidden(row, not visible)

        self.total_speed_label.setText(f"Total Speed: {total_bps / 1048576:.1f} MB/s")
        self.sparkline.add_sample(total_bps)
