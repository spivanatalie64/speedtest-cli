from __future__ import annotations

import contextlib
import os
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode

from ._version import __version__
from .http import DEFAULT_TIMEOUT, fetch_json

RDAP_URL = "https://rdap.org/ip"
FCC_BASE = "https://broadbandmap.fcc.gov/api/public/map"


@dataclass(frozen=True, slots=True)
class RegistryInfo:
    org: str
    network: str
    handle: str
    country: str | None = None
    net_type: str | None = None


def lookup_registry(ip: str, timeout: float = DEFAULT_TIMEOUT) -> RegistryInfo | None:
    with contextlib.suppress(Exception):
        payload = fetch_json(f"{RDAP_URL}/{ip}", timeout)
        if isinstance(payload, dict):
            return parse_registry(payload)
    return None


def parse_registry(payload: dict[str, Any]) -> RegistryInfo | None:
    org = ""
    for entity in payload.get("entities") or []:
        roles = entity.get("roles") or []
        if "registrant" not in roles and "administrative" not in roles:
            continue
        for item in (entity.get("vcardArray") or [None, []])[1]:
            if item[0] == "fn" and item[3]:
                org = str(item[3])
                break
        if org:
            break

    network = str(payload.get("name") or "")
    handle = str(payload.get("handle") or "")
    if not org:
        org = network
    if not org and not handle:
        return None

    country = payload.get("country")
    net_type = payload.get("type")
    return RegistryInfo(
        org=org,
        network=network,
        handle=handle,
        country=str(country) if country else None,
        net_type=str(net_type) if net_type else None,
    )


def fcc_credentials(username: str | None, api_key: str | None) -> tuple[str, str] | None:
    user = username or os.environ.get("SPEEDTEST_FCC_USERNAME")
    key = api_key or os.environ.get("SPEEDTEST_FCC_API_KEY")
    if user and key:
        return user, key
    return None


def lookup_fcc_providers(
    lat: float,
    lon: float,
    *,
    username: str,
    api_key: str,
    timeout: float = DEFAULT_TIMEOUT,
) -> tuple[str, ...]:
    headers = {
        "username": username,
        "hash_value": api_key,
        "User-Agent": f"speedtest-cli/{__version__}",
        "Accept": "application/json",
    }
    dates_payload = fetch_json(f"{FCC_BASE}/listAsOfDates", timeout, headers=headers)
    as_of = _first_availability_date(dates_payload)
    if as_of is None:
        return ()

    query = urlencode({"latitude": lat, "longitude": lon, "asof": as_of})
    bsl_payload = fetch_json(f"{FCC_BASE}/findBSLByCoordinates?{query}", timeout, headers=headers)
    location_ids = _extract_location_ids(bsl_payload)
    if not location_ids:
        return ()

    providers: set[str] = set()
    for location_id in location_ids[:5]:
        with contextlib.suppress(Exception):
            avail = fetch_json(
                f"{FCC_BASE}/availability/{location_id}?asof={as_of}",
                timeout,
                headers=headers,
            )
            for entry in _payload_entries(avail):
                brand = str(entry.get("brand_name") or "").strip()
                if brand:
                    providers.add(brand)
    return tuple(sorted(providers))


def _first_availability_date(payload: Any) -> str | None:
    for entry in _payload_entries(payload):
        if entry.get("data_type") == "availability":
            raw = str(entry.get("as_of_date") or "")
            if len(raw) >= 10:
                return raw[:10]
    return None


def _extract_location_ids(payload: Any) -> list[str]:
    ids = []
    for entry in _payload_entries(payload):
        value = entry.get("location_id")
        if isinstance(value, dict):
            value = value.get("location_id") or value.get("frn_id")
        if value:
            ids.append(str(value))
    return ids


def _payload_entries(payload: Any) -> list[dict[str, Any]]:
    data = payload.get("data", payload) if isinstance(payload, dict) else payload
    if isinstance(data, dict):
        data = data.get("data", [])
    if not isinstance(data, list):
        return []
    return [entry for entry in data if isinstance(entry, dict)]
