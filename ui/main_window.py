import os
import time
from datetime import datetime
from pathlib import Path

os.environ["PATH"] = (
    os.environ.get("PATH", "")
    + os.pathsep
    + str(Path(__file__).resolve().parent.parent / "tools" / "bin")
)

from PySide6.QtCore import QDateTime, Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QDateTimeEdit,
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
from PySide6.QtWidgets import QInputDialog

from core.media import get_playlist_urls
from core.queue import Queue
from core.server import LocalServer
from ui import languages
from ui.custom_widgets import (
    DownloadDialog,
    JobCard,
    SpeedProgressBar,
    SpeedSparkline,
    StatusBadge,
    category_for,
)
from ui.grabber_dialog import GrabberDialog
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

STATUS_KEYS = ["running", "done", "paused", "pending", "failed", "cancelled"]
CATEGORY_KEYS = ["video", "pictures", "music", "programs", "compressed"]
GROUP_FILTERS = ["Batch", "Playlist", "Torrent", "Site Grabber"]

CATEGORY_EMOJI = {
    "video": "🎬",
    "pictures": "🖼",
    "music": "🎵",
    "programs": "💽",
    "compressed": "🗜",
}


def _is_youtube(url: str) -> bool:
    u = (url or "").lower()
    return "youtube.com/" in u or "youtu.be/" in u


def _valid_proxy(proxy: str) -> bool:
    return proxy.startswith(("http://", "https://", "socks5://", "socks4://"))


