"""Check GitHub Releases for a newer Reelio build and fetch its installer.

Everything here is defensive by design: an offline machine, a blocked or
rate-limited API, or a release without an .exe asset must never disturb app
startup, so the lookup returns ``None`` instead of raising.
"""

import re
import subprocess
import tempfile
from pathlib import Path

import httpx

CURRENT_VERSION = "1.0.0"
REPO = "mahmoodhasan3031-collab/reelio"
RELEASES_API = f"https://api.github.com/repos/{REPO}/releases/latest"
USER_AGENT = "Reelio-Updater"
TIMEOUT = 8.0
CHUNK = 65536


def version_tuple(tag: str) -> tuple:
    """"v1.2.3-beta" -> (1, 2, 3); unparsable tags sort as (0,)."""
    core = str(tag or "").strip().lstrip("vV").split("-")[0]
    parts = [int(n) for n in re.findall(r"\d+", core)[:4]]
    return tuple(parts) or (0,)


def is_newer(candidate: str, current: str = CURRENT_VERSION) -> bool:
    return version_tuple(candidate) > version_tuple(current)


def _installer_url(assets) -> str:
    """First .exe asset's download URL, or "" when the release has none."""
    for asset in assets or []:
        name = str(asset.get("name") or "").lower()
        url = str(asset.get("browser_download_url") or "")
        if name.endswith(".exe") and url:
            return url
    return ""


def check_for_updates(current: str = CURRENT_VERSION) -> dict | None:
    """Return {"version", "url", "notes", "published"} for a newer release.

    ``None`` means either "already up to date" or "could not check" — the
    caller must not distinguish, so startup stays silent when offline.
    """
    try:
        resp = httpx.get(
            RELEASES_API,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/vnd.github+json",
            },
            timeout=TIMEOUT,
            follow_redirects=True,
        )
        if resp.status_code != 200:
            return None
        data = resp.json()
    except Exception:
        return None

    if not isinstance(data, dict):
        return None
    tag = str(data.get("tag_name") or "").strip()
    if not tag or not is_newer(tag, current):
        return None
    url = _installer_url(data.get("assets"))
    if not url:
        return None
    return {
        "version": tag,
        "url": url,
        "notes": str(data.get("body") or "").strip(),
        "published": str(data.get("published_at") or ""),
    }


def download_update(url: str, progress=None) -> str:
    """Stream the installer into a temp folder and return the saved path.

    ``progress(done_bytes, total_bytes)`` is called per chunk from the
    downloading thread; ``total_bytes`` may be 0 when no length is sent.
    """
    name = url.split("?")[0].rstrip("/").split("/")[-1] or "Reelio_Setup.exe"
    folder = Path(tempfile.gettempdir()) / "ReelioUpdate"
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / name
    partial = dest.with_suffix(dest.suffix + ".part")

    with httpx.Client(
        headers={"User-Agent": USER_AGENT},
        timeout=30.0,
        follow_redirects=True,
    ) as client:
        with client.stream("GET", url) as resp:
            resp.raise_for_status()
            total = int(resp.headers.get("content-length") or 0)
            done = 0
            with open(partial, "wb") as fh:
                for chunk in resp.iter_bytes(CHUNK):
                    fh.write(chunk)
                    done += len(chunk)
                    if progress is not None:
                        progress(done, total)

    partial.replace(dest)
    return str(dest)


def launch_installer(path: str) -> bool:
    """Start the downloaded setup detached so it can replace this exe."""
    try:
        subprocess.Popen([str(path), "/SILENT"], close_fds=True)
        return True
    except Exception:
        return False
