"""Expose metadata cache inspection, refresh, and removal as MCP tools."""

from __future__ import annotations

import asyncio
import json

from .. import _app
from .. import cache as _cache
from .. import cts as _cts
from .. import scaife as _scaife

__all__ = ["clear_metadata_cache", "get_cache_status", "refresh_metadata_cache"]


@_app._upstream_tool(open_world=False)
async def get_cache_status() -> str:
    """Inspect the local metadata cache without contacting upstream services.

    Returns:
        JSON with enabled, cache_dir, ttl_seconds, memory_entries, disk_files
        and disk_bytes. Memory entries are process-local, while the disk
        cache may be shared by the same user's server and notebook processes.
    """
    return _cache._cache_status()


@_app._upstream_tool(read_only=False)
async def refresh_metadata_cache() -> str:
    """Refresh the CTS inventory and Scaife library catalogue concurrently.

    This operation bypasses existing metadata entries and replaces successful
    cache entries with freshly validated responses.

    Returns:
        JSON with refreshed, cache, capabilities_bytes and scaife_catalog_bytes.
        If either upstream request fails, the tool reports an error; the other
        request may already have completed and updated its cache.
    """
    capabilities_xml, scaife_catalog_json = await asyncio.gather(
        _cts._get_capabilities_cached(refresh=True),
        _scaife._get_scaife_library_catalog_cached(refresh=True),
    )
    return json.dumps(
        {
            "refreshed": True,
            "cache": json.loads(_cache._cache_status()),
            "capabilities_bytes": len(capabilities_xml.encode("utf-8")),
            "scaife_catalog_bytes": len(scaife_catalog_json.encode("utf-8")),
        },
        ensure_ascii=False,
        indent=2,
    )


@_app._upstream_tool(read_only=False, destructive=True, open_world=False)
async def clear_metadata_cache() -> str:
    """Remove local cached metadata and in-memory entries.

    This destructive local operation targets generated files in the known
    cache namespaces. Subsequent metadata requests may need to fetch them
    again from Perseus or Scaife.

    Returns:
        JSON with cache_dir, memory_entries, disk_cache_removed and
        disk_files_removed.
    """
    return _cache._clear_cache()
