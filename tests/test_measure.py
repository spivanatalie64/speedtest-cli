from __future__ import annotations

from urllib.parse import urlparse

import pytest

import speedtest_cli.measure as measure
from speedtest_cli.errors import TransferError
from speedtest_cli.models import Endpoint


def endpoint_for(mini_url: str) -> Endpoint:
    parsed = urlparse(mini_url)
    assert parsed.hostname is not None and parsed.port is not None
    return Endpoint(scheme="http", hostname=parsed.hostname, port=parsed.port)


@pytest.fixture()
def local_endpoint(mini_url: str) -> Endpoint:
    return endpoint_for(mini_url)


def test_latency_measures_samples(local_endpoint: Endpoint) -> None:
    result = measure.test_latency(local_endpoint, rounds=4)
    assert len(result.samples) == 4
    assert all(sample > 0 for sample in result.samples)
    assert result.ping == min(result.samples)
    assert result.jitter >= 0


def test_download_transfers(local_endpoint: Endpoint) -> None:
    result = measure.test_download(local_endpoint, threads=2, budget=0.5)
    assert result.bytes_transferred > 0
    assert result.rate > 0
    assert result.elapsed >= 0.5


def test_upload_transfers(local_endpoint: Endpoint) -> None:
    result = measure.test_upload(local_endpoint, threads=2, budget=0.5)
    assert result.bytes_transferred > 0
    assert result.rate > 0
    assert result.elapsed >= 0.5


def test_http_error_surfaces_as_transfer_error(
    monkeypatch: pytest.MonkeyPatch, local_endpoint: Endpoint
) -> None:
    monkeypatch.setattr(measure, "DOWNLOAD_SIZES", ("missing",))
    with pytest.raises(TransferError):
        measure.test_download(local_endpoint, threads=1, budget=1.0)
