import http.server
import sqlite3
import tempfile
import threading
import time
from pathlib import Path

from core.queue import Queue

SIZE = 2 * 1024 * 1024
PAYLOAD = b"x" * SIZE


class _SlowHandler(http.server.BaseHTTPRequestHandler):
    """Serves SIZE bytes slowly so cancel can land mid-download."""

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
        for i in range(0, SIZE, 65536):
            try:
                self.wfile.write(PAYLOAD[i : i + 65536])
            except OSError:
                return  # client hung up mid-stream (e.g. cancelled download)
            time.sleep(0.03)


def _make_server():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _SlowHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/f.bin"


def test_cancel_mid_flight_stays_cancelled():
    srv, url = _make_server()
    try:
        tmp = Path(tempfile.mkdtemp())
        db = str(tmp / "q.db")
        q = Queue(db_path=db, max_concurrent=2)

        jid = q.add(url, str(tmp / "c.bin"))
        q.start(jid)
        time.sleep(0.3)  # download takes ~1s; cancel mid-flight

        q.cancel(jid)
        assert q.list_jobs()[0]["status"] == "cancelled"

        q.wait(jid, timeout=30)
        final = [j for j in q.list_jobs() if j["id"] == jid][0]
        assert final["status"] == "cancelled", final

        row = sqlite3.connect(db).execute(
            "SELECT status FROM jobs WHERE id=?", (jid,)
        ).fetchone()
        assert row[0] == "cancelled", row
    finally:
        srv.shutdown()


if __name__ == "__main__":
    test_cancel_mid_flight_stays_cancelled()
    print("test_cancel_mid_flight_stays_cancelled: PASSED")
