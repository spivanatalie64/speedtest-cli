from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from datetime import UTC, datetime
from urllib.parse import urlparse

from . import intel
from ._version import __version__
from .errors import SpeedtestError
from .measure import (
    DEFAULT_BUDGET,
    DEFAULT_THREADS,
    resolve_endpoint,
    test_download,
    test_latency,
    test_upload,
)
from .models import Client, Result, Server, TransferResult
from .servers import get_client, get_servers, select
from .units import format_rate


def _positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{value!r} is not an integer") from None
    if number < 1:
        raise argparse.ArgumentTypeError(f"{value!r} must be >= 1")
    return number


def _positive_float(value: str) -> float:
    try:
        number = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{value!r} is not a number") from None
    if number <= 0:
        raise argparse.ArgumentTypeError(f"{value!r} must be > 0")
    return number


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="speedtest",
        description=(
            "Test internet bandwidth against speedtest.net servers. "
            "Server discovery uses HTTPS; transfers default to plain HTTP "
            "on the server's test port unless --secure is given."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "--list",
        action="store_true",
        help="list nearby servers and exit",
    )
    parser.add_argument(
        "--server",
        action="append",
        metavar="ID",
        help="prefer this server id (repeatable); nearest match wins",
    )
    parser.add_argument(
        "--exclude",
        action="append",
        metavar="ID",
        help="exclude a server id (repeatable)",
    )
    parser.add_argument(
        "--mini",
        metavar="URL",
        help="URL of a dedicated mini server, e.g. http://host:8080/speedtest/upload.php",
    )
    parser.add_argument(
        "--secure",
        action="store_true",
        help="use HTTPS for latency and transfer tests",
    )
    parser.add_argument(
        "--insecure",
        action="store_true",
        help="skip TLS certificate verification for transfers",
    )
    parser.add_argument(
        "--threads",
        type=_positive_int,
        default=DEFAULT_THREADS,
        metavar="N",
        help=f"parallel transfer streams (default: {DEFAULT_THREADS})",
    )
    parser.add_argument(
        "--budget",
        type=_positive_float,
        default=DEFAULT_BUDGET,
        metavar="SECONDS",
        help=f"time budget per direction (default: {DEFAULT_BUDGET:g})",
    )
    parser.add_argument(
        "--timeout",
        type=_positive_float,
        default=10.0,
        metavar="SECONDS",
        help="socket timeout for discovery and control requests (default: 10)",
    )
    parser.add_argument("--no-download", action="store_true", help="skip download test")
    parser.add_argument("--no-upload", action="store_true", help="skip upload test")
    parser.add_argument(
        "--fcc-username",
        metavar="EMAIL",
        help="FCC Broadband Map account for provider lookups (env: SPEEDTEST_FCC_USERNAME)",
    )
    parser.add_argument(
        "--fcc-api-key",
        metavar="TOKEN",
        help="FCC Broadband Map API token from Manage API Access (env: SPEEDTEST_FCC_API_KEY)",
    )
    parser.add_argument(
        "--bytes",
        action="store_true",
        help="display speeds in bytes/s instead of bits/s",
    )
    parser.add_argument("--simple", action="store_true", help="print minimal output")
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    return parser


def _mini_server(url: str) -> Server:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise SpeedtestError(f"invalid mini server URL: {url!r}")
    path = parsed.path or "/speedtest/upload.php"
    netloc = parsed.netloc
    return Server(
        id="0",
        sponsor="Mini server",
        name=netloc,
        country="",
        cc="",
        host=netloc,
        url=f"{parsed.scheme}://{netloc}{path}",
    )


def _resolve_server(args: argparse.Namespace) -> Server:
    if args.mini:
        return _mini_server(args.mini)
    wanted = args.server or []
    servers = get_servers(limit=max(len(wanted) * 10, 20), timeout=args.timeout)
    return select(servers, ids=wanted, exclude=args.exclude)[0]


