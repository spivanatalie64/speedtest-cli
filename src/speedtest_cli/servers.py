from __future__ import annotations

import contextlib
import xml.etree.ElementTree as ET

from .errors import ServerDiscoveryError
from .http import DEFAULT_TIMEOUT, fetch_json, fetch_text
from .models import Client, Server

JS_API_URL = "https://www.speedtest.net/api/js/servers"
CONFIG_URL = "https://www.speedtest.net/speedtest-config.php"


def get_servers(*, limit: int = 20, timeout: float = DEFAULT_TIMEOUT) -> list[Server]:
    url = f"{JS_API_URL}?limit={limit}&engine=js"
    payload = fetch_json(url, timeout)
    if not isinstance(payload, list):
        raise ServerDiscoveryError("unexpected server list response")
    servers = [Server.from_api(entry) for entry in payload if isinstance(entry, dict)]
    servers.sort(key=lambda s: (s.distance is None, s.distance if s.distance is not None else 0.0))
    if not servers:
        raise ServerDiscoveryError("no servers returned by speedtest.net")
    return servers


def get_client(timeout: float = 5.0) -> Client | None:
    with contextlib.suppress(Exception):
        root = ET.fromstring(fetch_text(CONFIG_URL, timeout))
        element = root.find("client")
        if element is not None:
            lat = _optional_float(element.get("lat"))
            lon = _optional_float(element.get("lon"))
            return Client(
                ip=element.get("ip"),
                isp=element.get("isp"),
                lat=lat,
                lon=lon,
            )
    return None


def _optional_float(value: str | None) -> float | None:
    try:
        return float(value) if value else None
    except ValueError:
        return None


def select(
    servers: list[Server],
    *,
    ids: list[str] | None = None,
    exclude: list[str] | None = None,
) -> list[Server]:
    result = servers
    if ids:
        wanted = set(ids)
        result = [server for server in result if server.id in wanted]
        missing = wanted - {server.id for server in result}
        if missing:
            raise ServerDiscoveryError(f"server(s) not found: {', '.join(sorted(missing))}")
    if exclude:
        banned = set(exclude)
        result = [server for server in result if server.id not in banned]
    if not result:
        raise ServerDiscoveryError("no usable servers after filtering")
    return result
