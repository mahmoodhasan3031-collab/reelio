"""Custom-painted widgets for the Reelio UI.

SpeedProgressBar draws its own rounded bar with a neon gradient fill
(cyan -> hot pink), showing "{pct}%  |  {speed} MB/s" in small white text.
"""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetrics, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.queue import human_size
from ui.icons import get_pixmap
from ui.languages import ENGLISH

VIDEO_EXTS = (".mp4", ".mkv", ".webm", ".avi", ".mov", ".flv", ".wmv")
PICTURE_EXTS = (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg")
MUSIC_EXTS = (".mp3", ".m4a", ".flac", ".wav", ".ogg", ".aac")
PROGRAM_EXTS = (".exe", ".msi", ".apk", ".bat", ".appx")
COMPRESSED_EXTS = (".zip", ".rar", ".7z", ".tar", ".gz", ".iso", ".bz2")


def category_for(filename: str):
    """Map a file name to (icon name, lowercase category label).

    The icon name is a stem in ui/assets/icons and is resolved with
    ui.icons.get_icon / get_pixmap; the label is the key used by the
    sidebar category filter.
    """
    name = (filename or "").lower()
    for ext in VIDEO_EXTS:
        if name.endswith(ext):
            return "video", "video"
    for ext in PICTURE_EXTS:
        if name.endswith(ext):
            return "picture", "pictures"
    for ext in MUSIC_EXTS:
        if name.endswith(ext):
            return "music", "music"
    for ext in PROGRAM_EXTS:
        if name.endswith(ext):
            return "program", "programs"
    for ext in COMPRESSED_EXTS:
        if name.endswith(ext):
            return "compressed", "compressed"
    return "document", "other"


class WidgetCellDelegate(QStyledItemDelegate):
    """Painter that hides item text in columns drawn by a cell widget.

    The table keeps its model text (the raw URL / status / progress, which
    dialogs and tests read), but the visible pixels come from the child
    widgets. Without this the model text would show through the transparent
    cards as a ghosted duplicate line.
    """

    def __init__(self, widget_columns, parent=None):
        super().__init__(parent)
        self._widget_columns = set(widget_columns)

    def paint(self, painter, option, index):
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        if index.column() in self._widget_columns:
            opt.text = ""
        style = (
            opt.widget.style() if opt.widget is not None else QApplication.style()
        )
        style.drawControl(
            QStyle.ControlElement.CE_ItemViewItem, opt, painter, opt.widget
        )


class ElidedLabel(QLabel):
    """QLabel that elides its text with an ellipsis when too narrow."""

    def __init__(self, text: str = "", parent=None):
        super().__init__(parent)
        self._raw = text
        super().setText(text)

    def setText(self, text: str):
        self._raw = text
        self._update_elide()

    def text(self) -> str:
        return self._raw

    def _update_elide(self):
        metrics = QFontMetrics(self.font())
        elided = metrics.elidedText(self._raw, Qt.ElideRight, max(10, self.width() - 2))
        super().setText(elided)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_elide()


class JobCard(QWidget):
    """First-column card: category icon, bold file name, URL as muted subtext."""

    def __init__(self, url: str, name: str, icon: str = "document", parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, False)
        self.setToolTip(url)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 2, 4, 2)
        lay.setSpacing(0)
        name_row = QHBoxLayout()
        name_row.setContentsMargins(0, 0, 0, 0)
        name_row.setSpacing(7)
        self.icon_label = QLabel()
        self.icon_label.setObjectName("fileIcon")
        self.icon_label.setPixmap(get_pixmap(icon, 16))
        self.icon_label.setFixedSize(16, 16)
        self.icon_label.setScaledContents(True)
        self.name_label = QLabel(name)
        self.name_label.setObjectName("fileName")
        self.name_label.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.url_label = ElidedLabel(url)
        self.url_label.setObjectName("fileUrl")
        self.url_label.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        # Tooltips don't inherit to child widgets — set them explicitly so
        # hovering anywhere on the card reveals the full URL (and name).
        self.icon_label.setToolTip(url)
        self.name_label.setToolTip(name)
        self.url_label.setToolTip(url)
        name_row.addWidget(self.icon_label, 0, Qt.AlignVCenter)
        name_row.addWidget(self.name_label, 1)
        lay.addStretch(1)
        lay.addLayout(name_row)
        lay.addWidget(self.url_label)
        lay.addStretch(1)


