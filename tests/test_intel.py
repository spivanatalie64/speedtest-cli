from __future__ import annotations

import pytest

import speedtest_cli.intel as intel


def _rdap_payload() -> dict[str, object]:
    return {
        "handle": "NET-45-48-0-0-1",
        "name": "RRWE",
        "type": "DIRECT ALLOCATION",
        "country": "US",
        "entities": [
            {
                "roles": ["registrant"],
                "vcardArray": [
                    "vcard",
                    [
                        ["version", {}, "text", "4.0"],
                        ["fn", {}, "text", "Charter Communications Inc"],
                    ],
                ],
            }
        ],
    }


def test_parse_registry_full() -> None:
    info = intel.parse_registry(_rdap_payload())
    assert info is not None
    assert info.org == "Charter Communications Inc"
    assert info.network == "RRWE"
    assert info.handle == "NET-45-48-0-0-1"
    assert info.country == "US"
    assert info.net_type == "DIRECT ALLOCATION"


def test_parse_registry_falls_back_to_network_name() -> None:
    info = intel.parse_registry({"name": "SOME-BLOCK"})
    assert info is not None
    assert info.org == "SOME-BLOCK"


def test_parse_registry_empty_returns_none() -> None:
    assert intel.parse_registry({}) is None


def test_lookup_registry_swallows_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*args: object, **kwargs: object) -> object:
        raise OSError("network down")

    monkeypatch.setattr(intel, "fetch_json", boom)
    assert intel.lookup_registry("203.0.113.1") is None


def test_fcc_credentials_from_args_and_env(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("SPEEDTEST_FCC_USERNAME", raising=False)
    monkeypatch.delenv("SPEEDTEST_FCC_API_KEY", raising=False)
    assert intel.fcc_credentials(None, None) is None

    monkeypatch.setenv("SPEEDTEST_FCC_USERNAME", "user@example.com")
    monkeypatch.setenv("SPEEDTEST_FCC_API_KEY", "tok")
    assert intel.fcc_credentials(None, None) == ("user@example.com", "tok")
    assert intel.fcc_credentials("arg@x.com", None) == ("arg@x.com", "tok")


def test_fcc_providers_happy_path(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    def fake_fetch_json(
        url: str, timeout: float = 10.0, *, headers: dict[str, str] | None = None
    ) -> object:
        calls.append(url)
        if "listAsOfDates" in url:
            return {"data": [{"data_type": "availability", "as_of_date": "2025-12-31 00:00:00"}]}
        if "findBSLByCoordinates" in url:
            return {"data": [{"location_id": "loc1"}, {"location_id": {"location_id": "loc2"}}]}
        if "availability/loc1" in url:
            return {
                "data": [
                    {"brand_name": "Comcast", "max_advertised_download_speed": 1200},
                    {"brand_name": "CenturyLink"},
                    {"brand_name": "Comcast"},
                ]
            }
        if "availability/loc2" in url:
            raise RuntimeError("flaky location")
        raise AssertionError(f"unexpected url {url}")

    monkeypatch.setattr(intel, "fetch_json", fake_fetch_json)
    providers = intel.lookup_fcc_providers(34.1, -118.29, username="u", api_key="k")
    assert providers == ("CenturyLink", "Comcast")
    assert len(calls) == 4


def test_fcc_providers_requires_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SPEEDTEST_FCC_USERNAME", raising=False)
    monkeypatch.delenv("SPEEDTEST_FCC_API_KEY", raising=False)

    def fail(*args: object, **kwargs: object) -> object:
        raise AssertionError("must not touch network without credentials")

    monkeypatch.setattr(intel, "fetch_json", fail)
    creds = intel.fcc_credentials(None, None)
    assert creds is None


def test_fcc_providers_no_dates_returns_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(intel, "fetch_json", lambda *a, **k: {"data": [{"data_type": "mobile"}]})
    assert intel.lookup_fcc_providers(34.1, -118.29, username="u", api_key="k") == ()
