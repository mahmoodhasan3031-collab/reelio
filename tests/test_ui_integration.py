import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"

import shutil
import sys
import tempfile
import threading
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtWidgets import QApplication

from ui.main_window import MainWindow

SIZE = 1048576
PAYLOAD = b"x" * SIZE


class Handler(BaseHTTPRequestHandler):
    """Serves a 1 MB file; honors Range so Engine A's multi-thread
    path receives proper 206 slices."""

    def log_message(self, *args):
        pass

    def do_HEAD(self):
        self.send_response(200)
        self.send_header("Content-Length", str(SIZE))
        self.send_header("Accept-Ranges", "bytes")
        self.end_headers()

    def do_GET(self):
        range_header = self.headers.get("Range")
        if range_header and range_header.lower().startswith("bytes="):
            spec = range_header.split("=", 1)[1]
            start_s, _, end_s = spec.partition("-")
            start = int(start_s)
            end = min(int(end_s), SIZE - 1) if end_s else SIZE - 1
            chunk = PAYLOAD[start : end + 1]
            self.send_response(206)
            self.send_header("Content-Length", str(len(chunk)))
            self.send_header("Content-Range", f"bytes {start}-{end}/{SIZE}")
            self.end_headers()
            self.wfile.write(chunk)
        else:
            self.send_response(200)
            self.send_header("Content-Length", str(SIZE))
            self.end_headers()
            self.wfile.write(PAYLOAD)


def main():
    # Port 0 = ephemeral: the app's own extension server owns 8765, so the
    # test server must not fight it for a fixed port.
    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]

    tmpdir = tempfile.mkdtemp()
    old_cwd = os.getcwd()
    os.chdir(tmpdir)  # reelio.db and test.bin land here, not in the repo

    try:
        app = QApplication.instance() or QApplication(sys.argv)
        window = MainWindow()
        try:
            # Force a hermetic download folder: the user's real config may
            # point download_folder anywhere, but this test must only ever
            # touch tmpdir.
            window.download_folder = tmpdir
            window.queue.out_dir = tmpdir
            window.add_job(f"http://127.0.0.1:{port}/test.bin")
            assert window.table.rowCount() == 1, window.table.rowCount()
            assert window.table.item(0, 1).text() == "pending"

            deadline = time.time() + 10
            while time.time() < deadline:
                app.processEvents()
                if window.table.item(0, 1).text() == "done":
                    break
                time.sleep(0.05)

            status = window.table.item(0, 1).text()
            assert status == "done", f"status={status!r}"
            assert window.table.item(0, 2).text() == "100%", (
                window.table.item(0, 2).text()
            )

            # .bin falls into the "Other" auto-categorization subfolder
            downloaded = Path(tmpdir) / "Other" / "test.bin"
            assert downloaded.exists(), f"missing: {downloaded}"
            assert downloaded.stat().st_size == SIZE, downloaded.stat().st_size
            assert downloaded.read_bytes() == PAYLOAD, "content mismatch"
            print("  test_ui_integration: PASSED")
            print(f"  file: {downloaded} ({downloaded.stat().st_size} bytes)")
            print(f"  final status: {status}, progress: 100%")
        finally:
            window.close()
    finally:
        os.chdir(old_cwd)
        server.shutdown()
        shutil.rmtree(tmpdir, ignore_errors=True)
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
