import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtWidgets import QApplication

from ui.main_window import MainWindow


def test_add_job(window):
    window.add_job("https://example.com/test.mp4")
    assert window.table.rowCount() == 1, f"rowCount={window.table.rowCount()}"
    assert window.table.item(0, 0).text() == "https://example.com/test.mp4"
    assert window.table.item(0, 1).text() == "pending"
    assert window.table.item(0, 2).text() == "0%"
    print("  test_add_job: PASSED")


def test_update_job(window):
    window.update_job(0, status="done", progress=100)
    assert window.table.item(0, 1).text() == "done"
    assert window.table.item(0, 2).text() == "100%"
    print("  test_update_job: PASSED")


def test_add_second_job(window):
    window.add_job("https://example.com/2.mp4")
    assert window.table.rowCount() == 2, f"rowCount={window.table.rowCount()}"
    assert window.table.item(1, 1).text() == "pending"
    print("  test_add_second_job: PASSED")


def main():
    app = QApplication.instance() or QApplication(sys.argv)
    window = MainWindow()
    try:
        test_add_job(window)
        test_update_job(window)
        test_add_second_job(window)
    finally:
        window.close()
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
