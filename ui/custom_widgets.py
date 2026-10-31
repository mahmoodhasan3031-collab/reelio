"""Custom-painted widgets for the Reelio UI.

SpeedProgressBar draws its own rounded capsule with a neon gradient fill
(no QProgressBar), showing "{pct}%  |  {speed} MB/s" inside the bar.
"""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetrics, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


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
    """First-column card: bold file name with the URL as muted subtext."""

    def __init__(self, url: str, name: str, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, False)
        self.setToolTip(url)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 2, 4, 2)
        lay.setSpacing(1)
        self.name_label = QLabel(name)
        self.name_label.setObjectName("fileName")
        self.url_label = ElidedLabel(url)
        self.url_label.setObjectName("fileUrl")
        lay.addWidget(self.name_label)
        lay.addWidget(self.url_label)


class SpeedProgressBar(QWidget):
    """Custom-painted capsule bar with a neon gradient fill.

    set_progress(pct, speed_bps) — pct 0..100, speed in bytes per second
    (rendered as MB/s). Pass speed_bps=None to keep the current speed.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pct = 0
        self._speed_bps = 0.0
        self.setMinimumHeight(24)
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
        r = self.rect().adjusted(1, 3, -1, -3)
        capsule = QRectF(r)
        radius = capsule.height() / 2.0
        path = QPainterPath()
        path.addRoundedRect(capsule, radius, radius)

        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#1c1c22"))
        p.drawPath(path)

        if self._pct > 0:
            width = max(capsule.width() * self._pct / 100.0, capsule.height())
            fill = QRectF(capsule.x(), capsule.y(), width, capsule.height())
            grad = QLinearGradient(fill.topLeft(), fill.topRight())
            grad.setColorAt(0.0, QColor("#22d3ee"))
            grad.setColorAt(0.5, QColor("#3b82f6"))
            grad.setColorAt(1.0, QColor("#a855f7"))
            p.setBrush(QBrush(grad))
            p.save()
            p.setClipPath(path)  # keeps the left edge rounded at any width
            p.drawRect(fill)
            p.restore()

        font = QFont(self.font())
        font.setPointSizeF(8.5)
        font.setBold(True)
        p.setFont(font)
        p.setPen(QPen(QColor("#fafafa")))
        text = f"{self._pct}%  |  {self.speed_mb_s():.1f} MB/s"
        p.drawText(capsule, Qt.AlignCenter, text)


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
        p.setBrush(QColor("#1c1c22"))
        p.drawRoundedRect(r, 8, 8)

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
        grad.setColorAt(0.0, QColor("#22d3ee"))
        grad.setColorAt(1.0, QColor("#a855f7"))
        pen = QPen(QBrush(grad), 1.8)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        p.drawPolyline(QPolygonF(points))

        # soft area fill under the line
        area = QPolygonF(points)
        area.append(QPointF(points[-1].x(), r.bottom() - 1))
        area.append(QPointF(points[0].x(), r.bottom() - 1))
        fill_grad = QLinearGradient(r.topLeft(), r.bottomLeft())
        top = QColor("#3b82f6")
        top.setAlpha(60)
        bottom = QColor("#3b82f6")
        bottom.setAlpha(0)
        fill_grad.setColorAt(0.0, top)
        fill_grad.setColorAt(1.0, bottom)
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(fill_grad))
        p.drawPolygon(area)
