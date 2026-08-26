from __future__ import annotations

from dataclasses import replace

import pytest

import speedtest_cli.measure as measure
from speedtest_cli.errors import TransferError
from speedtest_cli.servers import get_client, get_servers

pytestmark = pytest.mark.network


def test_live_server_discovery() -> None:
    servers = get_servers(limit=5)
    assert len(servers) >= 1
    distances = [server.distance for server in servers if server.distance is not None]
    assert distances == sorted(distances)


def test_live_endpoint_resolution_follows_redirects() -> None:
    servers = get_servers(limit=1)
    endpoint = measure.resolve_endpoint(servers[0])
    assert endpoint.scheme in {"http", "https"}
    result = measure.test_latency(endpoint, rounds=3)
    assert result.ping > 0


def test_live_unreachable_server_raises() -> None:
    server = get_servers(limit=1)[0]
    unreachable = replace(
        server,
        host=f"{server.hostname}:1",
        url=f"http://{server.hostname}:1{server.upload_path}",
    )
    with pytest.raises((TransferError, OSError)):
        measure.resolve_endpoint(unreachable, timeout=2)


def test_live_client_info_is_best_effort() -> None:
    client = get_client()
    assert client is None or client.ip is None or isinstance(client.ip, str)


def test_live_full_cycle_reports_speeds() -> None:
    servers = get_servers(limit=3)
    endpoint = measure.resolve_endpoint(servers[0])
    latency = measure.test_latency(endpoint, rounds=3)
    download = measure.test_download(endpoint, threads=4, budget=3.0)
    upload = measure.test_upload(endpoint, threads=4, budget=3.0)
    assert latency.ping > 0
    assert download.rate > 0
    assert upload.rate > 0
