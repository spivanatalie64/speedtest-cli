from __future__ import annotations


def format_rate(bytes_per_second: float, *, bits: bool = True) -> str:
    value = bytes_per_second * 8 if bits else bytes_per_second
    unit = "bit" if bits else "byte"
    for prefix in ("", "k", "M", "G", "T"):
        if value < 1000 or prefix == "T":
            return f"{value:.2f} {prefix}{unit}s"
        value /= 1000
    return f"{value:.2f} T{unit}s"


def format_duration(seconds: float) -> str:
    if seconds < 1:
        return f"{seconds * 1000:.0f} ms"
    if seconds < 60:
        return f"{seconds:.2f} s"
    minutes, seconds = divmod(seconds, 60)
    return f"{minutes:.0f} m {seconds:.0f} s"
