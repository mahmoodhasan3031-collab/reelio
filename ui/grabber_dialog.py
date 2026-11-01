"""Site Grabber dialog: scan a webpage and pick files to download."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from core.grabber import scan_page
from ui.languages import ENGLISH


class GrabberDialog(QDialog):
    """Scan a webpage for downloadable files and select some to enqueue."""

    def __init__(self, lang_dict=None, parent=None):
        super().__init__(parent)
        self.lang = dict(lang_dict or ENGLISH)
        self.selected_urls = []

        self.setWindowTitle(self.t("site_grabber"))
        self.setMinimumWidth(680)

        lay = QVBoxLayout(self)

        top = QHBoxLayout()
        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText(self.t("grabber_url_placeholder"))
        self.btn_scan = QPushButton(self.t("scan"))
        self.btn_scan.setDefault(True)
        top.addWidget(self.url_edit, 1)
        top.addWidget(self.btn_scan)
        lay.addLayout(top)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(
            ["", self.t("grabber_filename"), self.t("grabber_type")]
        )
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        lay.addWidget(self.table, 1)

        self.status_label = QLabel("")
        self.status_label.setObjectName("statusLabel")
        lay.addWidget(self.status_label)

        bottom = QHBoxLayout()
        bottom.addStretch(1)
        self.btn_download = QPushButton(self.t("grabber_download_selected"))
        bottom.addWidget(self.btn_download)
        lay.addLayout(bottom)

        self.btn_scan.clicked.connect(self.on_scan)
        self.btn_download.clicked.connect(self.on_download_selected)

    def t(self, key: str) -> str:
        return self.lang.get(key) or ENGLISH.get(key) or key

    def on_scan(self):
        url = self.url_edit.text().strip()
        if not url:
            return
        self.btn_scan.setEnabled(False)
        self.status_label.setText("...")
        QApplication.processEvents()  # repaint before the blocking scan
        try:
            results = scan_page(url)
        except Exception as e:
            self.status_label.setText(
                self.t("grabber_scan_failed").format(error=str(e)[:140])
            )
            self.btn_scan.setEnabled(True)
            return
        self.btn_scan.setEnabled(True)

        self.table.setRowCount(0)
        for item in results:
            row = self.table.rowCount()
            self.table.insertRow(row)
            check = QTableWidgetItem()
            check.setCheckState(Qt.CheckState.Checked)
            self.table.setItem(row, 0, check)
            name_item = QTableWidgetItem(item["filename"])
            name_item.setToolTip(item["url"])
            self.table.setItem(row, 1, name_item)
            self.table.setItem(row, 2, QTableWidgetItem(item["type"]))

        if results:
            self.status_label.setText(self.t("grabber_found").format(n=len(results)))
        else:
            self.status_label.setText(self.t("grabber_no_files"))

    def on_download_selected(self):
        urls = []
        for row in range(self.table.rowCount()):
            check = self.table.item(row, 0)
            name = self.table.item(row, 1)
            if check and check.checkState() == Qt.CheckState.Checked and name:
                urls.append(name.toolTip())
        self.selected_urls = [u for u in urls if u]
        self.accept()
