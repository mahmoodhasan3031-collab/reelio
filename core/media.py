import os
import shutil
from pathlib import Path

import httpx
import yt_dlp


def get_playlist_urls(url: str) -> list:
    """Expand a YouTube playlist URL into individual video URLs.

    Uses extract_flat="in_playlist" so only the playlist skeleton is fetched
    (fast — no per-video extraction). Returns [url] unchanged for single
    videos. Raises yt_dlp.utils.DownloadError on network/format problems.
    """
    opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "extract_flat": "in_playlist",
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)

    entries = info.get("entries") or []
    urls = []
    for entry in entries:
        u = entry.get("url") or entry.get("webpage_url")
        if not u:
            continue
        if not str(u).startswith("http"):
            u = f"https://www.youtube.com/watch?v={u}"
        urls.append(u)
    return urls or [url]


def get_formats(url: str) -> dict:
    opts = {"quiet": True, "no_warnings": True, "skip_download": True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)

    formats = []
    for f in info.get("formats") or []:
        vcodec = f.get("vcodec")
        acodec = f.get("acodec")
        if vcodec == "none" and acodec == "none":
            continue
        formats.append(
            {
                "id": f.get("format_id"),
                "ext": f.get("ext"),
                "resolution": f.get("resolution"),
                "filesize": f.get("filesize"),
                "vcodec": vcodec,
                "acodec": acodec,
                "note": f.get("format_note"),
                "height": f.get("height"),
                "abr": f.get("abr"),
            }
        )

    videos = [f for f in formats if f["vcodec"] != "none"]
    audios = [f for f in formats if f["acodec"] != "none" and f["vcodec"] == "none"]
    videos.sort(key=lambda f: (f["height"] is None, -(f["height"] or 0)))
    audios.sort(key=lambda f: (f["abr"] is None, -(f["abr"] or 0)))

    return {
        "title": info.get("title"),
        "duration": info.get("duration"),
        "thumbnail": info.get("thumbnail"),
        "uploader": info.get("uploader"),
        "formats": videos + audios,
    }


class MediaDownloader:
    def __init__(self, out_dir: str, progress_cb=None, proxy: str = None):
        self.out_dir = out_dir
        self.progress_cb = progress_cb
        self.proxy = proxy
        self.cancelled = False
        self._last_pct = -1

    def download_thumbnail(self, url: str) -> str:
        """Download a YouTube video's thumbnail into the download folder.

        Returns the path of the saved .jpg file.
        """
        opts = {"quiet": True, "no_warnings": True, "skip_download": True}
        if self.proxy:
            opts["proxy"] = self.proxy
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
        thumb_url = info.get("thumbnail")
        if not thumb_url:
            raise RuntimeError("no thumbnail found for this video")
        title = info.get("title") or "thumbnail"
        safe = "".join(c for c in title if c not in '\\/:*?"<>|').strip() or "thumbnail"
        dest = Path(self.out_dir) / f"{safe}.jpg"
        dest.parent.mkdir(parents=True, exist_ok=True)
        with httpx.Client(
            follow_redirects=True, timeout=30, proxy=self.proxy
        ) as client:
            resp = client.get(thumb_url)
            resp.raise_for_status()
            dest.write_bytes(resp.content)
        return str(dest)

    def download(self, url: str, format_id: str = None, extract_audio: bool = False) -> str:
        if shutil.which("ffmpeg") is None:
            raise RuntimeError(
                "ffmpeg not found on PATH — install from https://ffmpeg.org"
            )
        self.cancelled = False
        self._last_pct = -1
        outtmpl = os.path.join(self.out_dir, "%(title)s.%(ext)s")
        ydl_opts = {
            "outtmpl": outtmpl,
            "quiet": True,
            "no_warnings": True,
            "noprogress": True,
            "progress_hooks": [self._hook],
        }
        if self.proxy:
            ydl_opts["proxy"] = self.proxy
        if format_id:
            ydl_opts["format"] = format_id
        elif extract_audio:
            # No need to pull the video stream when only the audio is kept.
            ydl_opts["format"] = "bestaudio/best"
        else:
            ydl_opts["format"] = "bestvideo*+bestaudio/best"
        if extract_audio:
            ydl_opts["postprocessors"] = [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }
            ]
        ydl = yt_dlp.YoutubeDL(ydl_opts)
        info = ydl.extract_info(url, download=True)
        if self.cancelled:
            raise RuntimeError("cancelled")
        path = ydl.prepare_filename(info)
        if extract_audio:
            path = str(Path(path).with_suffix(".mp3"))
        return path

    def cancel(self):
        self.cancelled = True

    def _hook(self, d):
        if self.cancelled:
            raise yt_dlp.utils.DownloadCancelled("cancelled")
        if d.get("status") == "downloading" and self.progress_cb:
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            done = d.get("downloaded_bytes", 0)
            pct = int(done * 100 / total) if total else 0
            if pct != self._last_pct:
                self._last_pct = pct
                self.progress_cb(done, total)
        elif d.get("status") == "finished" and self.progress_cb:
            total = d.get("total_bytes") or 0
            self.progress_cb(total, total)
