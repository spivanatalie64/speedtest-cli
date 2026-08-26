from __future__ import annotations

import pytest

from speedtest_cli.models import Server


def test_from_api_parses_string_numbers() -> None:
    server = Server.from_api(
        {
            "url": "http://example.test:8080/speedtest/upload.php",
            "lat": "47.6062",
            "lon": "-122.3321",
            "distance": 235,
            "name": "Seattle, WA",
            "country": "United States",
            "cc": "US",
            "sponsor": "Comcast",
            "id": "1782",
            "host": "example.test:8080",
            "https_functional": 1,
        }
    )
    assert server.id == "1782"
    assert server.lat == pytest.approx(47.6062)
    assert server.distance == pytest.approx(235.0)
    assert server.https_functional is True
    assert server.scheme == "http"
    assert server.hostname == "example.test"
    assert server.port == 8080
    assert server.upload_path == "/speedtest/upload.php"
    assert server.display_name == "Comcast (Seattle, WA)"


def test_from_api_defaults_and_fallbacks() -> None:
    server = Server.from_api({"id": 42, "host": "fallback.test:9090"})
    assert server.sponsor == "Unknown"
    assert server.url.endswith("/speedtest/upload.php")
    assert server.distance is None
    assert server.lat == 0.0
    assert server.port == 9090
    assert server.upload_path == "/speedtest/upload.php"


def test_origin_requires_usable_endpoint() -> None:
    server = Server(id="1", sponsor="", name="", country="", cc="", host="", url="")
    with pytest.raises(ValueError):
        _ = server.netloc
