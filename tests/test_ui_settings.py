import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"

import http.server
import json
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QApplication, QPushButton

import ui.main_window as mw_module
from core.queue import Queue
from ui.main_window import MainWindow
from ui.settings_dialog import CONFIG_PATH, SettingsDialog

SIZE = 2 * 1024 * 1024
PAYLOAD = b"x" * SIZE


class _SlowHandler(http.server.BaseHTTPRequestHandler):
    """Single-stream (no ranges) so Engine A pause freezes mid-download."""

    def log_message(self, *a):
        pass

    def do_HEAD(self):
        self.send_response(200)
        self.send_header("Content-Length", str(SIZE))
        self.send_header("Accept-Ranges", "none")
        self.end_headers()

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Length", str(SIZE))
        self.end_headers()
        # ~4s total for 2MB: slow enough that the UI's 1s timer observes
        # "running" before the job completes, leaving time to Pause/Cancel.
        for i in range(0, SIZE, 65536):
            try:
                self.wfile.write(PAYLOAD[i : i + 65536])
            except OSError:
                return  # client hung up mid-stream (cancel)
            time.sleep(0.12)


def _make_server():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _SlowHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/f.bin"


def _job(q, jid):
    return [j for j in q.list_jobs() if j["id"] == jid][0]


def _find_button(widget, text):
    # Buttons may be icon-only with the action name as their tooltip.
    for b in widget.findChildren(QPushButton):
        if b.text() == text or b.toolTip() == text:
            return b
    return None


def _pump_until(app, window, row, want, timeout=8):
    deadline = time.time() + timeout
    while time.time() < deadline:
        app.processEvents()
        if window.table.item(row, 1).text() == want:
            return True
        time.sleep(0.05)
    return False


def test_queue_pause_resume_cancel():
    print("test_queue_pause_resume_cancel:")
    srv, url = _make_server()
    tmpdir = tempfile.mkdtemp()
    try:
        q = Queue(db_path=str(Path(tmpdir) / "q.db"), max_concurrent=1, out_dir=tmpdir)

        jid = q.add(url, str(Path(tmpdir) / "f.bin"))
        q.start(jid)
        time.sleep(0.4)
        assert _job(q, jid)["status"] == "running", _job(q, jid)

        q.pause(jid)
        time.sleep(0.1)
        assert _job(q, jid)["status"] == "paused", _job(q, jid)
        paused_done = _job(q, jid)["done"]
        time.sleep(0.3)
        assert _job(q, jid)["done"] == paused_done, "progress advanced while paused"
        print("  pause: OK")

        q.resume(jid)
        time.sleep(0.1)
        assert _job(q, jid)["status"] == "running", _job(q, jid)
        q.wait(jid, timeout=30)
        assert _job(q, jid)["status"] == "done", _job(q, jid)
        print("  resume: OK")

        jid2 = q.add(url, str(Path(tmpdir) / "g.bin"))
        q.start(jid2)
        time.sleep(0.4)
        q.cancel(jid2)
        q.wait(jid2, timeout=30)
        assert _job(q, jid2)["status"] == "cancelled", _job(q, jid2)
        print("  cancel: OK")
    finally:
        srv.shutdown()
        shutil.rmtree(tmpdir, ignore_errors=True)
    print("  PASSED")


def test_ui_action_buttons():
    print("test_ui_action_buttons:")
    srv, url = _make_server()
    tmpdir = tempfile.mkdtemp()
    old_cwd = os.getcwd()
    os.chdir(tmpdir)  # reelio.db and downloads land in temp
    try:
        app = QApplication.instance() or QApplication(sys.argv)
        window = MainWindow()
        try:
            window.add_job(url)
            assert _pump_until(app, window, 0, "running"), "job never reached running"

            # Actions live in the last column (index 6) of the 7-column table.
            panel = window.table.cellWidget(0, 6)
            pause_btn = _find_button(panel, "Pause")
            resume_btn = _find_button(panel, "Resume")
            cancel_btn = _find_button(panel, "Cancel")
            assert pause_btn and resume_btn and cancel_btn, "action buttons missing"

            pause_btn.click()
            assert _pump_until(app, window, 0, "paused"), "Pause click did not pause"
            print("  Pause button: OK")

            resume_btn.click()
            assert _pump_until(app, window, 0, "done"), "Resume click did not finish job"
            print("  Resume button: OK")

            window.add_job(url)
            assert _pump_until(app, window, 1, "running"), "second job never running"
            cancel_btn2 = _find_button(window.table.cellWidget(1, 6), "Cancel")
            cancel_btn2.click()
            assert _pump_until(app, window, 1, "cancelled"), "Cancel click did not cancel"
            print("  Cancel button: OK")
        finally:
            window.close()
    finally:
        os.chdir(old_cwd)
        srv.shutdown()
        shutil.rmtree(tmpdir, ignore_errors=True)
    print("  PASSED")


def test_settings_dialog():
    print("test_settings_dialog:")
    # Isolate the real config file for the duration of the test.
    existed = CONFIG_PATH.exists()
    backup = CONFIG_PATH.read_bytes() if existed else None
    if existed:
        CONFIG_PATH.unlink()

    tmpdir = tempfile.mkdtemp()
    old_cwd = os.getcwd()
    os.chdir(tmpdir)
    try:
        app = QApplication.instance() or QApplication(sys.argv)

        dlg = SettingsDialog()
        assert dlg.folder_edit.text() == os.getcwd(), dlg.folder_edit.text()
        assert dlg.theme_combo.currentText() == "System"
        dlg.close()
        print("  defaults (cwd folder, System theme): OK")

        window = MainWindow()
        try:
            dlg2 = SettingsDialog(window.config, window)
            dlg2.folder_edit.setText(str(tmpdir))
            dlg2.theme_combo.setCurrentText("Dark")
            got = {}
            dlg2.settings_saved.connect(got.update)
            dlg2._on_save()
            assert got.get("download_folder") == str(tmpdir), got
            assert got.get("theme") == "Dark", got
            on_disk = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            assert on_disk == {
                "download_folder": str(tmpdir),
                "theme": "Dark",
                "language": "en",
                "proxy_url": "",
            }, on_disk
            print("  Save writes config.json + emits settings_saved: OK")

            window._apply_settings(got)
            assert window.queue.out_dir == str(tmpdir), window.queue.out_dir
            assert window.download_folder == str(tmpdir)
            print("  _apply_settings updates queue out_dir: OK")
        finally:
            window.close()

        # Settings button wiring, without a modal exec() loop.
        created = []

        class FakeDialog(QObject):
            settings_saved = Signal(dict)

            def __init__(self, current=None, parent=None):
                super().__init__(parent)
                created.append(self)

            def exec(self):
                self.settings_saved.emit({"download_folder": str(tmpdir), "theme": "Light"})

        real_dialog = mw_module.SettingsDialog
        mw_module.SettingsDialog = FakeDialog
        try:
            window2 = MainWindow()
            try:
                window2.btn_settings.click()
                assert created, "Settings button did not open the dialog"
                assert window2.config.get("theme") == "Light", window2.config
                print("  Settings button opens dialog and applies saved config: OK")
            finally:
                window2.close()
        finally:
            mw_module.SettingsDialog = real_dialog
    finally:
        os.chdir(old_cwd)
        shutil.rmtree(tmpdir, ignore_errors=True)
        if existed:
            CONFIG_PATH.write_bytes(backup)
        elif CONFIG_PATH.exists():
            CONFIG_PATH.unlink()
    print("  PASSED")


def main():
    test_queue_pause_resume_cancel()
    test_ui_action_buttons()
    test_settings_dialog()
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
