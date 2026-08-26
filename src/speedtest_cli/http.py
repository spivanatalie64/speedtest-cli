from __future__ import annotations

import json
import ssl
import urllib.request
from http.client import HTTPConnection, HTTPResponse, HTTPSConnection
from typing import Any

from ._version import __version__
from .errors import TransferError

USER_AGENT = f"speedtest-cli/{__version__}"
DEFAULT_TIMEOUT = 10.0
CHUNK_SIZE = 65536


def _urlopen(url: str, timeout: float, headers: dict[str, str] | None = None) -> Any:
    base_headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json, text/xml, */*",
        "Cache-Control": "no-cache",
    }
    if headers:
        base_headers.update(headers)
    request_obj = urllib.request.Request(url, headers=base_headers)
    return urllib.request.urlopen(request_obj, timeout=timeout)


def fetch_json(
    url: str,
    timeout: float = DEFAULT_TIMEOUT,
    *,
    headers: dict[str, str] | None = None,
) -> Any:
    with _urlopen(url, timeout, headers) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_text(url: str, timeout: float = DEFAULT_TIMEOUT) -> str:
    with _urlopen(url, timeout) as response:
        return str(response.read().decode("utf-8", errors="replace"))


def _ssl_context(*, secure: bool, insecure: bool) -> ssl.SSLContext | None:
    if not secure:
        return None
    context = ssl.create_default_context()
    if insecure:
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
    return context


def open_connection(
    host: str,
    port: int,
    *,
    secure: bool = False,
    timeout: float = DEFAULT_TIMEOUT,
    insecure: bool = False,
) -> HTTPConnection | HTTPSConnection:
    context = _ssl_context(secure=secure, insecure=insecure)
    if secure:
        return HTTPSConnection(host, port, timeout=timeout, context=context)
    return HTTPConnection(host, port, timeout=timeout)


def send(
    conn: HTTPConnection | HTTPSConnection,
    method: str,
    path: str,
    *,
    body: bytes | None = None,
    content_type: str | None = None,
) -> HTTPResponse:
    headers = {"User-Agent": USER_AGENT, "Cache-Control": "no-cache"}
    if content_type is not None:
        headers["Content-Type"] = content_type
    conn.request(method, path, body=body, headers=headers)
    return conn.getresponse()


def request(
    conn: HTTPConnection | HTTPSConnection,
    method: str,
    path: str,
    *,
    body: bytes | None = None,
    content_type: str | None = None,
) -> HTTPResponse:
    response = send(conn, method, path, body=body, content_type=content_type)
    if response.status != 200:
        response.read()
        raise TransferError(f"server responded with HTTP {response.status} for {path}")
    return response
