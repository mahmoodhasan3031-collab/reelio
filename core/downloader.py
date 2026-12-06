import json
import threading
import time
from pathlib import Path

import httpx

MAX_RETRIES = 5
RECONNECT_DELAY = 5.0


class DownloadJob:
    def __init__(self, url: str, dest: str, threads: int = 8, proxy: str = None):
        self.url = url
        self.dest = Path(dest)
        self.threads = threads
        self.proxy = proxy
        self.part = self.dest.with_suffix(self.dest.suffix + ".part")
        self.state_path = self.part.with_suffix(self.part.suffix + ".state.json")
        self.paused = False
        self.stopped = False
        self._info = None

    def _load_state(self):
        if self.state_path.exists():
            self._info = json.loads(self.state_path.read_text())

    def _save_state(self):
        self.state_path.write_text(json.dumps(self._info))

    def probe(self):
        with httpx.Client(
            follow_redirects=True, timeout=30, proxy=self.proxy
        ) as c:
            resp = self._open(c, "HEAD", self.url)
            if resp is None:
                return
            try:
                resp.raise_for_status()
                size = int(resp.headers.get("content-length", 0))
                accept = resp.headers.get("accept-ranges", "none")
            finally:
                resp.close()
            self._info = {
                "size": size,
                "ranges": accept.lower() == "bytes",
                "chunks": [],
            }
            if size and self._info["ranges"]:
                chunk = size // self.threads
                self._info["chunks"] = [
                    [
                        i * chunk,
                        (i + 1) * chunk - 1 if i < self.threads - 1 else size - 1,
                    ]
                    for i in range(self.threads)
                ]
            self._save_state()

    def download(self, progress=None):
        if self._info is None:
            self._load_state()
        if self._info is None:
            self.probe()

        if not self._info["ranges"]:
            self._single(progress)
        else:
            self._multi(progress)

        if self.part.exists() and self.dest.exists():
            self.dest.unlink()
        self.part.rename(self.dest)
        if self.state_path.exists():
            self.state_path.unlink()
        return str(self.dest)

    def _open(self, client, method, url, headers=None):
        """Open a streaming response with auto-reconnect on network errors.

        Retries up to MAX_RETRIES times (sleeping RECONNECT_DELAY between
        attempts), then raises the last error. Returns None if the download
        was stopped while reconnecting.
        """
        last_error = None
        for _ in range(MAX_RETRIES):
            if self.stopped:
                return None
            try:
                request = client.build_request(method, url, headers=headers or {})
                return client.send(request, stream=True)
            except (httpx.RequestError, httpx.TimeoutException) as e:
                last_error = e
                print("Reconnecting...", flush=True)
                time.sleep(RECONNECT_DELAY)
        raise last_error

    def _single(self, progress):
        with httpx.Client(
            follow_redirects=True, timeout=None, proxy=self.proxy
        ) as c:
            resp = self._open(c, "GET", self.url)
            if resp is None:
                return
            try:
                resp.raise_for_status()
                total = int(resp.headers.get("content-length", 0))
                done = 0
                with open(self.part, "wb") as f:
                    for chunk in resp.iter_bytes(65536):
                        if self.stopped:
                            return
                        while self.paused:
                            time.sleep(0.05)
                        f.write(chunk)
                        done += len(chunk)
                        if progress and total:
                            progress(done, total)
            finally:
                resp.close()

    def _multi(self, progress):
        size = self._info["size"]
        done_bytes = [0] * self.threads
        lock = threading.Lock()

        def worker(i):
            start, end = self._info["chunks"][i]
            headers = {"Range": f"bytes={start}-{end}"}
            with httpx.Client(
                follow_redirects=True, timeout=None, proxy=self.proxy
            ) as c:
                resp = self._open(c, "GET", self.url, headers=headers)
                if resp is None:
                    return
                try:
                    resp.raise_for_status()
                    with open(self.part, "r+b") as f:
                        f.seek(start)
                        for chunk in resp.iter_bytes(65536):
                            if self.stopped:
                                return
                            while self.paused:
                                time.sleep(0.05)
                            f.write(chunk)
                            with lock:
                                done_bytes[i] += len(chunk)
                                if progress:
                                    progress(sum(done_bytes), size)
                finally:
                    resp.close()

        self.part.parent.mkdir(parents=True, exist_ok=True)
        with open(self.part, "wb") as f:
            f.truncate(size)

        threads = [
            threading.Thread(target=worker, args=(i,)) for i in range(self.threads)
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join()


if __name__ == "__main__":
    import sys

    url = sys.argv[1] if len(sys.argv) > 1 else "https://speed.hetzner.de/100MB.bin"
    out = sys.argv[2] if len(sys.argv) > 2 else "test.bin"

    last = [0]

    def on_progress(done, total):
        pct = int(done * 100 / total) if total else 0
        if pct != last[0]:
            last[0] = pct
            print(f"\r{pct}%  {done}/{total}", end="", flush=True)

    print(f"Reelio — downloading {url}")
    job = DownloadJob(url, out, threads=8)
    job.download(progress=on_progress)
    print("\nDone.")