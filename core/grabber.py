"""Site Grabber — scan a webpage for downloadable file links.

Uses BeautifulSoup when available, otherwise the stdlib html.parser.
Only links whose path ends in a known media/document/archive extension
are returned.
"""

import os
import urllib.parse
from html.parser import HTMLParser

import httpx

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None

WANTED_EXTS = (
    ".mp4",
    ".mkv",
    ".mp3",
    ".zip",
    ".pdf",
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
)


class _HTMLGrabber(HTMLParser):
    """Stdlib fallback: collects href/src attributes of interest."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.found = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "a" and d.get("href"):
            self.found.append(d["href"])
        elif tag == "img" and d.get("src"):
            self.found.append(d["src"])
        elif tag == "video" and d.get("src"):
            self.found.append(d["src"])
        elif tag == "source" and d.get("src"):
            self.found.append(d["src"])


def _extract_urls(html: str) -> list:
    if BeautifulSoup is not None:
        soup = BeautifulSoup(html, "html.parser")
        raw = []
        for tag in soup.find_all(("a", "img", "video", "source")):
            value = tag.get("href") or tag.get("src")
            if value:
                raw.append(value)
        return raw
    parser = _HTMLGrabber()
    parser.feed(html)
    return parser.found


def scan_page(url: str) -> list:
    """Fetch a webpage and return its downloadable files.

    Returns a list of {"url": absolute_url, "filename": basename,
    "type": extension-without-dot}, deduplicated in page order.
    Raises httpx errors on fetch failures.
    """
    resp = httpx.get(
        url, follow_redirects=True, timeout=20, headers={"User-Agent": USER_AGENT}
    )
    resp.raise_for_status()
    base = str(resp.url)

    results = []
    seen = set()
    for raw in _extract_urls(resp.text):
        raw = (raw or "").strip()
        if not raw or raw.startswith(("#", "javascript:", "data:", "mailto:")):
            continue
        absolute = urllib.parse.urljoin(base, raw)
        parsed = urllib.parse.urlparse(absolute)
        if parsed.scheme not in ("http", "https"):
            continue
        ext = os.path.splitext(parsed.path)[1].lower()
        if ext not in WANTED_EXTS:
            continue
        if absolute in seen:
            continue
        seen.add(absolute)
        filename = urllib.parse.unquote(os.path.basename(parsed.path)) or "download" + ext
        results.append(
            {"url": absolute, "filename": filename, "type": ext.lstrip(".")}
        )
    return results