def _run(args: argparse.Namespace) -> int:
    if args.list:
        for server in get_servers(limit=50, timeout=args.timeout):
            distance = f"{server.distance:.0f} km" if server.distance is not None else "?"
            print(f"{server.id:>7}  {distance:>8}  {server.display_name}  [{server.cc}]")
        return 0

    server = _resolve_server(args)
    endpoint = resolve_endpoint(
        server, secure=args.secure, timeout=args.timeout, insecure=args.insecure
    )

    client: Client | None = None
    if not args.mini:
        client = get_client(timeout=min(args.timeout, 5.0))
        if client is not None and client.ip:
            registry = intel.lookup_registry(client.ip, timeout=min(args.timeout, 10.0))
            if registry is not None:
                client = replace(client, registry=registry)
            creds = intel.fcc_credentials(args.fcc_username, args.fcc_api_key)
            if creds and client.lat is not None and client.lon is not None:
                providers = intel.lookup_fcc_providers(
                    client.lat,
                    client.lon,
                    username=creds[0],
                    api_key=creds[1],
                    timeout=max(args.timeout, 10.0),
                )
                client = replace(client, fcc_providers=providers)

    verbose = not args.json and not args.simple
    if verbose and client is not None:
        location = f" ({client.ip})" if client.ip else ""
        isp = client.isp or "Unknown ISP"
        print(f"Testing from {isp}{location}...")
        if client.registry is not None:
            info = client.registry
            label = f"{info.org} ({info.handle})" if info.handle else info.org
            print(f"Registry: {label}")
        if client.fcc_providers:
            print(f"FCC-registered providers here: {', '.join(client.fcc_providers)}")

    latency = test_latency(endpoint, timeout=min(args.timeout, 5.0), insecure=args.insecure)
    download = TransferResult(0, 0.0)
    upload = TransferResult(0, 0.0)

    if verbose:
        print(f"Server: {server.display_name}  [id {server.id}]")
        print(f"Ping: {latency.ping:.2f} ms   Jitter: {latency.jitter:.2f} ms")
    elif not args.json:
        print(f"Ping: {latency.ping:.2f} ms")

    if not args.no_download:
        download = test_download(
            endpoint,
            threads=args.threads,
            budget=args.budget,
            timeout=max(args.timeout, 15.0),
            insecure=args.insecure,
        )
        if not args.json:
            print(f"Download: {format_rate(download.rate, bits=not args.bytes)}")

    if not args.no_upload:
        upload = test_upload(
            endpoint,
            threads=args.threads,
            budget=args.budget,
            timeout=max(args.timeout, 15.0),
            insecure=args.insecure,
        )
        if not args.json:
            print(f"Upload: {format_rate(upload.rate, bits=not args.bytes)}")

    result = Result(
        ping=latency.ping,
        jitter=latency.jitter,
        download=download,
        upload=upload,
        server=server,
        client=client,
        endpoint=endpoint,
    )

    if args.json:
        print(json.dumps(_result_to_dict(result), sort_keys=True))

    return 0


def _result_to_dict(result: Result) -> dict[str, object]:
    server = result.server
    endpoint = result.endpoint
    client_payload: dict[str, object] | None = None
    if result.client is not None:
        registry = result.client.registry
        client_payload = {
            "ip": result.client.ip,
            "isp": result.client.isp,
            "lat": result.client.lat,
            "lon": result.client.lon,
            "registry": {
                "org": registry.org,
                "network": registry.network,
                "handle": registry.handle,
                "country": registry.country,
                "type": registry.net_type,
            }
            if registry
            else None,
            "fcc_providers": list(result.client.fcc_providers),
        }
    return {
        "type": "result",
        "timestamp": datetime.now(UTC).isoformat(timespec="seconds"),
        "ping": round(result.ping, 2),
        "jitter": round(result.jitter, 2),
        "download": round(result.download.rate * 8, 2),
        "upload": round(result.upload.rate * 8, 2),
        "bytes_received": result.download.bytes_transferred,
        "bytes_sent": result.upload.bytes_transferred,
        "server": {
            "id": server.id,
            "sponsor": server.sponsor,
            "name": server.name,
            "country": server.country,
            "host": endpoint.hostname if endpoint else server.hostname,
            "port": endpoint.port if endpoint else server.port,
            "url": f"{endpoint.base_url}{server.upload_path}" if endpoint else server.url,
        },
        "client": client_payload,
    }


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return _run(args)
    except SpeedtestError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        return 130
    except OSError as error:
        print(f"ERROR: {error.strerror or error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
