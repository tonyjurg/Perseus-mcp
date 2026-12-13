"""Check how probe_endpoints classifies upstream outcomes, without network use."""

import asyncio
import json
from time import monotonic

import pytest

from perseus_mcp import http, server
from perseus_mcp.upstream import UpstreamFailure


def _run(**kwargs):
    return json.loads(asyncio.run(server.probe_endpoints(**kwargs)))


def test_all_endpoints_ok(monkeypatch):
    async def fake_get(url, **kwargs):
        return "unused"

    monkeypatch.setattr(http, "_get", fake_get)
    report = _run()
    assert report["all_ok"] is True
    assert [item["endpoint"] for item in report["endpoints"]] == [
        "perseus_cts",
        "scaife_library",
        "scaife_passage",
        "scaife_search",
    ]
    assert all(item["reachable"] and item["ok"] for item in report["endpoints"])


@pytest.mark.parametrize(
    ("code", "status", "reachable"),
    [
        ("UPSTREAM_CHALLENGE", 200, True),
        ("UPSTREAM_HTTP_ERROR", 503, True),
        ("UPSTREAM_CONNECTION_ERROR", None, False),
    ],
)
def test_failures_are_reported_per_endpoint(monkeypatch, code, status, reachable):
    async def fake_get(url, **kwargs):
        if "hopper" in url:
            raise UpstreamFailure(code, "safe message", status)
        return "unused"

    monkeypatch.setattr(http, "_get", fake_get)
    report = _run()
    first, *others = report["endpoints"]
    assert report["all_ok"] is False
    assert (first["ok"], first["reachable"]) == (False, reachable)
    assert (first["error"], first["upstream_http_status"]) == (code, status)
    assert all(item["ok"] for item in others)


def test_slow_endpoint_times_out(monkeypatch):
    async def fake_get(url, **kwargs):
        await asyncio.sleep(30)

    monkeypatch.setattr(http, "_get", fake_get)
    report = _run(timeout_seconds=1)
    assert {item["error"] for item in report["endpoints"]} == {"UPSTREAM_TIMEOUT"}
    assert not any(item["reachable"] for item in report["endpoints"])


def test_cooldown_sends_no_request(monkeypatch):
    requested = []

    async def fake_get(url, **kwargs):
        requested.append(url)
        return "unused"

    monkeypatch.setattr(http, "_get", fake_get)
    http._UPSTREAM_COOLDOWNS[("https", "scaife.perseus.org", None)] = (
        429,
        monotonic() + 60,
    )
    report = _run()
    assert len(requested) == 1
    for item in report["endpoints"][1:]:
        assert item["error"] == "COOLDOWN_ACTIVE"
        assert item["reachable"] is None
        assert item["retry_after_seconds"] > 0


@pytest.mark.parametrize("value", [0, 61, float("nan"), float("inf")])
def test_invalid_timeout_is_rejected(value):
    with pytest.raises(ValueError, match="timeout_seconds"):
        asyncio.run(server.probe_endpoints(timeout_seconds=value))
