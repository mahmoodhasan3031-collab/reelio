import sys

from PySide6.QtWidgets import QApplication, QInputDialog, QMessageBox

from core.license import verify_and_register
from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    # Fusion gives the QSS themes a consistent base across Windows styles.
    app.setStyle("Fusion")

    # License gate: nothing is shown until a valid key is registered.
    key, ok = QInputDialog.getText(None, "License", "Enter your Reelio license key:")
    if not ok or not key.strip():
        QMessageBox.critical(
            None, "License Required", "No license key provided. Exiting."
        )
        sys.exit(1)
    result = verify_and_register(key.strip())
    if not result["valid"]:
        QMessageBox.critical(
            None,
            "Invalid License",
            f"Reason: {result['reason']}\n{result.get('payload')}",
        )
        sys.exit(1)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
