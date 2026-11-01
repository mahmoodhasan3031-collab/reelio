import os
import shutil

import yt_dlp
from pathlib import Path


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
    def __init__(self, out_dir: str, progress_cb=None):
        self.out_dir = out_dir
        self.progress_cb = progress_cb
        self.cancelled = False
        self._last_pct = -1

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