class MainWindow(QMainWindow):
    # Emitted from the local HTTP server thread; add_job runs on the GUI
    # thread via Qt's queued connection.
    url_received = Signal(str)

    def __init__(self):
        super().__init__()

        self.config = load_config()
        self.lang = self._language_dict()

        self.setWindowTitle(self.t("app_title"))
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
        self._filter = ("all", None)
        body.addWidget(self._build_sidebar())
        body.addWidget(self._build_content(), 1)
        root.addLayout(body, 1)

        self.setCentralWidget(central)
        self.btn_toggle_sidebar.toggled.connect(self.sidebar.setVisible)

        self.download_folder = self.config.get("download_folder") or os.getcwd()
        os.makedirs(self.download_folder, exist_ok=True)
        self._apply_theme(self.config.get("theme"))

        # Writable per-user data directory: the packaged exe must not try to
        # create reelio.db next to itself (Program Files is read-only for
        # standard users, which crashed sqlite on startup).
        app_data = Path(os.environ.get("APPDATA", Path.home())) / "Reelio"
        app_data.mkdir(parents=True, exist_ok=True)
        self.db_path = str(app_data / "reelio.db")

        self.queue = Queue(self.db_path, max_concurrent=2, out_dir=self.download_folder)
        self._latest = {}
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._refresh_table)
        self.timer.start(1000)  # 1 second refresh

        self.load_language()

        # Local HTTP server for the browser extension.
        self.url_received.connect(self.add_job)
        self.server = None
        try:
            self.server = LocalServer(self.url_received.emit)
            self.server.start()
        except OSError as e:
            self.server = None
            self.status_label.setText(self.t("server_unavailable").format(error=e))

    # ---- i18n -----------------------------------------------------------

    def _language_dict(self) -> dict:
        lang = (self.config.get("language") or "en").lower()
        return dict(languages.BENGALI if lang == "bn" else languages.ENGLISH)

    def t(self, key: str) -> str:
        return self.lang.get(key) or languages.ENGLISH.get(key) or key

    def load_language(self):
        """Re-read the language from config and apply it to all widgets."""
        self.lang = self._language_dict()
        self.setWindowTitle(self.t("app_title"))
        self.btn_home.setText(f"🏠 {self.t('home')}")
        self.btn_toggle_sidebar.setToolTip(self.t("toggle_sidebar"))
        self.btn_resume_all.setText(f"▶ {self.t('resume_all')}")
        self.btn_stop_all.setText(f"⏹ {self.t('stop_all')}")
        self.btn_start_all.setText(f"⏩ {self.t('start_all')}")
        self.btn_pause_all.setText(f"⏸ {self.t('pause_all')}")
        self.btn_delete.setText(f"🗑 {self.t('delete')}")
        self.btn_grabber.setText(f"🌐 {self.t('site_grabber')}")
        self.btn_settings.setText(f"⚙ {self.t('settings')}")
        self.url_input.setPlaceholderText(self.t("url_placeholder"))
        self.btn_add.setText(self.t("add"))
        self.btn_batch.setText(self.t("batch"))
        self.btn_schedule.setText(f"⏰ {self.t('schedule')}")
        self.btn_proxy.setText(f"🔗 {self.t('proxy')}")
        self.btn_download.setText(self.t("download"))
        for col, key in (
            (COL_NAME, "col_file_name"),
            (COL_STATUS, "col_status"),
            (COL_PROGRESS, "col_progress"),
            (COL_SIZE, "col_size"),
            (COL_RATE, "col_rate"),
            (COL_TIME, "col_time"),
            (COL_ACTIONS, "col_actions"),
        ):
            self.table.horizontalHeaderItem(col).setText(self.t(key))
        self._rebuild_tree()
        self._refresh_table()

    def closeEvent(self, event):
        if self.server is not None:
            self.server.stop()
        if self.queue is not None:
            self.queue.stop()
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

        self.btn_home = tool_btn(f"🏠 {self.t('home')}", checkable=True, checked=True)
        self.btn_toggle_sidebar = tool_btn(
            "☰", checkable=True, checked=True, tooltip=self.t("toggle_sidebar")
        )
        self.btn_resume_all = tool_btn(f"▶ {self.t('resume_all')}")
        self.btn_stop_all = tool_btn(f"⏹ {self.t('stop_all')}")
        self.btn_start_all = tool_btn(f"⏩ {self.t('start_all')}")
        self.btn_pause_all = tool_btn(f"⏸ {self.t('pause_all')}")
        self.btn_delete = tool_btn(f"🗑 {self.t('delete')}")
        self.btn_grabber = tool_btn(f"🌐 {self.t('site_grabber')}")
        for b in (
            self.btn_home,
            self.btn_toggle_sidebar,
            self.btn_resume_all,
            self.btn_stop_all,
            self.btn_start_all,
            self.btn_pause_all,
            self.btn_delete,
            self.btn_grabber,
        ):
            bar.addWidget(b)
        bar.addStretch(1)
        self.btn_settings = tool_btn(f"⚙ {self.t('settings')}")
        bar.addWidget(self.btn_settings)

        self.btn_resume_all.clicked.connect(self.on_resume_all)
        self.btn_stop_all.clicked.connect(self.on_stop_all)
        self.btn_start_all.clicked.connect(self.on_start_all)
        self.btn_pause_all.clicked.connect(self.on_pause_all)
        self.btn_delete.clicked.connect(self.on_delete)
        self.btn_grabber.clicked.connect(self.on_grabber_clicked)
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
        tree.itemClicked.connect(self._on_filter_clicked)
        self._rebuild_tree()

        version = QLabel("v1.0.0")
        version.setObjectName("version")
        side.addWidget(version)
        return self.sidebar

    def _rebuild_tree(self):
        """(Re)populate the sidebar tree with the active language's labels."""
        tree = self.sidebar_tree
        tree.clear()

        def branch(parent, text, kind=None, value=None):
            item = QTreeWidgetItem([text])
            item.setData(0, Qt.UserRole, (kind, value))
            if parent is None:
                tree.addTopLevelItem(item)
            else:
                parent.addChild(item)
            return item

        all_item = branch(None, f"📥  {self.t('tree_all')}", "all", None)

        cat_root = branch(None, f"🗂  {self.t('tree_categories')}")
        for key in CATEGORY_KEYS:
            branch(
                cat_root,
                f"{CATEGORY_EMOJI[key]}  {self.t('cat_' + key)}",
                "category",
                key,
            )

        status_root = branch(None, f"🚦  {self.t('tree_status')}")
        for key in STATUS_KEYS:
            branch(status_root, self.t("status_" + key), "status", key)

        group_root = branch(None, f"👥  {self.t('tree_groups')}")
        for name in GROUP_FILTERS:
            branch(group_root, f"👥  {name}", "group", name.lower())

        for root_item in (cat_root, status_root, group_root):
            root_item.setExpanded(True)

        # restore the active filter selection
        target = all_item
        for i in range(tree.topLevelItemCount()):
            root = tree.topLevelItem(i)
            for j in range(root.childCount()):
                if root.child(j).data(0, Qt.UserRole) == self._filter:
                    target = root.child(j)
        tree.setCurrentItem(target)

    def _build_content(self) -> QFrame:
        content = QFrame()
        content.setObjectName("contentCard")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(20, 16, 20, 14)
        layout.setSpacing(12)

        top = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText(self.t("url_placeholder"))
        self.btn_add = QPushButton(self.t("add"))
        self.btn_batch = QPushButton(self.t("batch"))
        self.btn_schedule = QPushButton(f"⏰ {self.t('schedule')}")
        self.btn_proxy = QPushButton(f"🔗 {self.t('proxy')}")
        self.btn_download = QPushButton(self.t("download"))
        top.addWidget(self.url_input, 1)
        top.addWidget(self.btn_add)
        top.addWidget(self.btn_batch)
        top.addWidget(self.btn_schedule)
        top.addWidget(self.btn_proxy)
        top.addWidget(self.btn_download)
        layout.addLayout(top)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            [
                self.t("col_file_name"),
                self.t("col_status"),
                self.t("col_progress"),
                self.t("col_size"),
                self.t("col_rate"),
                self.t("col_time"),
                self.t("col_actions"),
            ]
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
        self.total_speed_label = QLabel(f"{self.t('total_speed')}: 0.0 MB/s")
        self.total_speed_label.setObjectName("totalSpeed")
        bottom.addWidget(self.sparkline)
        bottom.addWidget(self.total_speed_label)
        bottom.addStretch(1)
        layout.addLayout(bottom)

        self.status_label = QLabel(self.t("ready"))
        self.status_label.setObjectName("statusLabel")
        layout.addWidget(self.status_label)

        self.btn_add.clicked.connect(self.on_add_clicked)
        self.btn_batch.clicked.connect(self.on_batch_clicked)
        self.btn_schedule.clicked.connect(self.on_schedule_clicked)
        self.btn_proxy.clicked.connect(self.on_proxy_clicked)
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
        self,
        url: str,
        status: str = "pending",
        is_audio: bool = False,
        is_thumbnail: bool = False,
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
        proxy = (self.config.get("proxy_url") or "").strip()
        jid = self.queue.add(
            url, dest, is_audio=is_audio, proxy=proxy, is_thumbnail=is_thumbnail
        )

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

    def add_job(
        self,
        url: str,
        status: str = "pending",
        is_audio: bool = False,
        is_thumbnail: bool = False,
    ):
        row, jid = self._create_job_row(url, status, is_audio, is_thumbnail)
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
                badge.setText(self.t("status_" + status))
        if progress is not None:
            self.table.item(row, COL_PROGRESS).setText(f"{progress}%")
            bar = self.table.cellWidget(row, COL_PROGRESS)
            if isinstance(bar, SpeedProgressBar):
                bar.set_progress(progress)

    def on_add_clicked(self):
        url = self.url_input.text().strip()
        if not url:
            return
        if "list=" in url and self._add_playlist(url):
            self.url_input.clear()
            return
        kind = self._ask_download_kind(url) if _is_youtube(url) else "video"
        self.add_job(
            url,
            is_audio=(kind == "audio"),
            is_thumbnail=(kind == "thumbnail"),
        )
        self.url_input.clear()

    def on_schedule_clicked(self):
        url = self.url_input.text().strip()
        if not url:
            return
        dlg = QDialog(self)
        dlg.setWindowTitle(self.t("schedule_dialog_title"))
        lay = QVBoxLayout(dlg)
        lay.addWidget(QLabel(self.t("schedule_prompt")))
        dt_edit = QDateTimeEdit(QDateTime.currentDateTime().addSecs(600))
        dt_edit.setCalendarPopup(True)
        dt_edit.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        lay.addWidget(dt_edit)
        row = QHBoxLayout()
        row.addStretch(1)
        btn_ok = QPushButton(self.t("ok"))
        btn_cancel = QPushButton(self.t("cancel"))
        btn_ok.clicked.connect(dlg.accept)
        btn_cancel.clicked.connect(dlg.reject)
        row.addWidget(btn_ok)
        row.addWidget(btn_cancel)
        lay.addLayout(row)

        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        ts = dt_edit.dateTime().toSecsSinceEpoch()
        jid = self.queue_job(url)
        self.queue.schedule(jid, ts)
        self.status_label.setText(
            self.t("schedule_queued").format(
                time=dt_edit.dateTime().toString("yyyy-MM-dd HH:mm:ss")
            )
        )
        self.url_input.clear()

    def on_proxy_clicked(self):
        current = (self.config.get("proxy_url") or "").strip()
        text, ok = QInputDialog.getText(
            self, self.t("proxy_dialog_title"), self.t("proxy_hint"), text=current
        )
        if not ok:
            return
        proxy = text.strip()
        if proxy and not _valid_proxy(proxy):
            QMessageBox.warning(self, self.t("prompt_title"), self.t("invalid_proxy"))
            return
        self.config["proxy_url"] = proxy
        from ui.settings_dialog import save_config

        save_config(self.config)
        self.status_label.setText(
            self.t("proxy_saved") if proxy else self.t("proxy_cleared")
        )

    def _add_playlist(self, url: str) -> bool:
        """Expand a playlist URL into queued jobs. Returns True when handled.

        False means the URL turned out to be a single video and should fall
        through to the normal single-add path.
        """
        try:
            urls = get_playlist_urls(url)
        except Exception as e:
            QMessageBox.critical(
                self,
                self.t("prompt_title"),
                self.t("playlist_error").format(error=str(e)[:140]),
            )
            return True
        if len(urls) <= 1:
            return False  # not a (multi-video) playlist after all

        box = QMessageBox(self)
        box.setWindowTitle(self.t("prompt_title"))
        box.setText(self.t("playlist_prompt").format(n=len(urls)))
        yes_btn = box.addButton(self.t("playlist_add_all"), QMessageBox.YesRole)
        box.addButton(self.t("cancel"), QMessageBox.NoRole)
        box.setDefaultButton(yes_btn)
        box.exec()
        if box.clickedButton() is not yes_btn:
            return True  # user declined — add nothing

        for video_url in urls:
            self.queue_job(video_url)
        self.queue.start_all()
        self.status_label.setText(self.t("playlist_queued").format(n=len(urls)))
        return True

    def _ask_download_kind(self, url: str) -> str:
        """Ask Video / Audio / Thumbnail for YouTube URLs."""
        box = QMessageBox(self)
        box.setWindowTitle(self.t("prompt_title"))
        box.setText(self.t("prompt_question"))
        box.setInformativeText(url)
        audio_btn = box.addButton(self.t("download_audio"), QMessageBox.YesRole)
        thumb_btn = box.addButton(self.t("download_thumbnail"), QMessageBox.ActionRole)
        video_btn = box.addButton(self.t("download_video"), QMessageBox.NoRole)
        box.setDefaultButton(video_btn)
        box.exec()
        clicked = box.clickedButton()
        if clicked is audio_btn:
            return "audio"
        if clicked is thumb_btn:
            return "thumbnail"
        return "video"

    def on_batch_clicked(self):
        dlg = QDialog(self)
        dlg.setWindowTitle(self.t("batch_title"))
        dlg.setMinimumWidth(540)
        lay = QVBoxLayout(dlg)
        edit = QTextEdit()
        edit.setPlaceholderText(self.t("batch_placeholder"))
        edit.setMinimumHeight(200)
        lay.addWidget(edit)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        btn_add_all = QPushButton(self.t("add_all"))
        btn_add_all.setDefault(True)
        btn_cancel = QPushButton(self.t("cancel"))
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
            self.status_label.setText(self.t("batch_queued").format(n=len(urls)))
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
        self.status_label.setText(self.t("resumed_all"))

    def on_stop_all(self):
        for j in self._jobs_by_status("running"):
            self.queue.cancel(j["id"])
        self.status_label.setText(self.t("stopped_all"))

    def on_start_all(self):
        self.queue.start_all(self._on_progress)
        self.status_label.setText(self.t("started_all"))

    def on_pause_all(self):
        for j in self._jobs_by_status("running"):
            self.queue.pause(j["id"])
        self.status_label.setText(self.t("paused_all"))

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
        self.status_label.setText(self.t("deleted"))

    def on_grabber_clicked(self):
        dlg = GrabberDialog(self.lang, self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        urls = dlg.selected_urls
        if not urls:
            self.status_label.setText(self.t("grabber_none_selected"))
            return
        for u in urls:
            self.queue_job(u)
        self.queue.start_all()
        self.status_label.setText(self.t("batch_queued").format(n=len(urls)))

    # ---- advanced download dialog ---------------------------------------

    def _open_job_details(self, row: int, col: int):
        item = self.table.item(row, COL_NAME)
        if not item:
            return
        jid = item.data(Qt.UserRole)
        job = next((j for j in self.queue.list_jobs() if j["id"] == jid), None)
        if not job:
            return
        dlg = DownloadDialog(job, self.queue, self, lang_dict=self.lang)
        dlg.exec()

    # ---- settings / theme ------------------------------------------------

    def _apply_settings(self, cfg: dict):
        self.config = cfg
        self.download_folder = cfg.get("download_folder") or os.getcwd()
        os.makedirs(self.download_folder, exist_ok=True)
        self.queue.out_dir = self.download_folder
        self._apply_theme(cfg.get("theme"))
        self.load_language()
        self.status_label.setText(
            self.t("settings_saved").format(folder=self.download_folder)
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
            scheduled = (
                status == "pending" and j.get("scheduled_time", 0) > time.time()
            )
            badge = self.table.cellWidget(row, COL_STATUS)
            if isinstance(badge, StatusBadge):
                badge.set_status(status)
                if scheduled:
                    badge.setText(self.t("status_scheduled"))
                else:
                    badge.setText(self.t("status_" + status))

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
            if scheduled:
                self.table.item(row, COL_TIME).setText(
                    datetime.fromtimestamp(j["scheduled_time"]).strftime("%H:%M:%S")
                )
            else:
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

        self.total_speed_label.setText(
            f"{self.t('total_speed')}: {total_bps / 1048576:.1f} MB/s"
        )
        self.sparkline.add_sample(total_bps)
