"""Expose author and work discovery from the upstream inventories as MCP tools."""

from __future__ import annotations

from .. import _app
from .. import cts as _cts
from .. import discovery as _discovery
from ..validation import validate_selector, validate_text

__all__ = [
    "find_author_names",
    "get_author_resources",
    "get_work_resources",
    "list_text_groups",
]


@_app._upstream_tool(read_only=False)
async def list_text_groups(
    language: str | None = None,
    query: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> str:
    """Browse CTS textgroups (authors or collections) and their matching works.

    Args:
        language: Optional original work language, such as "greek", "grc",
            "latin" or "lat".
        query: Optional case-insensitive match against author names, URNs
            or work titles.
        limit: Number of textgroups to return, from 1 to 500.
        offset: Zero-based offset into the filtered textgroup list.

    Returns:
        JSON containing text_groups, total_count, returned_count, offset,
        limit and has_more. Each entry contains its URN, names and works.
        Use get_work_resources to discover particular editions.
    """
    if query is not None:
        validate_text(query, allow_empty=True)
    capabilities_xml = await _cts._get_capabilities_cached()
    return _discovery._list_text_groups_from_capabilities(
        capabilities_xml, language, query, limit, offset
    )


@_app._upstream_tool(read_only=False)
async def get_author_resources(author: str, language: str | None = None) -> str:
    """Discover the available CTS works and resources for an author.

    Args:
        author: Author name, textgroup identifier such as "tlg0012", or
            full CTS textgroup URN.
        language: Optional original work language filter, such as "latin".

    Returns:
        JSON with query, language, match_count and authors. Each matching
        author includes works and their edition/translation metadata. Select
        an advertised edition URN before fetching citation references.
    """
    validate_selector(author, "author")
    capabilities_xml = await _cts._get_capabilities_cached()
    return _discovery._author_resources_from_capabilities(
        capabilities_xml, author, language
    )


@_app._upstream_tool(read_only=False)
async def find_author_names(
    query: str,
    language: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> str:
    """Find author names by partial match across the CTS and Scaife catalogues.

    Matches author/textgroup names, merges duplicates by URN, and ranks the
    results. Either inventory may supply a match when the other is unavailable.

    Args:
        query: Nonempty author name fragment, for example "Hom" or "Plut".
        language: Optional original work language filter.
        limit: Number of matches per page, from 1 to 500.
        offset: Zero-based offset into the ranked results.

    Returns:
        JSON containing authors and pagination metadata. Each author includes
        matched_names, the textgroup URN and a summary of matching works.
    """
    validate_text(query)
    authors = await _discovery._resolve_author_entries(query, language, names_only=True)
    return _discovery._author_name_matches_response(
        authors, query, language, limit, offset
    )


@_app._upstream_tool(read_only=False)
async def get_work_resources(urn_or_title: str, language: str | None = None) -> str:
    """Find CTS works and their editions or translations by URN or title.

    Args:
        urn_or_title: Work URN or title fragment, for example "Iliad" or
            "urn:cts:greekLit:tlg0012.tlg001".
        language: Optional original work language filter, such as "greek".

    Returns:
        JSON with match_count and matches, each containing the author and
        work record, including edition and translation resources. Use the
        returned resource URN to browse references or retrieve a passage.
    """
    validate_selector(urn_or_title, "urn_or_title")
    capabilities_xml = await _cts._get_capabilities_cached()
    return _discovery._work_resources_from_capabilities(
        capabilities_xml, urn_or_title, language
    )
