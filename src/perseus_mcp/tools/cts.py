"""Expose CTS passage, reference, label, and navigation operations as MCP tools."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET

from defusedxml.ElementTree import fromstring as _safe_xml_fromstring

from .. import _app, _common
from .. import cts as _cts
from .. import upstream as _upstream

__all__ = [
    "count_valid_references",
    "get_capabilities",
    "get_first_urn",
    "get_label",
    "get_passage",
    "get_passage_plaintext",
    "get_passage_plus",
    "get_prev_next_urn",
    "get_valid_references",
    "get_valid_references_json",
]


@_app._upstream_tool
async def get_passage(urn: str) -> str:
    """Retrieve CTS XML for a specific passage or citation range.

    Use this when preserving TEI markup, citation metadata, and the original
    upstream representation matters. For reading without markup, use
    get_passage_plaintext.

    Args:
        urn: CTS URN with a passage reference, for example
            "urn:cts:greekLit:tlg0012.tlg001.perseus-grc1:1.1".
            A range such as "1.1-1.10" is also accepted.

    Returns:
        The validated GetPassage XML response as a string.
    """
    return await _cts._cts_request("GetPassage", urn=urn)


@_app._upstream_tool
async def get_passage_plus(urn: str) -> str:
    """Retrieve passage XML with additional context from CTS GetPassagePlus.

    Args:
        urn: CTS URN identifying the desired passage or citation range.

    Returns:
        Validated XML containing the passage and the additional metadata
        provided by the upstream CTS service. The exact context depends on
        that service.
    """
    return await _cts._cts_request("GetPassagePlus", urn=urn)


@_app._upstream_tool
async def get_passage_plaintext(urn: str) -> str:
    """Retrieve a CTS passage and extract its readable text.

    The TEI extraction preserves block order, normalizes whitespace and joins
    verse lines or paragraphs with newlines. Use get_passage to retain markup.

    Args:
        urn: CTS passage or range URN.

    Returns:
        A Unicode string containing the extracted passage text.
    """
    passage_xml = await _cts._cts_request("GetPassage", urn=urn)
    return _cts._passage_plaintext_from_xml(passage_xml)


@_app._upstream_tool(read_only=False)
async def get_valid_references(urn: str, level: int | None = None) -> str:
    """Discover the citation references advertised for a CTS work or edition.

    Args:
        urn: Work or edition URN, preferably selected from the catalogue.
        level: Optional citation depth, interpreted by CTS.

    Returns:
        Validated GetValidReff XML. Results may be served from the metadata
        cache. Use get_valid_references_json for a smaller paginated response.
    """
    return await _cts._get_valid_references_cached(urn, level)


@_app._upstream_tool(read_only=False)
async def get_valid_references_json(
    urn: str, level: int | None = None, limit: int = 100, offset: int = 0
) -> str:
    """Return a page of valid citation URNs as JSON.

    Args:
        urn: CTS work or edition URN.
        level: Optional citation depth passed to CTS.
        limit: Maximum references in the page, between 1 and 500.
        offset: Zero-based position in the ordered reference list.

    Returns:
        JSON string with urn, level, total_count, offset, limit,
        returned_count, has_more and references. When has_more is true,
        advance the offset by returned_count to request the next page.
    """
    references_xml = await _cts._get_valid_references_cached(urn, level)
    return _cts._valid_references_json(references_xml, urn, level, limit, offset)


@_app._upstream_tool(read_only=False)
async def count_valid_references(urn: str, level: int | None = None) -> str:
    """Count the valid citation references for a work or edition.

    Args:
        urn: CTS work or edition URN.
        level: Optional citation depth passed to CTS.

    Returns:
        JSON string with urn, level and total_count. The underlying reference
        list is fetched or read from the metadata cache before counting.
    """
    references_xml = await _cts._get_valid_references_cached(urn, level)
    references = _cts._reference_urns_from_xml(references_xml)
    return json.dumps(
        {"urn": urn, "level": level, "total_count": len(references)},
        ensure_ascii=False,
        indent=2,
    )


@_app._upstream_tool(read_only=False)
async def get_capabilities() -> str:
    """Retrieve the Perseus CTS catalogue of available texts.

    Returns:
        Validated GetCapabilities XML describing textgroups, works, editions
        and translations. The metadata cache can avoid repeated large
        downloads. Use list_text_groups or get_author_resources for filtered
        JSON when the complete XML inventory is unnecessary.
    """
    return await _cts._get_capabilities_cached()


@_app._upstream_tool(read_only=False)
async def get_label(urn: str) -> str:
    """Retrieve the human-readable label metadata for a CTS URN.

    Args:
        urn: Work, edition or passage URN.

    Returns:
        GetLabel XML. If CTS returns an operation error or invalid payload,
        the tool attempts to reconstruct label fields from GetPassage request
        metadata, using the first advertised reference for a work or edition.
        The reconstructed reply identifies its source.
    """
    try:
        return await _cts._cts_request("GetLabel", urn=urn)
    except _upstream.UpstreamFailure as exc:
        if exc.code not in {"UPSTREAM_CTS_ERROR", "INVALID_PAYLOAD"}:
            raise

    passage_urn = urn
    if not urn.split(":", 4)[-1] or urn.count(":") < 4:
        # Resolve work/edition URNs to an advertised passage rather than fetching
        # an entire text or guessing its citation scheme.
        references = _cts._reference_urns_from_xml(
            await _cts._get_valid_references_cached(urn)
        )
        if not references:
            raise _upstream.UpstreamFailure(
                "INVALID_PAYLOAD",
                "No valid references are available for label metadata.",
            )
        passage_urn = references[0]

    passage = _safe_xml_fromstring(
        await _cts._cts_request("GetPassage", urn=passage_urn)
    )
    metadata = next(
        (child for child in passage if _common._local_name(child.tag) == "request"),
        None,
    )
    root = ET.Element("GetLabel")
    request = ET.SubElement(root, "request")
    ET.SubElement(request, "requestName").text = "GetLabel"
    ET.SubElement(request, "requestUrn").text = urn
    reply = ET.SubElement(root, "reply", source="GetPassage request metadata")
    fields = {"groupname", "title", "label", "description", "versionInfo"}
    if metadata is not None:
        for element in metadata:
            name = _common._local_name(element.tag)
            text = _common._element_text(element)
            if name in fields and text:
                ET.SubElement(reply, name, attrib=dict(element.attrib)).text = text
    if not len(reply):
        raise _upstream.UpstreamFailure(
            "INVALID_PAYLOAD", "The passage response contains no label metadata."
        )
    return ET.tostring(root, encoding="unicode")


@_app._upstream_tool(read_only=False)
async def get_first_urn(urn: str) -> str:
    """Find the first citation reference advertised for a work or edition.

    Args:
        urn: CTS work or edition URN.

    Returns:
        GetFirstUrn XML from CTS, or equivalent XML constructed from the
        ordered GetValidReff list if the direct operation is unusable.
        The fallback contains an error element if no references exist.
    """
    try:
        response = await _cts._cts_request("GetFirstUrn", urn=urn)
    except _upstream.UpstreamFailure as exc:
        if exc.code not in {"UPSTREAM_CTS_ERROR", "INVALID_PAYLOAD"}:
            raise
        response = ""
    if _cts._is_xml_response(response, "GetFirstUrn"):
        return response

    references_xml = await _cts._get_valid_references_cached(urn)
    return _cts._first_urn_xml(urn, _cts._reference_urns_from_xml(references_xml))


@_app._upstream_tool(read_only=False)
async def get_prev_next_urn(urn: str) -> str:
    """Find the adjacent citation references for a CTS passage.

    Args:
        urn: A passage URN from the chosen edition.

    Returns:
        GetPrevNextUrn XML. When the direct CTS operation is unusable, the
        tool finds the passage in the ordered valid references for the parent
        work or edition. A missing neighbor at either boundary is omitted,
        and an unknown passage produces an error element in fallback XML.
    """
    try:
        response = await _cts._cts_request("GetPrevNextUrn", urn=urn)
    except _upstream.UpstreamFailure as exc:
        if exc.code not in {"UPSTREAM_CTS_ERROR", "INVALID_PAYLOAD"}:
            raise
        response = ""
    if _cts._is_xml_response(response, "GetPrevNextUrn"):
        return response

    work_urn, separator, _ = urn.rpartition(":")
    if not separator:
        return response
    references_xml = await _cts._get_valid_references_cached(work_urn)
    return _cts._prev_next_xml(urn, _cts._reference_urns_from_xml(references_xml))
