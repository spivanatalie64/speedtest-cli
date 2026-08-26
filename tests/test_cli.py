from __future__ import annotations

import json
from urllib.parse import urlparse

import pytest

from speedtest_cli import __version__
from speedtest_cli.cli import main


def test_version_flag(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_list_prints_servers(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import speedtest_cli.cli as cli

    def fake_get_servers(**kwargs: object) -> list[object]:
        from speedtest_cli.models import Server

        return [
            Server(
                id="10166",
                sponsor="CenturyLink",
                name="Spokane, WA",
                country="United States",
                cc="US",
                host="spokane.test:8080",
                url="http://spokane.test:8080/speedtest/upload.php",
                distance=7.4,
            )
        ]

    monkeypatch.setattr(cli, "get_servers", fake_get_servers)
    assert main(["--list"]) == 0
    out = capsys.readouterr().out
    assert "10166" in out
    assert "CenturyLink" in out
    assert "7 km" in out


def test_json_run_against_mini_server(mini_url: str, capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(["--json", "--mini", mini_url, "--budget", "0.3", "--threads", "2"])
    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)

    assert payload["type"] == "result"
    assert payload["ping"] > 0
    assert payload["download"] > 0
    assert payload["upload"] > 0
    assert payload["bytes_received"] > 0
    assert payload["bytes_sent"] > 0
    assert payload["server"]["port"] == int(urlparse(mini_url).port)
    assert payload["client"] is None


def test_simple_run(mini_url: str, capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(["--simple", "--mini", mini_url, "--budget", "0.2", "--threads", "2"])
    assert exit_code == 0
    out = capsys.readouterr().out
    assert out.startswith("Ping:")
    assert "Download:" in out
    assert "Upload:" in out


def test_unreachable_mini_server_reports_error(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(["--mini", "http://127.0.0.1:9/speedtest/upload.php", "--timeout", "1"])
    assert exit_code == 1
    captured = capsys.readouterr()
    assert "ERROR" in captured.err


def test_invalid_mini_url_reports_error(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--mini", "not-a-url"]) == 1
    assert "invalid mini server URL" in capsys.readouterr().err
