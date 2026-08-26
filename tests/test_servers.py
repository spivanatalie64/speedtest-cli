from __future__ import annotations

import pytest

from speedtest_cli.errors import ServerDiscoveryError
from speedtest_cli.models import Server
from speedtest_cli.servers import select


def make_server(server_id: str, distance: float | None) -> Server:
    return Server(
        id=server_id,
        sponsor="ISP",
        name="City",
        country="Country",
        cc="CC",
        host=f"{server_id}.test:8080",
        url=f"http://{server_id}.test:8080/speedtest/upload.php",
        distance=distance,
    )


def test_select_by_ids() -> None:
    servers = [make_server("1", 5.0), make_server("2", 10.0), make_server("3", 15.0)]
    result = select(servers, ids=["3", "1"])
    assert [server.id for server in result] == ["1", "3"]


def test_select_missing_id_raises() -> None:
    servers = [make_server("1", 5.0)]
    with pytest.raises(ServerDiscoveryError, match="not found: 9"):
        select(servers, ids=["9"])


def test_select_excludes() -> None:
    servers = [make_server("1", 5.0), make_server("2", 10.0)]
    result = select(servers, exclude=["1"])
    assert [server.id for server in result] == ["2"]


def test_select_empty_result_raises() -> None:
    servers = [make_server("1", 5.0)]
    with pytest.raises(ServerDiscoveryError, match="no usable servers"):
        select(servers, exclude=["1"])
