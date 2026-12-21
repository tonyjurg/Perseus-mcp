"""Expose Scaife searches with Greek normalization and optional author scoping."""

from __future__ import annotations

from typing import Any

from .. import _app, _common
from .. import discovery as _discovery
from .. import greek as _greek
from .. import http as _http
from .. import scaife as _scaife
from .. import upstream as _upstream
from ..validation import (
    validate_optional_urn,
    validate_selector,
    validate_text,
    validate_urn,
)

__all__ = ["get_passage_highlights", "search_perseus", "search_within_text"]


@_app._upstream_tool(read_only=False)
async def search_perseus(
    query: str,
    language: str = "greek",
    query_format: str = "auto",
    author: str | None = None,
    search_kind: str = "form",
    preserve_operators: bool = False,
    page_num: int = 1,
    text_group: str | None = None,
    work: str | None = None,
    result_format: str = "instances",
) -> str:
    """Search the Scaife library for Greek or Latin words and phrases.

    Greek queries may be Unicode or Beta Code, for example "μῆνιν" or
    "mh=nin". Search requests and corpus availability depend on Scaife.

    Args:
        query: Nonempty word, lemma or Scaife search expression.
        language: Greek or Latin alias controlling query normalization.
            This setting does not restrict Scaife's corpus by language.
        query_format: "auto", "betacode" or "unicode". Auto detects explicit
            Beta Code marks and short unaccented Beta Code-like queries.
        author: Optional author name or textgroup URN. A unique author is
            sent as a textgroup filter when no explicit scope is given.
            Otherwise the current result page is filtered locally by URN.
        search_kind: "form" for surface forms or "lemma" for lemmata.
        preserve_operators: Keep query operators such as quotes, hyphens,
            pipes and wildcards instead of interpreting them as Beta Code.
        page_num: One-based Scaife result-page number.
        text_group: Optional CTS textgroup URN for server-side scoping.
        work: Optional CTS work URN for server-side scoping.
        result_format: "instances" or "passages", passed to Scaife.

    Returns:
        JSON string containing Scaife search results and pagination data.
        Author-filtered output may include local scope and count metadata;
        local filtering covers only the requested upstream page.
    """
    normalized_search_kind = _common._normalize_search_kind(search_kind)
    normalized_query = _greek._normalize_query_for_search(
        query, language, query_format, preserve_operators
    )
    normalized_page_num = _common._positive_int(page_num, "page_num")
    normalized_result_format = _common._normalize_search_result_format(result_format)
    effective_text_group = validate_optional_urn(text_group, "text_group")
    effective_work = validate_optional_urn(work, "work")
    if author is not None:
        validate_text(author, "author", allow_empty=True)
        if author.strip():
            validate_selector(author, "author")

    authors: list[dict[str, Any]] = []
    resolved_author_text_group: str | None = None
    if author is not None and _common._normalize_space(author):
        authors = await _discovery._resolve_author_entries(author, language)
        resolved_author_text_group = _scaife._single_author_text_group_urn(authors)

    if (
        effective_text_group is None
        and effective_work is None
        and resolved_author_text_group is not None
    ):
        effective_text_group = resolved_author_text_group

    params: dict[str, Any] = {
        "q": normalized_query,
        "kind": normalized_search_kind,
        "format": normalized_result_format,
        "type": "library",
        "page_num": normalized_page_num,
    }
    if effective_text_group:
        params["text_group"] = effective_text_group
    if effective_work:
        params["work"] = effective_work

    response_text = await _http._get(
        _scaife.SCAIFE_SEARCH,
        params=params,
        validator=_upstream.validate_search,
    )
    if author is None or not _common._normalize_space(author):
        return response_text

    if effective_text_group and effective_text_group == resolved_author_text_group:
        return _scaife._add_author_scope_metadata(
            response_text, author, authors, effective_text_group
        )

    return _scaife._filter_scaife_search_response_by_author(
        response_text, author, authors
    )


@_app._upstream_tool
async def search_within_text(
    query: str,
    text_urn: str,
    language: str = "greek",
    query_format: str = "auto",
    search_kind: str = "form",
    preserve_operators: bool = False,
    size: int = 10,
    offset: int = 0,
) -> str:
    """Search a specific Scaife text or edition for occurrences of a query.

    Args:
        query: Nonempty search expression.
        text_urn: CTS edition URN advertised by Scaife.
        language: Greek or Latin alias controlling query normalization.
        query_format: "auto", "betacode" or "unicode".
        search_kind: "form" or "lemma".
        preserve_operators: Preserve Scaife operator syntax.
        size: Maximum hits requested, from 1 to 500.
        offset: Zero-based offset for reader-search pagination.

    Returns:
        Validated Scaife reader-search JSON for the specified text. Retrieve
        the passages by their returned URNs to inspect the surrounding text.
    """
    normalized_query = _greek._normalize_query_for_search(
        query, language, query_format, preserve_operators
    )
    validate_urn(text_urn, "text_urn")
    return await _http._get(
        _scaife.SCAIFE_SEARCH,
        params={
            "q": normalized_query,
            "kind": _common._normalize_search_kind(search_kind),
            "type": "reader",
            "text": text_urn,
            "size": _common._bounded_list_limit(size, "size"),
            "offset": _common._non_negative_int(offset, "offset"),
            "fields": "",
        },
        validator=_upstream.validate_search,
    )


@_app._upstream_tool
async def get_passage_highlights(
    query: str,
    passage_urn: str,
    language: str = "greek",
    query_format: str = "auto",
    search_kind: str = "form",
    preserve_operators: bool = False,
) -> str:
    """Request Scaife's token highlights within one cited passage.

    Args:
        query: Nonempty search expression.
        passage_urn: CTS passage URN for a Scaife edition.
        language: Greek or Latin alias controlling query normalization.
        query_format: "auto", "betacode" or "unicode".
        search_kind: "form" or "lemma".
        preserve_operators: Preserve Scaife operator syntax.

    Returns:
        Validated reader-search JSON with the highlights field requested.
        Highlight positions refer to the upstream tokenization and are useful
        for locating hits in a passage.
    """
    normalized_query = _greek._normalize_query_for_search(
        query, language, query_format, preserve_operators
    )
    validate_urn(passage_urn, "passage_urn")
    return await _http._get(
        _scaife.SCAIFE_SEARCH,
        params={
            "q": normalized_query,
            "kind": _common._normalize_search_kind(search_kind),
            "type": "reader",
            "passage": passage_urn,
            "size": 1,
            "fields": "highlights",
        },
        validator=_upstream.validate_search,
    )
