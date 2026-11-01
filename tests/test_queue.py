import http.server
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.queue import Queue

# Engine B needs ffmpeg (merging) and deno (yt-dlp JS challenges) on PATH.
# If the project ships them in tools/bin, make them visible before any
# download starts.
_TOOLS_BIN = Path(__file__).resolve().parent.parent / "tools" / "bin"
if _TOOLS_BIN.exists():
    os.environ["PATH"] = str(_TOOLS_BIN) + os.pathsep + os.environ.get("PATH", "")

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


def test_engine_b():
    tmpdir = tempfile.mkdtemp()
    db = str(Path(tmpdir) / "test_engine_b.db")
    q = Queue(db_path=db, max_concurrent=1, out_dir=tmpdir)
    events = []
    try:
        jid = q.add(
            "https://www.youtube.com/watch?v=jNQXAC9IVRw", "youtube_test.mp4"
        )
        assert q._jobs[jid]["engine"] == "B", "URL should route to Engine B"
        q.start(jid, lambda j, d, t: events.append((j, d, t)))
        q.wait(jid, timeout=30)
        result = [j for j in q.list_jobs() if j["id"] == jid][0]
        assert result["status"] == "done", (
            f"status={result['status']!r} error={result['error']!r}"
        )
        assert events, "no progress events"
        media = [
            p
            for p in Path(tmpdir).rglob("*")
            if p.suffix.lower() in (".mp4", ".webm", ".mkv")
            and p.stat().st_size > 0
        ]
        assert media, f"no media file produced in {tmpdir}"
        # auto-categorization places video files under Video/
        assert media[0].parent.name == "Video", media[0]
        print(
            f"  test_engine_b: PASSED  file={media[0].name} "
            f"({media[0].stat().st_size} bytes, {len(events)} progress events)"
        )
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    test_cancel_mid_flight_stays_cancelled()
    print("test_cancel_mid_flight_stays_cancelled: PASSED")
    test_engine_b()
