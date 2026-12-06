"""Tiny local HTTP server the Reelio browser extension talks to.

Listens on 127.0.0.1:<port> on a daemon thread.

    GET /ping                        -> "ok"
    GET /add?url=<url>[&quality=..][&kind=..] -> "queued"
    GET /status                      -> JSON snapshot of the queue

The extension is built for these endpoints; keep them small and stable.
"""

import json
import socket
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class _ExclusiveServer(ThreadingHTTPServer):
    """HTTPServer with exclusive port ownership.

    BaseHTTPRequestHandler servers set SO_REUSEADDR, which on Windows lets a
    second socket silently bind the SAME listening port — connections then
    land on either process unpredictably. Exclusive binding makes the second
    bind fail loudly instead.
    """

    allow_reuse_address = False

    def server_bind(self):
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


class LocalServer:
    def __init__(
        self,
        on_url,
        host: str = "127.0.0.1",
        port: int = 8765,
        status_provider=None,
        on_download=None,
    ):
        """on_url(url) handles plain adds; on_download(url, quality, kind) is
        used when the extension sends explicit options; status_provider()
        returns the queue snapshot for /status."""
        self.on_url = on_url
        self.on_download = on_download
        self.status_provider = status_provider
        self.host = host
        self.port = port
        self._server = None
        self._thread = None

    def start(self):
        """Bind and serve. Raises OSError if the port is taken."""
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _reply(self, code: int, text: str, content_type: str = "text/plain; charset=utf-8"):
                body = text.encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                # The extension may be loaded in Chrome or Edge; both send
                # an extension origin, so allow it explicitly.
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                parsed = urllib.parse.urlparse(self.path)
                if parsed.path == "/ping":
                    self._reply(200, "ok")
                    return
                if parsed.path == "/status":
                    payload = {"ok": True, "version": "1.0.0", "jobs": []}
                    if outer.status_provider is not None:
                        try:
                            payload["jobs"] = outer.status_provider() or []
                        except Exception as e:
                            payload["ok"] = False
                            payload["error"] = str(e)
                    self._reply(
                        200,
                        json.dumps(payload, ensure_ascii=False),
                        "application/json; charset=utf-8",
                    )
                    return
                if parsed.path == "/add":
                    query = urllib.parse.parse_qs(parsed.query)
                    url = (query.get("url") or [""])[0].strip()
                    if not url:
                        self._reply(400, "missing url")
                        return
                    quality = (query.get("quality") or [""])[0].strip()
                    kind = (query.get("kind") or [""])[0].strip()
                    try:
                        if outer.on_download is not None:
                            outer.on_download(url, quality, kind)
                        else:
                            outer.on_url(url)
                    except Exception as e:  # never leak a 500-less failure
                        self._reply(500, f"error: {e}")
                        return
                    self._reply(200, "queued")
                    return
                self._reply(404, "not found")

        self._server = _ExclusiveServer((self.host, self.port), Handler)
        self._thread = threading.Thread(
            target=self._server.serve_forever,
            name="reelio-local-server",
            daemon=True,
        )
        self._thread.start()

    def stop(self):
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
        if self._thread is not None:
            self._thread.join(timeout=2)
            self._thread = None
