from __future__ import annotations


class SpeedtestError(Exception):
    pass


class ServerDiscoveryError(SpeedtestError):
    pass


class TransferError(SpeedtestError):
    pass
