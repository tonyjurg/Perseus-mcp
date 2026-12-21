Software architecture
=====================

Perseus MCP is a small Python server that translates MCP tool calls into
requests to the Perseus Digital Library and the Scaife Viewer. It provides
a consistent interface for discovering editions, reading cited passages,
searching texts and inspecting upstream availability.

System overview
---------------

.. code-block:: text

   MCP client / AI assistant                 Python / Jupyter notebook
          | stdio                                 | FastMCP Client
          +------------------+--------------------+
                             |
                     server.py / _app.py
                     shared FastMCP instance
                             |
                  tools/ (registered async tools)
                             |
          +------------------+------------------+
          |                  |                  |
     CTS operations    Discovery/search    Health/cache tools
     cts.py            discovery.py         health.py, cache.py
                       scaife.py, greek.py
          |                  |                  |
          +------------------+------------------+
                             |
             validation.py / upstream.py / http.py
                 input, HTTP and payload checks
                             |
                     +-------+--------+
                     |                |
               Perseus CTS        Scaife APIs
               XML inventory     JSON / plaintext
               and passages      catalogue/search

   Metadata requests may use cache.py (memory + local disk).

The client controls the interaction with the server, including which tools
an AI assistant may call. Perseus MCP retrieves source material from the
public upstream services. The default server requires no model-provider
credentials or database.

From a request to a result
--------------------------

Consider ``get_passage_plaintext`` with a CTS passage URN.

#. The client sends the tool name and its arguments through MCP. The tool
   schema is derived from the typed Python function.
#. The tool in :mod:`perseus_mcp.tools.cts` delegates to the CTS
   implementation. Input validation checks the URN structure before
   any request is sent.
#. The shared asynchronous HTTP client sends a CTS GetPassage request
   and streams the response within configured size and time limits.
#. The response is checked as the expected CTS XML, parsed with
   defusedxml and converted into readable Unicode text.
#. FastMCP returns this string to the caller. Expected upstream failures
   are converted into safe, structured tool errors.

Other operations use the same path with different sources and output
formats. A search returns Scaife JSON. Discovery tools can locally filter
catalogue metadata. Reference tools can construct navigation XML when
an upstream CTS navigation operation returns an unusable payload.

Module responsibilities
-----------------------

.. list-table::
   :header-rows: 1
   :widths: 32 68

   * - Module
     - Responsibility
   * - :mod:`perseus_mcp.server`
     - CLI startup and the compatibility facade used by existing notebooks.
   * - :mod:`perseus_mcp._app`
     - Owns the FastMCP instance, registers tools and translates expected
       upstream failures to MCP tool errors.
   * - :doc:`MCP tools <tools>`
     - Public async functions grouped into discovery, CTS, search, Scaife,
       cache and health operations.
   * - :mod:`perseus_mcp.cts`
     - CTS request construction, XML extraction, reference pagination and
       navigation fallbacks.
   * - :mod:`perseus_mcp.scaife`
     - Catalogue caching, safe resource URL construction and result scoping.
   * - :mod:`perseus_mcp.discovery`
     - Extracts, ranks and merges author/work inventories.
   * - :mod:`perseus_mcp.greek`
     - Unicode NFC normalization and Beta Code conversion for Greek search.
   * - :mod:`perseus_mcp.http`
     - Reuses connections, bounds streamed responses and handles upstream
       cooldowns and redirects.
   * - :mod:`perseus_mcp.cache`
     - Metadata expiry, per-user disk paths, atomic writes and cache removal.
   * - :mod:`perseus_mcp.validation` and :mod:`perseus_mcp.upstream`
     - Validate caller input and upstream payloads, and provide safe error codes.
   * - :mod:`perseus_mcp._common`
     - Shared language, pagination, whitespace and XML-name helpers.

The implementation modules import their dependencies directly. Importing
``perseus_mcp.server`` loads the tool modules, which register with the shared
application under normal Python import semantics. Importing the package for
documentation starts no transport and fetches no upstream data.

Data and caching
----------------

* CTS XML is useful for retaining original markup and citation metadata.
  Scaife supplies JSON search results, metadata and plaintext.
* Selected discovery and pagination tools serialize locally shaped data as
  JSON strings. Clients can decode them with ``json.loads()``.
* The metadata cache stores CTS GetCapabilities, GetValidReff and the
  Scaife catalogue. In-process memory and per-user disk caches share request
  keys, while ordinary passage and search calls fetch live data.
* The default metadata expiry is 24 hours. Cache location, expiry and
  disabling can be configured through environment variables.
* Validated memory entries and fresh fetches avoid repeated parsing.
  Read-from-disk entries are validated before use; cache writes are atomic.

Reliability and security
------------------------

The server validates bounded URNs and search inputs. HTTP connections are
reused on the current event loop. Responses are subject to a decoded-byte
limit and a total body deadline. Redirects are restricted to the same HTTPS
origin. XML parsing rejects unsafe DTD and entity declarations.

A 429 or 503 Retry-After response may set a process-local origin cooldown.
Calls during the cooldown fail without sending another request. There are no
automatic retries; the caller can decide when to retry or use another source.
The :func:`perseus_mcp.tools.health.probe_endpoints` tool can distinguish
upstream reachability from response validity.

Python compatibility
--------------------

Existing notebooks can continue to connect to the in-process server:

.. code-block:: python

   from perseus_mcp import server
   from fastmcp import Client

   client = Client(server.mcp)

The server facade forwards moved attributes to their owning modules,
including state accessed by older tests and notebooks. Internal helpers
are documented for maintainers, but the registered tool names and supported
arguments form the client-facing contract.

For the next step, see :doc:`usage` or the :doc:`tools` reference.
