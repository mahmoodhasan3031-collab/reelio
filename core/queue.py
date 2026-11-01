import math
import shutil
import sqlite3
import threading
import time
import uuid
from pathlib import Path

from core.downloader import DownloadJob
from core.media import MediaDownloader

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    url TEXT NOT NULL,
    dest TEXT NOT NULL,
    status TEXT NOT NULL,
    threads INTEGER NOT NULL,
    total INTEGER DEFAULT 0,
    done INTEGER DEFAULT 0,
    error TEXT,
    created REAL NOT NULL,
    updated REAL NOT NULL
);
"""

ENGINE_A_EXTENSIONS = (
    ".mp4",
    ".zip",
    ".exe",
    ".pdf",
    ".bin",
    ".7z",
    ".rar",
    ".iso",
    ".mp3",
    ".dat",
)


def _engine_for(url: str) -> str:
    return "A" if url.lower().endswith(ENGINE_A_EXTENSIONS) else "B"


def human_size(n) -> str:
    """Format a byte count as e.g. '352.07 MB'."""
    try:
        n = float(n)
    except (TypeError, ValueError):
        return "—"
    if n <= 0:
        return "—"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{int(n)} B" if unit == "B" else f"{n:.2f} {unit}"
        n /= 1024.0
    return "—"


def _fmt_time_left(seconds) -> str:
    """Format remaining seconds as 'MM:SS' (or 'H:MM:SS' beyond an hour)."""
    try:
        seconds = math.ceil(float(seconds))
    except (TypeError, ValueError):
        return ""
    if seconds <= 0:
        return ""
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


CATEGORY_FOLDERS = [
    ("Video", (".mp4", ".mkv", ".webm")),
    ("Music", (".mp3", ".m4a")),
    ("Programs", (".exe", ".msi", ".zip", ".rar")),
    ("Documents", (".pdf", ".docx", ".txt")),
]


def categorize_path(filename: str) -> str:
    """Map a file name to its category subfolder ('Other' as fallback)."""
    name = (filename or "").lower()
    for folder, extensions in CATEGORY_FOLDERS:
        if any(name.endswith(ext) for ext in extensions):
            return folder
    return "Other"


class Queue:
    def __init__(
        self,
        db_path: str = "reelio.db",
        max_concurrent: int = 3,
        out_dir: str = ".",
    ):
        self.db_path = db_path
        self.max_concurrent = max_concurrent
        self.out_dir = out_dir
        self._lock = threading.Lock()
        self._jobs = {}
        self._workers = {}
        self._init_db()
        self._load_pending()

    def _conn(self):
        return sqlite3.connect(self.db_path, check_same_thread=False)

    def _init_db(self):
        with self._conn() as c:
            c.executescript(SCHEMA)

    def _load_pending(self):
        with self._conn() as c:
            rows = c.execute(
                "SELECT id, url, dest, status, threads, total, done, error "
                "FROM jobs WHERE status IN ('pending','running','paused')"
            ).fetchall()
        for jid, url, dest, status, threads, total, done, error in rows:
            new_status = "pending" if status == "running" else status
            self._jobs[jid] = {
                "url": url,
                "dest": dest,
                "status": new_status,
                "threads": threads,
                "engine": _engine_for(url),
                "job": None,
                "media_dl": None,
                "done": done or 0,
                "total": total or 0,
                "error": error,
                "speed": 0.0,
                "last_done": 0,
                "last_ts": None,
                "time_left": None,
                "is_audio": False,
            }
            if new_status != status:
                self._save(jid, status=new_status)

    def _save(self, jid, **fields):
        fields["updated"] = time.time()
        cols = ", ".join(f"{k}=?" for k in fields)
        vals = list(fields.values()) + [jid]
        with self._conn() as c:
            c.execute(f"UPDATE jobs SET {cols} WHERE id=?", vals)

    def add(self, url: str, dest: str, threads: int = 8, is_audio: bool = False) -> str:
        jid = uuid.uuid4().hex[:12]
        engine = _engine_for(url)
        now = time.time()
        with self._conn() as c:
            c.execute(
                "INSERT INTO jobs (id, url, dest, status, threads, total, done, "
                "error, created, updated) VALUES (?, ?, ?, 'pending', ?, 0, 0, NULL, ?, ?)",
                (jid, url, dest, threads, now, now),
            )
        with self._lock:
            self._jobs[jid] = {
                "url": url,
                "dest": dest,
                "status": "pending",
                "threads": threads,
                "engine": engine,
                "job": None,
                "media_dl": None,
                "done": 0,
                "total": 0,
                "error": None,
                "speed": 0.0,
                "last_done": 0,
                "last_ts": None,
                "time_left": None,
                "is_audio": bool(is_audio),
            }
        return jid

    def list_jobs(self):
        now = time.time()
        with self._lock:
            snapshot = []
            for jid, j in self._jobs.items():
                speed = j.get("speed", 0.0)
                # Stale or non-running jobs report zero speed.
                if j["status"] != "running" or now - (j.get("last_ts") or 0) > 2.0:
                    speed = 0.0
                snapshot.append(
                    {
                        "id": jid,
                        "url": j["url"],
                        "dest": j["dest"],
                        "status": j["status"],
                        "threads": j["threads"],
                        "done": j.get("done", 0),
                        "total": j.get("total", 0),
                        "error": j.get("error"),
                        "speed": round(speed, 1),
                        "size_str": human_size(j.get("total", 0)),
                        "time_left": (
                            _fmt_time_left(j.get("time_left") or 0)
                            if j["status"] == "running"
                            else ""
                        ),
                    }
                )
        return snapshot

    def start(self, jid: str, progress_cb=None):
        with self._lock:
            if jid not in self._jobs:
                raise KeyError(jid)
            if jid in self._workers:
                return
            info = self._jobs[jid]
            info["status"] = "running"
            info["error"] = None
            # Reserve the slot now so concurrent start_all calls (e.g. from
            # finishing runners) cannot double-start the same job.
            self._workers[jid] = None
        self._save(jid, status="running", error=None)

        def progress(done, total):
            now = time.time()
            prev_ts = info.get("last_ts")
            if prev_ts:
                dt = now - prev_ts
                if dt >= 0.02:
                    inst = max(0.0, (done - info.get("last_done", 0)) / dt)
                    # Exponential smoothing keeps the displayed speed stable.
                    info["speed"] = inst * 0.4 + (info.get("speed") or 0.0) * 0.6
                if info.get("speed"):
                    remaining = (total or 0) - done
                    info["time_left"] = (
                        max(0.0, remaining / info["speed"]) if remaining > 0 else 0.0
                    )
            info["last_done"] = done
            info["last_ts"] = now
            info["done"] = done
            info["total"] = total
            self._save(jid, done=done, total=total)
            if progress_cb:
                progress_cb(jid, done, total)

        engine = info.get("engine") or _engine_for(info["url"])
        if engine == "B":
            media_dl = MediaDownloader(self.out_dir, progress_cb=progress)
            info["media_dl"] = media_dl

            def runner():
                try:
                    final = media_dl.download(
                        info["url"], extract_audio=bool(info.get("is_audio"))
                    )
                    final = self._categorize(info, final)
                    info["status"] = "done"
                    self._save(
                        jid, status="done", done=info.get("total", 0), dest=final
                    )
                except Exception as e:
                    if media_dl.cancelled:
                        info["status"] = "cancelled"
                        self._save(jid, status="cancelled")
                    else:
                        info["status"] = "failed"
                        info["error"] = str(e)
                        self._save(jid, status="failed", error=str(e))
                finally:
                    info["speed"] = 0.0
                    info["last_ts"] = None
                    with self._lock:
                        self._workers.pop(jid, None)
                    # Keep the queue saturated: launch the next pending job.
                    self.start_all(progress_cb)
        else:
            job = DownloadJob(info["url"], info["dest"], info["threads"])
            info["job"] = job

            def runner():
                try:
                    final = job.download(progress=progress)
                    if job.stopped:
                        info["status"] = "cancelled"
                        self._save(jid, status="cancelled")
                        return
                    final = self._categorize(info, final)
                    info["status"] = "done"
                    self._save(
                        jid, status="done", done=info.get("total", 0), dest=final
                    )
                except Exception as e:
                    info["status"] = "failed"
                    info["error"] = str(e)
                    self._save(jid, status="failed", error=str(e))
                finally:
                    info["speed"] = 0.0
                    info["last_ts"] = None
                    with self._lock:
                        self._workers.pop(jid, None)
                    # Keep the queue saturated: launch the next pending job.
                    self.start_all(progress_cb)

        t = threading.Thread(target=runner, daemon=True)
        with self._lock:
            self._workers[jid] = t
        t.start()

    def _categorize(self, info: dict, path: str) -> str:
        """Move a finished download into its category subfolder (best effort).

        Returns the new path, or the original path if the move was not
        possible. Updates info["dest"] to the final location.
        """
        try:
            src = Path(path)
            if not src.is_file():
                return path
            dest_dir = Path(self.out_dir) / categorize_path(src.name)
            if src.parent == dest_dir:
                return str(src)
            dest_dir.mkdir(parents=True, exist_ok=True)
            target = dest_dir / src.name
            if target.exists():
                stem, suffix, i = src.stem, src.suffix, 1
                while target.exists():
                    target = dest_dir / f"{stem} ({i}){suffix}"
                    i += 1
            shutil.move(str(src), str(target))
            info["dest"] = str(target)
            return str(target)
        except Exception:
            return path

    def start_all(self, progress_cb=None):
        with self._lock:
            running = sum(1 for j in self._jobs.values() if j["status"] == "running")
            slots = max(0, self.max_concurrent - running)
            pending = [jid for jid, j in self._jobs.items() if j["status"] == "pending"]
        for jid in pending[:slots]:
            self.start(jid, progress_cb)

    def pause(self, jid: str):
        with self._lock:
            info = self._jobs.get(jid)
            if not info or info.get("job") is None:
                return
            info["job"].paused = True
            info["status"] = "paused"
        self._save(jid, status="paused")

    def resume(self, jid: str):
        with self._lock:
            info = self._jobs.get(jid)
            if not info:
                return
            if info.get("job") is not None:
                info["job"].paused = False
                info["status"] = "running"
                self._save(jid, status="running")
                return
            if info["status"] == "paused":
                restart = True
            else:
                restart = False
        if restart:
            self.start(jid)

    def cancel(self, jid: str):
        with self._lock:
            info = self._jobs.get(jid)
            if not info:
                return
            if info.get("job") is not None:
                info["job"].stopped = True
            if info.get("media_dl") is not None:
                info["media_dl"].cancel()
            info["status"] = "cancelled"
        self._save(jid, status="cancelled")

    def remove(self, jid: str):
        """Drop a job entirely: cancel it if running, forget it, delete its row."""
        with self._lock:
            info = self._jobs.pop(jid, None)
        if not info:
            return
        if info.get("job") is not None:
            info["job"].stopped = True
        if info.get("media_dl") is not None:
            info["media_dl"].cancel()
        with self._conn() as c:
            c.execute("DELETE FROM jobs WHERE id=?", (jid,))

    def wait(self, jid: str, timeout: float = None):
        with self._lock:
            t = self._workers.get(jid)
        if t:
            t.join(timeout)
