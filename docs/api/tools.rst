MCP tool reference
==================

The ``perseus_mcp.tools`` package contains all public tools registered
with the FastMCP application. Each is asynchronous and returns a string
containing XML, JSON or plaintext according to its purpose.

Choose a tool family based on the task. For Python callers, the tools are
also available via ``perseus_mcp.server``. The
:doc:`getting-started guide <usage>` demonstrates calling them through MCP.

.. toctree::
   :maxdepth: 1

   tools_discovery
   tools_cts
   tools_search
   tools_scaife
   tools_cache
   tools_health

Common behavior
---------------

Caller input is validated before use. Expected upstream failures at the
tool boundary become MCP ToolError results with a JSON error description.
The client should inspect tool errors separately from a valid empty result.
Metadata tools may also write to the optional local cache. Cache inspection
is local, refresh downloads metadata, and clearing removes generated cache
files.

.. automodule:: perseus_mcp.tools
