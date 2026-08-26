# speedtest-cli

Command line interface for testing internet bandwidth using [speedtest.net](https://www.speedtest.net).

This is a from-scratch, modernized implementation. The original
[sivel/speedtest-cli](https://github.com/sivel/speedtest-cli) has been
unmaintained since 2020 and broke in 2024 when Ookla deprecated its legacy
server-list endpoints (`speedtest-servers*.php` now answer `403/429`). This
rewrite targets the current JSON discovery API, drops all Python 2 legacy,
and ships zero runtime dependencies.

## Features

- **Working server discovery** via `https://www.speedtest.net/api/js/servers`
- HTTPS-first control plane; optional `--secure` transfers
- Parallel, time-budgeted download/upload measurement with keep-alive connections
- Proxy-aware discovery (honors `http_proxy` / `https_proxy`)
- Human, `--simple`, and `--json` output modes
- Pure Python 3.12+ standard library — no dependencies

## Install

From this checkout:

```sh
pipx install .
```

On Arch Linux:

```sh
makepkg -si
```

## Usage

```console
$ speedtest
Testing from Example ISP (203.0.113.7)...
Server: Comcast (Spokane, WA)  [id 10166]
Ping: 12.34 ms   Jitter: 0.56 ms
Download: 412.36 Mbits
Upload: 87.11 Mbits
```

Common options:

| Flag | Purpose |
| --- | --- |
| `--list` | List nearby servers and exit |
| `--server ID` | Prefer a specific server id (repeatable) |
| `--exclude ID` | Exclude a server id (repeatable) |
| `--mini URL` | Test against a dedicated mini server URL |
| `--secure` | Use HTTPS for latency and transfer tests |
| `--insecure` | Skip TLS certificate verification |
| `--threads N` | Parallel transfer streams (default: 4) |
| `--budget SECONDS` | Time budget per direction (default: 12) |
| `--no-download` / `--no-upload` | Skip one direction |
| `--bytes` | Display bytes/s instead of bits/s |
| `--simple` | Minimal output |
| `--json` | Machine-readable JSON result |
| `--fcc-username` / `--fcc-api-key` | FCC Broadband Map credentials for provider lookups |

## Client identity sources

The client line is assembled from three independent live databases:

1. **Ookla legacy config** — IP and marketing ISP label (`Spectrum`, …).
   Best-effort; omitted when the endpoint refuses.
2. **RIR registry (RDAP)** — always-on lookup of your IP against the
   authoritative address registry (`rdap.org` bootstrap). This is where the
   legal network owner lives: an Ookla label of "Spectrum" resolves to
   `Charter Communications Inc (NET-45-48-13-...)` at the registry layer.
3. **FCC National Broadband Map** — opt-in list of broadband providers
   registered at your geolocation. Requires a free FCC account token:
   sign up at <https://broadbandmap.fcc.gov>, open *Manage API Access*, then
   pass `--fcc-username` / `--fcc-api-key` or export
   `SPEEDTEST_FCC_USERNAME` / `SPEEDTEST_FCC_API_KEY`.

Note: `api.data.gov` is DOE/NREL's gateway and hosts no IP→ISP dataset;
the registry system above is the canonical government-adjacent source.

JSON mode always reports speeds in bits per second:

```json
{
  "type": "result",
  "timestamp": "2026-08-25T19:45:00+00:00",
  "ping": 12.34,
  "jitter": 0.56,
  "download": 412360000.0,
  "upload": 87110000.0,
  "bytes_received": 618540000,
  "bytes_sent": 130665000,
  "server": {"id": "10166", "...": "..."},
  "client": {"ip": "203.0.113.7", "isp": "Example ISP"}
}
```

## Protocol notes

- Server discovery uses the JSON API that powers speedtest.net's web client;
  distance sorting comes straight from the API.
- Many current Ookla servers answer plain HTTP with `307` redirects to a
  canonical TLS host (`*.prod.hosts.ooklaserver.net`). The client resolves
  these once per run and pins every stream to the resolved origin, so mixed
  HTTP/HTTPS fleets work transparently.
- Latency measures HTTP round-trips to `/speedtest/latency.txt` (minimum of N
  samples); jitter is the mean absolute delta between consecutive samples.
  Like upstream, this is a *relative* metric for picking a server, not an ICMP
  replacement.
- Downloads escalate through the classic `random350x350.jpg` …
  `random4000x4000.jpg` ladder across parallel workers until the time budget
  expires; uploads POST randomized form payloads to `upload.php`. Workers
  transparently reconnect on transport drops (max 3 in a row) instead of
  failing the whole run.
- Client IP/ISP metadata is fetched best-effort from the legacy config
  endpoint and silently omitted when unavailable.

## Development

Requires Python 3.12+.

```sh
python -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'
ruff format && ruff check && mypy && pytest          # offline suite
pytest -m network                                    # opt-in live tests
python -m build                                       # wheel + sdist
```

## License

Code is Apache-2.0; packaging metadata is 0BSD. See `REUSE.toml`,
`LICENSE`, and `LICENSES/`.
