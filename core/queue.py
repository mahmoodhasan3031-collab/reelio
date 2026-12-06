import math
import os
import shutil
import sqlite3
import threading
import time
import uuid
from pathlib import Path

from core.downloader import DownloadJob
from core.media import MediaDownloader, normalize_quality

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
    updated REAL NOT NULL,
    scheduled_time REAL DEFAULT 0,
    proxy TEXT DEFAULT '',
    quality TEXT DEFAULT 'best'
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
    ("Pictures", (".jpg", ".jpeg", ".png", ".webp")),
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
        # The packaged app keeps its DB under %APPDATA%\Reelio. Make sure
        # the directory exists before sqlite opens the file, otherwise
        # sqlite reports "unable to open database file" on a clean profile.
        parent = os.path.dirname(os.path.abspath(db_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        self.max_concurrent = max_concurrent
        self.out_dir = out_dir
        self._lock = threading.Lock()
        self._jobs = {}
        self._workers = {}
        self._init_db()
        self._load_pending()

        self._sched_stop = threading.Event()
        self._sched_thread = threading.Thread(
            target=self._scheduler_loop, name="reelio-scheduler", daemon=True
        )
        self._sched_thread.start()

    def _scheduler_loop(self):
        """Start pending jobs whose scheduled_time has arrived (every 5s)."""
        while not self._sched_stop.wait(5):
            now = time.time()
            with self._lock:
                due = [
                    jid
                    for jid, j in self._jobs.items()
                    if j["status"] == "pending"
                    and 0 < j.get("scheduled_time", 0) <= now
                ]
            for jid in due:
                with self._lock:
                    info = self._jobs.get(jid)
                    if not info:
                        continue
                    info["scheduled_time"] = 0
                self._save(jid, scheduled_time=0)
                self.start(jid)

    def stop(self):
        """Stop the background scheduler (daemon threads die with the app)."""
        self._sched_stop.set()

    def schedule(self, jid: str, timestamp: float):
        """Mark a pending job to start automatically at `timestamp` (epoch)."""
        ts = float(timestamp)
        with self._lock:
            info = self._jobs.get(jid)
            if not info:
                return
            info["scheduled_time"] = ts
            info["status"] = "pending"
        self._save(jid, scheduled_time=ts, status="pending")

    def set_proxy(self, jid: str, proxy_url: str):
        """Set (or clear, with '') the proxy used by this job."""
        proxy = proxy_url or ""
        with self._lock:
            info = self._jobs.get(jid)
            if not info:
                return
            info["proxy"] = proxy
        self._save(jid, proxy=proxy)

    def _conn(self):
        return sqlite3.connect(self.db_path, check_same_thread=False)

    def _init_db(self):
        with self._conn() as c:
            c.executescript(SCHEMA)
            # Migrate databases created before these columns existed.
            for stmt in (
                "ALTER TABLE jobs ADD COLUMN scheduled_time REAL DEFAULT 0",
                "ALTER TABLE jobs ADD COLUMN proxy TEXT DEFAULT ''",
                "ALTER TABLE jobs ADD COLUMN quality TEXT DEFAULT 'best'",
            ):
                try:
                    c.execute(stmt)
                except sqlite3.OperationalError:
                    pass  # column already exists

    def _load_pending(self):
        with self._conn() as c:
            rows = c.execute(
                "SELECT id, url, dest, status, threads, total, done, error, "
                "scheduled_time, proxy, quality "
                "FROM jobs WHERE status IN ('pending','running','paused')"
            ).fetchall()
        for (
            jid, url, dest, status, threads, total, done, error, sched, proxy, quality
        ) in rows:
            new_status = "pending" if status == "running" else status
            quality = normalize_quality(quality)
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
                "is_audio": quality == "audio",
                "quality": quality,
                "scheduled_time": float(sched or 0),
                "proxy": proxy or "",
            }
            if new_status != status:
                self._save(jid, status=new_status)

    def _save(self, jid, **fields):
        fields["updated"] = time.time()
        cols = ", ".join(f"{k}=?" for k in fields)
        vals = list(fields.values()) + [jid]
        with self._conn() as c:
            c.execute(f"UPDATE jobs SET {cols} WHERE id=?", vals)

    def add(
        self,
        url: str,
        dest: str,
        threads: int = 8,
        is_audio: bool = False,
        proxy: str = "",
        is_thumbnail: bool = False,
        quality: str = "best",
    ) -> str:
        jid = uuid.uuid4().hex[:12]
        engine = _engine_for(url)
        # Audio-only is just another quality token, so one column drives both.
        quality = normalize_quality("audio" if is_audio else quality)
        now = time.time()
        with self._conn() as c:
            c.execute(
                "INSERT INTO jobs (id, url, dest, status, threads, total, done, "
                "error, created, updated, scheduled_time, proxy, quality) "
                "VALUES (?, ?, ?, 'pending', ?, 0, 0, NULL, ?, ?, 0, ?, ?)",
                (jid, url, dest, threads, now, now, proxy or "", quality),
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
                "is_audio": quality == "audio",
                "quality": quality,
                "is_thumbnail": bool(is_thumbnail),
                "scheduled_time": 0.0,
                "proxy": proxy or "",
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
                        "scheduled_time": j.get("scheduled_time", 0),
                        "is_audio": bool(j.get("is_audio")),
                        "is_thumbnail": bool(j.get("is_thumbnail")),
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
            media_dl = MediaDownloader(
                self.out_dir,
                progress_cb=progress,
                proxy=info.get("proxy") or None,
            )
            info["media_dl"] = media_dl

            def runner():
                try:
                    if info.get("is_thumbnail"):
                        final = media_dl.download_thumbnail(info["url"])
                    else:
                        final = media_dl.download(
                            info["url"],
                            extract_audio=bool(info.get("is_audio")),
                            quality=info.get("quality") or "best",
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
            job = DownloadJob(
                info["url"],
                info["dest"],
                info["threads"],
                proxy=info.get("proxy") or None,
            )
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
            if not info or info.get("status") != "running":
                return
            job = info.get("job")
            media_dl = info.get("media_dl")
            if job is not None:
                job.paused = True
            elif media_dl is not None:
                media_dl.paused = True
            else:
                return
            info["status"] = "paused"
        self._save(jid, status="paused")

    def resume(self, jid: str):
        """Play button: un-pause a paused job or (re)start a stopped one.

        Works for both engines: engine A freezes its worker threads, engine B
        (yt-dlp media) blocks inside its progress hook.
        """
        with self._lock:
            info = self._jobs.get(jid)
            if not info:
                return
            status = info["status"]
            if status == "running":
                return
            if status == "paused" and jid in self._workers:
                if info.get("job") is not None:
                    info["job"].paused = False
                if info.get("media_dl") is not None:
                    info["media_dl"].paused = False
                info["status"] = "running"
                self._save(jid, status="running")
                return
            if status not in ("paused", "pending", "cancelled", "failed"):
                return
            if jid in self._workers:
                # The old runner is still unwinding; requeue so start_all
                # launches it as soon as the slot frees up.
                info["status"] = "pending"
                self._save(jid, status="pending")
                return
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
