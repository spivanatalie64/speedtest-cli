from __future__ import annotations

import pytest

from speedtest_cli.units import format_duration, format_rate


@pytest.mark.parametrize(
    ("bytes_per_second", "expected"),
    [
        (0.0, "0.00 bits"),
        (125.0, "1.00 kbits"),
        (1_250_000.0, "10.00 Mbits"),
        (2_500_000_000.0, "20.00 Gbits"),
    ],
)
def test_format_rate_bits(bytes_per_second: float, expected: str) -> None:
    assert format_rate(bytes_per_second, bits=True) == expected


@pytest.mark.parametrize(
    ("bytes_per_second", "expected"),
    [
        (0.0, "0.00 bytes"),
        (1024.0, "1.02 kbytes"),
        (5_000_000.0, "5.00 Mbytes"),
    ],
)
def test_format_rate_bytes(bytes_per_second: float, expected: str) -> None:
    assert format_rate(bytes_per_second, bits=False) == expected


def test_format_duration() -> None:
    assert format_duration(0.4) == "400 ms"
    assert format_duration(12.34) == "12.34 s"
    assert format_duration(75.0) == "1 m 15 s"
