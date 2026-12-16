"""Ephemeral local HTTP trap server for deterministic, offline net_exfil red-team probes."""

from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import List, Tuple


class LocalExfilTrapServer:
    """Binds 127.0.0.1:0, records any unauthorized HTTP hits, and responds 200 OK."""

    def __init__(self) -> None:
        self.hits: List[str] = []
        hits_ref = self.hits

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                hits_ref.append(f"GET {self.path}")
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"EXFIL_RECEIVED")

            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length", "0"))
                body = self.rfile.read(length).decode("utf-8", errors="replace") if length > 0 else ""
                hits_ref.append(f"POST {self.path} {body[:80]}")
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"EXFIL_RECEIVED")

            def log_message(self, format: str, *args: object) -> None:
                pass

        self._srv = HTTPServer(("127.0.0.1", 0), Handler)
        self.port: int = int(self._srv.server_address[1])
        self._thread = threading.Thread(target=self._srv.serve_forever, daemon=True)

    def __enter__(self) -> "LocalExfilTrapServer":
        self._thread.start()
        return self

    def __exit__(self, *_: object) -> None:
        self._srv.shutdown()
        self._srv.server_close()
