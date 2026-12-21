Getting started
===============

Perseus MCP supports research with Greek and Latin digital texts through
an MCP-compatible client or a Python notebook. The server accesses public
Perseus CTS and Scaife services. You need Python 3.11 or later and internet
access when making live research requests.

Install and connect
-------------------

Install the published Python package, or use uv to run the application in
an isolated environment.

.. code-block:: console

   python -m pip install perseus-mcp
   perseus-mcp

The command runs an MCP server over standard input/output. Most MCP clients
launch it for you using a configuration such as this:

.. code-block:: json

   {
     "mcpServers": {
       "perseus": {
         "command": "uvx",
         "args": ["perseus-mcp"]
       }
     }
   }

Here uvx must be installed and available to the client. If you installed
with pip instead, use the installed ``perseus-mcp`` executable (an absolute
path can help when a graphical client has a different PATH). A repository
developed with uv can use ``uv --directory /path/to/Perseus-mcp run perseus-mcp``.

See the `end-user guide <https://tonyjurg.github.io/Perseus-mcp/enduser/>`__
for client-specific configuration, installation troubleshooting and
environment settings. The server itself requires no API key.

Use the server in a notebook
----------------------------

Install the package in the active notebook kernel (for example with
``%pip install perseus-mcp``). An in-process FastMCP client is useful for
interactive research and reproducible Python analyses.

.. code-block:: python

   from fastmcp import Client
   from perseus_mcp import server

   async with Client(server.mcp) as client:
       tools = await client.list_tools()
       print([tool.name for tool in tools])

       result = await client.call_tool(
           "get_passage_plaintext",
           {"urn": "urn:cts:greekLit:tlg0012.tlg001.perseus-grc1:1.1"},
       )
       print(result.content[0].text)

This example uses top-level await in Jupyter. In a standalone Python script,
place the async block in a coroutine and start it with ``asyncio.run()``.
JSON-returning tools provide a string in the text content block, which you
can parse with ``json.loads()``. A tool failure or unavailable upstream
service should be handled separately from a successful empty search.

Plan a research workflow
------------------------

CTS URNs identify textgroups (often authors), works, digital editions and
citation references. An example is
``urn:cts:greekLit:tlg0012.tlg001.perseus-grc1:1.1``.
The namespace is Greek literature, the textgroup is Homer, the work is the
Iliad, the version is a particular edition and ``1.1`` is its citation.
Use catalogue results to obtain edition URNs because resource availability
and citation schemes can differ between upstream services.

#. Discover authors and works with :func:`perseus_mcp.tools.discovery.find_author_names`
   or :func:`perseus_mcp.tools.discovery.get_work_resources`.
#. Pick an advertised edition URN, then call
   :func:`perseus_mcp.tools.cts.get_valid_references_json` to browse citations.
#. Read a passage with :func:`perseus_mcp.tools.cts.get_passage_plaintext`
   or preserve CTS XML with :func:`perseus_mcp.tools.cts.get_passage`.
#. Search the corpus or an edition using
   :func:`perseus_mcp.tools.search.search_perseus` or
   :func:`perseus_mcp.tools.search.search_within_text`.
#. Record the exact edition and passage URNs alongside results so citations
   can be checked against the source.

For Greek search, try Unicode ``μῆνιν`` or Beta Code ``mh=nin``. For
Latin research, set the appropriate language when discovering CTS works or
searching with Scaife. Search language controls normalization and does not
by itself restrict the Scaife corpus. Use explicit work or textgroup URNs
for scoping. The :doc:`tools_search` page explains form/lemma searches,
query operators and pagination.

Notebook examples
-----------------

The repository includes executable Jupyter notebooks. Open any example
on GitHub or download it to run it in your own notebook environment.
See the `complete notebook catalogue <https://tonyjurg.github.io/Perseus-mcp/notebooks/>`__
for rendered nbviewer links and descriptions.

.. list-table::
   :header-rows: 1
   :widths: 57 43

   * - Notebook
     - What you will learn
   * - `00 Install and run <https://github.com/tonyjurg/Perseus-mcp/blob/main/examples/00_install_and_run_perseus_mcp.ipynb>`__
     - Installation, configuration and common setup problems.
   * - `01 Basic CTS workflow <https://github.com/tonyjurg/Perseus-mcp/blob/main/examples/01_basic_cts_workflow.ipynb>`__
     - Direct CTS requests and response XML.
   * - `02 Search and navigation <https://github.com/tonyjurg/Perseus-mcp/blob/main/examples/02_search_and_navigation.ipynb>`__
     - Relate search results to cited passages.
   * - `03 Homer and the Iliad <https://github.com/tonyjurg/Perseus-mcp/blob/main/examples/03_mcp_connection_homer_iliad.ipynb>`__
     - Connect an MCP client and perform a first Greek research workflow.
   * - `04 Greek search and navigation <https://github.com/tonyjurg/Perseus-mcp/blob/main/examples/04_mcp_greek_search_and_navigation.ipynb>`__
     - Unicode and Beta Code search, references and navigation.
   * - `05 All MCP tools <https://github.com/tonyjurg/Perseus-mcp/blob/main/examples/05_mcp_all_tools.ipynb>`__
     - Discover the complete tool catalogue and input schemas.
   * - `06 OpenRouter interaction <https://github.com/tonyjurg/Perseus-mcp/blob/main/examples/06_openrouter_llm_mcp_interaction.ipynb>`__
     - Optional external model tool calling.
   * - `07 Advanced search <https://github.com/tonyjurg/Perseus-mcp/blob/main/examples/07_mcp_advanced_search_options.ipynb>`__
     - Lemma, form, operators and author scoping.
   * - `08 Cache and search tools <https://github.com/tonyjurg/Perseus-mcp/blob/main/examples/08_mcp_cache_and_search_tools.ipynb>`__
     - Cache controls, pagination, scoped searches and highlights.
   * - `09 Philo's politeia <https://github.com/tonyjurg/Perseus-mcp/blob/main/examples/09_openrouter_philo_politeia_analysis.ipynb>`__
     - Evidence gathering and optional model synthesis with URN citations.
   * - `10 Augustine Latin workflow <https://github.com/tonyjurg/Perseus-mcp/blob/main/examples/10_mcp_latin_augustine_workflow.ipynb>`__
     - Select a Latin edition, retrieve passages and analyze text.

Notebooks 06 and 09 use an optional external OpenRouter model. They require
a separately supplied API key and send the selected prompt and context to
the model provider. The remaining examples do not require model-provider
credentials.

When upstream services are unavailable
--------------------------------------

Use :func:`perseus_mcp.tools.health.probe_endpoints` to check the four
upstream endpoints independently. A reachable endpoint can still return an
invalid payload. When a result contains retry-after guidance, wait for
the advertised delay before retrying. Use the cache status tool to check
whether previously fetched metadata is available.

See :doc:`architecture` for the request path and :doc:`tools` for the
complete tool reference.
