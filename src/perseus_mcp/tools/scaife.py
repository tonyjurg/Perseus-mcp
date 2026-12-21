"""Expose Scaife metadata and passage representations as MCP tools."""

from __future__ import annotations

from .. import _app
from .. import http as _http
from .. import scaife as _scaife
from .. import upstream as _upstream

__all__ = [
    "get_scaife_library_metadata",
    "get_scaife_passage_json",
    "get_scaife_passage_text",
]


@_app._upstream_tool
async def get_scaife_library_metadata(urn: str) -> str:
    """Retrieve Scaife catalogue metadata for an identified resource.

    Args:
        urn: CTS textgroup, work, edition or translation URN.

    Returns:
        Validated Scaife metadata JSON. Use it to inspect the resource
        represented by a URN and discover edition-specific details.
    """
    return await _http._get(
        _scaife._scaife_library_url(urn),
        validator=_upstream.validate_metadata,
    )


@_app._upstream_tool
async def get_scaife_passage_json(urn: str) -> str:
    """Retrieve passage metadata and formatted content from Scaife.

    Args:
        urn: CTS passage URN for a Scaife edition.

    Returns:
        Validated passage JSON containing text_html and other fields supplied
        by Scaife. Useful when the caller needs formatted passage content
        or upstream metadata in addition to the readable text.
    """
    return await _http._get(
        _scaife._scaife_passage_json_url(urn),
        validator=_upstream.validate_passage_json,
    )


@_app._upstream_tool
async def get_scaife_passage_text(urn: str) -> str:
    """Retrieve the plain-text representation of a Scaife passage.

    Args:
        urn: CTS passage URN for a Scaife edition.

    Returns:
        Validated plaintext as a Unicode string. The formatting comes from
        Scaife, so it may differ from the locally extracted CTS plaintext.
    """
    return await _http._get(
        _scaife._scaife_passage_text_url(urn),
        validator=_upstream.validate_text,
    )
