from __future__ import annotations

from ._version import __version__
from .errors import ServerDiscoveryError, SpeedtestError, TransferError
from .models import Client, LatencyResult, Result, Server, TransferResult
from .servers import get_client, get_servers

__all__ = [
    "Client",
    "LatencyResult",
    "Result",
    "Server",
    "ServerDiscoveryError",
    "SpeedtestError",
    "TransferError",
    "TransferResult",
    "__version__",
    "get_client",
    "get_servers",
]
