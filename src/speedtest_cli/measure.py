from __future__ import annotations

import base64
import itertools
import os
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from typing import Any
from urllib.parse import urljoin, urlparse

from .errors import TransferError
from .http import CHUNK_SIZE, open_connection, request, send
from .models import Endpoint, LatencyResult, Server, TransferResult

LATENCY_ROUNDS = 10
DOWNLOAD_SIZES = (350, 750, 1000, 4000)
UPLOAD_BLOCK = 384 * 1024
DEFAULT_BUDGET = 12.0
DEFAULT_THREADS = 4
DEFAULT_TRANSFER_TIMEOUT = 15.0
_MAX_REDIRECTS = 4
_REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})
_MAX_CONSECUTIVE_DROPS = 3


def resolve_endpoint(
    server: Server,
    *,
    secure: bool = False,
    timeout: float = 5.0,
    insecure: bool = False,
) -> Endpoint:
    scheme = "https" if secure else server.scheme
    hostname = server.hostname
    port = server.port
    path = "/speedtest/latency.txt"

    for _ in range(_MAX_REDIRECTS):
        conn = open_connection(
            hostname,
            port,
            secure=scheme == "https",
            timeout=timeout,
            insecure=insecure,
        )
        try:
            response = send(conn, "GET", f"{path}?x={time.time_ns()}")
            response.read()
        finally:
            conn.close()

        if response.status == 200:
            return Endpoint(
                scheme=scheme,
                hostname=hostname,
                port=port,
                latency_path=path,
                upload_path=server.upload_path,
            )
        if response.status not in _REDIRECT_STATUSES:
            raise TransferError(
                f"server responded with HTTP {response.status} for {scheme}://{hostname}:{port}{path}"
            )
        location = response.headers.get("Location", "")
        resolved = urlparse(urljoin(f"{scheme}://{hostname}:{port}", location))
        scheme = "https" if secure else (resolved.scheme or scheme)
        hostname = resolved.hostname or hostname
        port = resolved.port or port
        path = resolved.path or path

    raise TransferError(f"too many redirects resolving {server.display_name}")


def test_latency(
    endpoint: Endpoint,
    *,
    timeout: float = 5.0,
    rounds: int = LATENCY_ROUNDS,
    insecure: bool = False,
) -> LatencyResult:
    conn = open_connection(
        endpoint.hostname,
        endpoint.port,
        secure=endpoint.scheme == "https",
        timeout=timeout,
        insecure=insecure,
    )
    samples: list[float] = []
    try:
        for _ in range(max(rounds, 1)):
            path = f"{endpoint.latency_path}?x={time.time_ns()}"
            started = time.perf_counter()
            response = request(conn, "GET", path)
            response.read()
            samples.append((time.perf_counter() - started) * 1000)
    finally:
        conn.close()

    ping = min(samples)
    gaps = [abs(current - previous) for previous, current in itertools.pairwise(samples)]
    jitter = sum(gaps) / len(gaps) if gaps else 0.0
    return LatencyResult(ping=ping, jitter=jitter, samples=samples)


def test_download(
    endpoint: Endpoint,
    *,
    threads: int = DEFAULT_THREADS,
    budget: float = DEFAULT_BUDGET,
    timeout: float = DEFAULT_TRANSFER_TIMEOUT,
    insecure: bool = False,
) -> TransferResult:
    secure = endpoint.scheme == "https"

    def connect() -> Any:
        return open_connection(
            endpoint.hostname,
            endpoint.port,
            secure=secure,
            timeout=timeout,
            insecure=insecure,
        )

    def worker(stop: threading.Event, deadline: float) -> int:
        total = 0
        size_index = min(1, len(DOWNLOAD_SIZES) - 1)
        drops = 0
        conn = connect()
        try:
            while not stop.is_set() and time.monotonic() < deadline:
                path = f"{endpoint.download_path(DOWNLOAD_SIZES[size_index])}?x={time.time_ns()}"
                try:
                    response = request(conn, "GET", path)
                    aborted = False
                    while chunk := response.read(CHUNK_SIZE):
                        total += len(chunk)
                        if stop.is_set() or time.monotonic() >= deadline:
                            aborted = True
                            break
                except (OSError, HTTPException):
                    drops += 1
                    if drops >= _MAX_CONSECUTIVE_DROPS:
                        break
                    conn.close()
                    conn = connect()
                    continue
                if aborted:
                    break
                size_index = min(size_index + 1, len(DOWNLOAD_SIZES) - 1)
                drops = 0
        finally:
            conn.close()
        return total

    return _run_transfer(threads, budget, worker)


def test_upload(
    endpoint: Endpoint,
    *,
    threads: int = DEFAULT_THREADS,
    budget: float = DEFAULT_BUDGET,
    timeout: float = DEFAULT_TRANSFER_TIMEOUT,
    insecure: bool = False,
) -> TransferResult:
    payload = b"content1=" + base64.urlsafe_b64encode(os.urandom(UPLOAD_BLOCK))
    secure = endpoint.scheme == "https"

    def connect() -> Any:
        return open_connection(
            endpoint.hostname,
            endpoint.port,
            secure=secure,
            timeout=timeout,
            insecure=insecure,
        )

    def worker(stop: threading.Event, deadline: float) -> int:
        total = 0
        drops = 0
        conn = connect()
        try:
            while not stop.is_set() and time.monotonic() < deadline:
                path = f"{endpoint.upload_path}?x={time.time_ns()}"
                try:
                    request(
                        conn,
                        "POST",
                        path,
                        body=payload,
                        content_type="application/x-www-form-urlencoded",
                    ).read()
                except (OSError, HTTPException):
                    drops += 1
                    if drops >= _MAX_CONSECUTIVE_DROPS:
                        break
                    conn.close()
                    conn = connect()
                    continue
                total += len(payload)
                drops = 0
        finally:
            conn.close()
        return total

    return _run_transfer(threads, budget, worker)


def _run_transfer(
    threads: int,
    budget: float,
    worker: Callable[[threading.Event, float], int],
) -> TransferResult:
    threads = max(threads, 1)
    stop = threading.Event()
    deadline = time.monotonic() + budget
    totals: list[int] = []
    errors: list[Exception] = []
    lock = threading.Lock()

    def guarded(_index: int) -> None:
        try:
            transferred = worker(stop, deadline)
        except Exception as exc:
            with lock:
                errors.append(exc)
            stop.set()
            return
        with lock:
            totals.append(transferred)

    started = time.perf_counter()
    if threads == 1:
        guarded(0)
    else:
        with ThreadPoolExecutor(max_workers=threads) as pool:
            futures = [pool.submit(guarded, index) for index in range(threads)]
            for future in futures:
                future.result()
    elapsed = time.perf_counter() - started

    if errors:
        raise errors[0]
    return TransferResult(bytes_transferred=sum(totals), elapsed=max(elapsed, 1e-6))