# Neon Cyber status palette: cyan downloading, green done, pink failed.
STATUS_DISPLAY = {
    "done": ("Finished", "#00FF7F"),
    "running": ("Downloading", "#66FCF1"),
    "paused": ("Paused", "#F5B14C"),
    "pending": ("In Queue", "#8B93A1"),
    "failed": ("Failed", "#FF007F"),
    "cancelled": ("Cancelled", "#5A6270"),
}


class StatusBadge(QLabel):
    """Colored status chip drawn from STATUS_DISPLAY's neon palette."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.set_status("pending")

    def set_status(self, raw: str):
        text, color = STATUS_DISPLAY.get(raw, (raw, "#8B93A1"))
        self.setText(text)
        self.setStyleSheet(
            "color: %s; background: transparent; font-weight: 700;" % color
        )


class DownloadDialog(QDialog):
    """Advanced per-download dialog: status, speed limiter, completion options.

    lang_dict: one of the ui.languages dictionaries (defaults to English).
    """

    def __init__(self, job: dict, queue=None, parent=None, lang_dict=None):
        super().__init__(parent)
        self.queue = queue
        self.jid = job.get("id")
        self._job = job
        self.lang = dict(lang_dict or ENGLISH)
        name = job.get("name") or job.get("dest") or job.get("url", "Download")
        self.setWindowTitle(str(name))
        self.setMinimumWidth(580)

        lay = QVBoxLayout(self)
        tabs = QTabWidget()
        lay.addWidget(tabs, 1)

        # ---- Download status tab ----
        status_tab = QWidget()
        sv = QVBoxLayout(status_tab)
        sv.setSpacing(10)
        self.bar = SpeedProgressBar()
        sv.addWidget(self.bar)
        form = QFormLayout()
        form.setSpacing(6)
        self.lbl_status = QLabel()
        self.lbl_size = QLabel()
        self.lbl_downloaded = QLabel()
        self.lbl_rate = QLabel()
        self.lbl_time = QLabel()
        self.lbl_resume = QLabel()
        form.addRow(self.t("lbl_status"), self.lbl_status)
        form.addRow(self.t("lbl_size"), self.lbl_size)
        form.addRow(self.t("lbl_downloaded"), self.lbl_downloaded)
        form.addRow(self.t("lbl_rate"), self.lbl_rate)
        form.addRow(self.t("lbl_time"), self.lbl_time)
        form.addRow(self.t("lbl_resume"), self.lbl_resume)
        sv.addLayout(form)
        self.details = QPlainTextEdit()
        self.details.setObjectName("detailsBox")
        self.details.setReadOnly(True)
        self.details.setMaximumHeight(110)
        self.details.hide()
        sv.addWidget(self.details)
        buttons = QHBoxLayout()
        self.btn_details = QPushButton(self.t("dlg_show_details"))
        self.btn_details.setObjectName("toolBtn")
        self.btn_details.clicked.connect(self._toggle_details)
        self.btn_pause = QPushButton(self.t("dlg_pause"))
        self.btn_cancel = QPushButton(self.t("dlg_cancel"))
        self.btn_close = QPushButton(self.t("dlg_close"))
        self.btn_pause.clicked.connect(self._pause)
        self.btn_cancel.clicked.connect(self._cancel)
        self.btn_close.clicked.connect(self.accept)
        buttons.addWidget(self.btn_details)
        buttons.addStretch(1)
        buttons.addWidget(self.btn_pause)
        buttons.addWidget(self.btn_cancel)
        buttons.addWidget(self.btn_close)
        sv.addLayout(buttons)
        tabs.addTab(status_tab, self.t("tab_status"))

        # ---- Speed Limiter tab ----
        limiter_tab = QWidget()
        lv = QVBoxLayout(limiter_tab)
        self.limit_check = QCheckBox(self.t("dlg_limit_enable"))
        row = QHBoxLayout()
        row.addWidget(QLabel(self.t("dlg_limit_to")))
        self.limit_spin = QSpinBox()
        self.limit_spin.setRange(1, 999999)
        self.limit_spin.setValue(512)
        self.limit_spin.setSuffix(" KB/s")
        row.addWidget(self.limit_spin)
        row.addStretch(1)
        lv.addWidget(self.limit_check)
        lv.addLayout(row)
        note = QLabel(self.t("dlg_limit_note"))
        note.setObjectName("fileUrl")
        lv.addWidget(note)
        lv.addStretch(1)
        tabs.addTab(limiter_tab, self.t("tab_limiter"))

        # ---- Options on completion tab ----
        opts_tab = QWidget()
        ov = QVBoxLayout(opts_tab)
        self.opt_open_file = QCheckBox(self.t("dlg_opt_open_file"))
        self.opt_open_folder = QCheckBox(self.t("dlg_opt_open_folder"))
        self.opt_close_app = QCheckBox(self.t("dlg_opt_close_app"))
        self.opt_shutdown = QCheckBox(self.t("dlg_opt_shutdown"))
        for c in (self.opt_open_file, self.opt_open_folder, self.opt_close_app, self.opt_shutdown):
            ov.addWidget(c)
        ov.addStretch(1)
        tabs.addTab(opts_tab, self.t("tab_completion"))

        self.update_from_job(job)

    def t(self, key: str) -> str:
        return self.lang.get(key) or ENGLISH.get(key) or key

    # ---- behavior ----

    def _toggle_details(self):
        visible = not self.details.isVisible()
        self.details.setVisible(visible)
        self.btn_details.setText(
            self.t("dlg_hide_details") if visible else self.t("dlg_show_details")
        )

    def _pause(self):
        if self.queue:
            self.queue.pause(self.jid)
        self.btn_pause.setEnabled(False)

    def _cancel(self):
        if self.queue:
            self.queue.cancel(self.jid)
        self.btn_pause.setEnabled(False)
        self.btn_cancel.setEnabled(False)

    def update_from_job(self, job: dict):
        done, total = job.get("done", 0), job.get("total", 0)
        speed = job.get("speed", 0.0) or 0.0
        if job.get("status") == "done":
            pct = 100
        elif total > 0:
            pct = int(done * 100 / total)
        else:
            pct = 0
        self.bar.set_progress(pct, speed)

        text, _ = STATUS_DISPLAY.get(job.get("status", ""), (job.get("status"), None))
        self.lbl_status.setText(text)
        self.lbl_size.setText(job.get("size_str") or human_size(total))
        self.lbl_downloaded.setText(f"{human_size(done)} of {human_size(total)}")
        mb_s = speed / (1024.0 * 1024.0)
        self.lbl_rate.setText(
            f"{mb_s:.2f} MB/sec ({mb_s * 8:.2f} Mbps)" if speed > 0 else "—"
        )
        self.lbl_time.setText(job.get("time_left") or "—")
        engine = job.get("engine")
        self.lbl_resume.setText(
            self.t("dlg_yes") if engine in (None, "A", "B") else self.t("dlg_unknown")
        )
        running = job.get("status") in ("running", "paused")
        self.btn_pause.setEnabled(running)
        self.btn_cancel.setEnabled(job.get("status") not in ("done", "cancelled"))
        self.details.setPlainText(
            "\n".join(
                [
                    f"{self.t('details_url')} {job.get('url', '')}",
                    f"{self.t('details_dest')} {job.get('dest', '')}",
                    f"{self.t('details_engine')} {engine or 'A'}  |  "
                    f"Threads: {job.get('threads', '-')}",
                    f"{self.t('details_job')} {self.jid}",
                ]
            )
        )


class SpeedProgressBar(QWidget):
    """Custom-painted progress bar with an emerald gradient fill.

    set_progress(pct, speed_bps) — pct 0..100, speed in bytes per second
    (rendered as MB/s). Pass speed_bps=None to keep the current speed.
    """

    # Deep neutral track so the emerald fill reads as the only bright thing
    # in the row; the old cyan-to-pink sweep fought the Neon Cyber chrome.
    BG = QColor("#1A1C23")
    LEFT = QColor("#11998E")
    RIGHT = QColor("#38EF7D")

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pct = 0
        self._speed_bps = 0.0
        self.setMinimumHeight(22)
        self.setMinimumWidth(150)

    def set_progress(self, pct=None, speed_bps=None):
        if pct is not None:
            self._pct = max(0, min(100, int(pct)))
        if speed_bps is not None:
            self._speed_bps = max(0.0, float(speed_bps))
        self.update()

    def speed_mb_s(self) -> float:
        return self._speed_bps / (1024.0 * 1024.0)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = self.rect().adjusted(1, 4, -1, -4)
        capsule = QRectF(r)
        radius = 4.0
        path = QPainterPath()
        path.addRoundedRect(capsule, radius, radius)

        # Background track.
        p.setPen(Qt.NoPen)
        p.setBrush(self.BG)
        p.drawPath(path)

        if self._pct > 0:
            width = max(capsule.width() * self._pct / 100.0, radius * 2)
            fill = QRectF(capsule.x(), capsule.y(), width, capsule.height())
            grad = QLinearGradient(capsule.topLeft(), capsule.topRight())
            grad.setColorAt(0.0, self.LEFT)
            grad.setColorAt(1.0, self.RIGHT)

            # Soft outer glow so a running download visibly "lights up".
            glow = QColor(self.LEFT)
            glow.setAlpha(38)
            p.setBrush(QBrush(glow))
            p.drawRoundedRect(
                capsule.adjusted(-1.5, -1.5, 1.5, 1.5), radius + 1.5, radius + 1.5
            )

            p.setBrush(QBrush(grad))
            p.save()
            p.setClipPath(path)  # keeps the left edge square at any width
            p.drawRect(fill)
            p.restore()

        font = QFont(self.font())
        # 8pt bold: readable inside the 22px row without crowding the fill.
        font.setPointSizeF(8.0)
        font.setBold(True)
        p.setFont(font)
        p.setPen(QPen(QColor("#FFFFFF")))
        text = f"{self._pct}%  |  {self.speed_mb_s():.1f} MB/s"
        text_rect = capsule.adjusted(8, 0, -8, 0)
        p.drawText(text_rect, Qt.AlignVCenter | Qt.AlignHCenter, text)


class SpeedSparkline(QWidget):
    """Small fixed-size sparkline of recent total-speed samples (bytes/s)."""

    def __init__(self, parent=None, max_points: int = 60):
        super().__init__(parent)
        self._samples = []
        self._max_points = max_points
        self.setFixedSize(150, 32)

    def add_sample(self, speed_bps: float):
        self._samples.append(max(0.0, float(speed_bps)))
        if len(self._samples) > self._max_points:
            self._samples = self._samples[-self._max_points:]
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#12141A"))
        p.drawRoundedRect(r, 6, 6)

        if len(self._samples) < 2:
            return

        peak = max(self._samples) or 1.0
        step = r.width() / max(1, self._max_points - 1)
        offset = (self._max_points - len(self._samples)) * step
        points = []
        for i, s in enumerate(self._samples):
            x = r.x() + offset + i * step
            y = r.bottom() - 2.0 - (s / peak) * (r.height() - 5.0)
            points.append(QPointF(x, y))

        grad = QLinearGradient(r.topLeft(), r.topRight())
        grad.setColorAt(0.0, QColor("#66FCF1"))
        grad.setColorAt(1.0, QColor("#FF007F"))
        pen = QPen(QBrush(grad), 1.8)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        p.drawPolyline(QPolygonF(points))

        # soft area fill under the line
        area = QPolygonF(points)
        area.append(QPointF(points[-1].x(), r.bottom() - 1))
        area.append(QPointF(points[0].x(), r.bottom() - 1))
        fill_grad = QLinearGradient(r.topLeft(), r.bottomLeft())
        top = QColor("#66FCF1")
        top.setAlpha(60)
        bottom = QColor("#66FCF1")
        bottom.setAlpha(0)
        fill_grad.setColorAt(0.0, top)
        fill_grad.setColorAt(1.0, bottom)
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(fill_grad))
        p.drawPolygon(area)
