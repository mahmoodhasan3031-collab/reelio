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

        self.btn_add.clicked.connect(self.on_add_clicked)
        self.btn_download.clicked.connect(self.on_download_clicked)
        self.btn_settings.clicked.connect(self.on_settings_clicked)

    def add_job(self, url: str, status: str = "pending"):
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem(url))
        self.table.setItem(row, 1, QTableWidgetItem(status))
        self.table.setItem(row, 2, QTableWidgetItem("0%"))
        self.table.setCellWidget(row, 3, QPushButton("⋮"))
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

    def on_download_clicked(self):
        pass

    def on_settings_clicked(self):
        QMessageBox.information(self, "Settings", "Settings coming soon")
