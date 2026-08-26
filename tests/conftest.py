from __future__ import annotations

import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

_FILE_SIZES = {
    350: 24_538,
    750: 111_801,
    1000: 198_628,
    4000: 500_000,
}


class FakeSpeedtestHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/speedtest/latency.txt":
            self._respond(b"test=test\n", content_type="text/plain")
            return
        if path.startswith("/speedtest/random"):
            width_token = path.removeprefix("/speedtest/random")
            digits = ""
            for char in width_token:
                if not char.isdigit():
                    break
                digits += char
            if not digits:
                self.send_error(404)
                return
            size = _FILE_SIZES.get(int(digits), 65_536)
            self._respond(bytes(size))
            return
        self.send_error(404)

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        length = int(self.headers.get("Content-Length", 0))
        while length > 0:
            chunk = self.rfile.read(min(length, 65_536))
            if not chunk:
                break
            length -= len(chunk)
        if path.endswith("upload.php"):
            self._respond(b"size=0\n", content_type="text/html")
            return
        self.send_error(404)

    def _respond(self, body: bytes, *, content_type: str = "application/octet-stream") -> None:
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        pass


class QuietThreadingHTTPServer(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request: object, client_address: object) -> None:
        pass


@pytest.fixture()
def fake_server() -> Iterator[str]:
    server = QuietThreadingHTTPServer(("127.0.0.1", 0), FakeSpeedtestHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


@pytest.fixture()
def mini_url(fake_server: str) -> str:
    return f"{fake_server}/speedtest/upload.php"
