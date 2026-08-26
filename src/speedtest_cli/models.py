from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

from .intel import RegistryInfo


@dataclass(frozen=True, slots=True)
class Server:
    id: str
    sponsor: str
    name: str
    country: str
    cc: str
    host: str
    url: str
    lat: float = 0.0
    lon: float = 0.0
    distance: float | None = None
    https_functional: bool = False

    @classmethod
    def from_api(cls, payload: dict[str, Any]) -> Server:
        host = str(payload.get("host") or "")

        url = str(payload.get("url") or "")
        if not url and ":" in host:
            url = f"http://{host}/speedtest/upload.php"

        distance = _optional_float(payload.get("distance"))
        return cls(
            id=str(payload.get("id", "")),
            sponsor=str(payload.get("sponsor", "Unknown")),
            name=str(payload.get("name", "")),
            country=str(payload.get("country", "")),
            cc=str(payload.get("cc", "")),
            host=host,
            url=url,
            lat=_float(payload.get("lat")),
            lon=_float(payload.get("lon")),
            distance=distance,
            https_functional=bool(payload.get("https_functional", 0)),
        )

    @property
    def scheme(self) -> str:
        scheme, _, _ = self._origin
        return scheme

    @property
    def netloc(self) -> str:
        _, netloc, _ = self._origin
        return netloc

    @property
    def hostname(self) -> str:
        return self.netloc.rsplit(":", 1)[0]

    @property
    def port(self) -> int:
        parts = self.netloc.rsplit(":", 1)
        if len(parts) == 2 and parts[1].isdigit():
            return int(parts[1])
        return 443 if self.scheme == "https" else 80

    @property
    def upload_path(self) -> str:
        _, _, path = self._origin
        return path or "/speedtest/upload.php"

    @property
    def latency_path(self) -> str:
        return "/speedtest/latency.txt"

    def download_path(self, size: int) -> str:
        return f"/speedtest/random{size}x{size}.jpg"

    @property
    def _origin(self) -> tuple[str, str, str]:
        parsed = urlparse(self.url)
        if parsed.scheme in {"http", "https"} and parsed.netloc:
            return parsed.scheme, parsed.netloc, parsed.path
        if ":" in self.host:
            return "http", self.host, "/speedtest/upload.php"
        raise ValueError(f"server {self.id!r} has no usable endpoint")

    @property
    def display_name(self) -> str:
        location = self.name or self.country
        if self.sponsor and location:
            return f"{self.sponsor} ({location})"
        return self.sponsor or location or self.hostname


def _float(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _optional_float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


@dataclass(frozen=True, slots=True)
class Client:
    ip: str | None = None
    isp: str | None = None
    lat: float | None = None
    lon: float | None = None
    registry: RegistryInfo | None = None
    fcc_providers: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Endpoint:
    scheme: str
    hostname: str
    port: int
    latency_path: str = "/speedtest/latency.txt"
    upload_path: str = "/speedtest/upload.php"

    @property
    def netloc(self) -> str:
        default = 443 if self.scheme == "https" else 80
        if self.port == default:
            return self.hostname
        return f"{self.hostname}:{self.port}"

    @property
    def base_url(self) -> str:
        return f"{self.scheme}://{self.netloc}"

    def download_path(self, size: int) -> str:
        parent = self.latency_path.rsplit("/", 1)[0]
        return f"{parent}/random{size}x{size}.jpg"


@dataclass(slots=True)
class LatencyResult:
    ping: float
    jitter: float
    samples: list[float]


@dataclass(slots=True)
class TransferResult:
    bytes_transferred: int
    elapsed: float

    @property
    def rate(self) -> float:
        if self.elapsed <= 0:
            return 0.0
        return self.bytes_transferred / self.elapsed


@dataclass(slots=True)
class Result:
    ping: float
    jitter: float
    download: TransferResult
    upload: TransferResult
    server: Server
    client: Client | None
    endpoint: Endpoint | None = None
