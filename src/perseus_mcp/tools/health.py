"""Probe Perseus and Scaife endpoint reachability as an MCP tool."""

from __future__ import annotations

import asyncio
import json
import math
from datetime import UTC, datetime
from functools import partial
from time import monotonic
from typing import Any

import httpx

from .. import _app
from .. import cts as _cts
from .. import http as _http
from .. import scaife as _scaife
from .. import upstream as _upstream

__all__ = ["probe_endpoints"]


_PROBE_WORK = "urn:cts:greekLit:tlg0012.tlg001"
_PROBE_CTS_PASSAGE = f"{_PROBE_WORK}.perseus-grc1:1.1"
_PROBE_SCAIFE_TEXT = f"{_PROBE_WORK}.perseus-grc2"
_PROBE_SCAIFE_PASSAGE = f"{_PROBE_SCAIFE_TEXT}:1.1"
_MAX_PROBE_TIMEOUT_SECONDS = 60.0


def _probe_requests() -> dict[str, tuple]:
    """Return a small request (URL, parameters, validator) for each endpoint."""
    return {
        "perseus_cts": (
            _cts.CTS_BASE,
            {"request": "GetPassage", "urn": _PROBE_CTS_PASSAGE},
            partial(_upstream.validate_cts, request="GetPassage"),
        ),
        "scaife_library": (
            _scaife._scaife_library_url(_PROBE_SCAIFE_TEXT),
            None,
            _upstream.validate_metadata,
        ),
        "scaife_passage": (
            _scaife._scaife_passage_text_url(_PROBE_SCAIFE_PASSAGE),
            None,
            _upstream.validate_text,
        ),
        "scaife_search": (
            _scaife.SCAIFE_SEARCH,
            {
                "q": "μῆνιν",
                "kind": "form",
                "type": "reader",
                "passage": _PROBE_SCAIFE_PASSAGE,
                "size": 1,
                "fields": "highlights",
            },
            _upstream.validate_search,
        ),
    }


async def _probe(
    name: str,
    url: str,
    params: dict[str, Any] | None,
    validator,
    timeout: float,
) -> dict[str, Any]:
    """Send one probe and describe the outcome without raising upstream failures."""
    result: dict[str, Any] = {
        "endpoint": name,
        "url": url,
        "reachable": None,
        "ok": False,
        "latency_ms": None,
        "upstream_http_status": None,
        "error": None,
        "retry_after_seconds": None,
    }
    try:
        # Nothing is sent during a cooldown, so reachability stays unknown.
        _http._check_upstream_cooldown(httpx.URL(url))
    except _upstream.UpstreamFailure as exc:
        result.update(
            error="COOLDOWN_ACTIVE",
            upstream_http_status=exc.status,
            retry_after_seconds=exc.retry_after_seconds,
        )
        return result

    started = monotonic()
    try:
        # The outer deadline bounds the whole probe, including a slow body.
        await asyncio.wait_for(
            _http._get(url, params=params, timeout=timeout, validator=validator),
            timeout,
        )
        result.update(reachable=True, ok=True)
    except _upstream.UpstreamFailure as exc:
        # An HTTP status means the server answered, even if unusably.
        result.update(
            reachable=exc.status is not None,
            error=exc.code,
            upstream_http_status=exc.status,
            retry_after_seconds=exc.retry_after_seconds,
        )
    except TimeoutError:
        result.update(reachable=False, error="UPSTREAM_TIMEOUT")
    result["latency_ms"] = round((monotonic() - started) * 1000)
    return result


@_app._upstream_tool
async def probe_endpoints(timeout_seconds: float = 10.0) -> str:
    """Check whether the four Perseus CTS and Scaife endpoints are usable.

    The CTS, Scaife library, passage and search probes run concurrently
    using small known requests and bypass the metadata cache.

    Args:
        timeout_seconds: Per-probe deadline in seconds, from 1 to 60.

    Returns:
        JSON with checked_at, all_ok and endpoints. Each endpoint reports
        reachable (whether it answered), ok (whether the payload was valid),
        latency_ms, error, upstream_http_status and retry_after_seconds.
        Reachable stays null if a rate-limit cooldown prevented a request.
    """
    if (
        not math.isfinite(timeout_seconds)
        or not 1 <= timeout_seconds <= _MAX_PROBE_TIMEOUT_SECONDS
    ):
        raise ValueError("timeout_seconds must be between 1 and 60")
    results = await asyncio.gather(
        *(
            _probe(name, url, params, validator, timeout_seconds)
            for name, (url, params, validator) in _probe_requests().items()
        )
    )
    return json.dumps(
        {
            "checked_at": datetime.now(UTC).isoformat(),
            "all_ok": all(result["ok"] for result in results),
            "endpoints": results,
        },
        ensure_ascii=False,
        indent=2,
    )
