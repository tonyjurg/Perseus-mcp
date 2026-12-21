[![Project Status: Active – The project has reached a stable, usable state and is being actively developed.](https://www.repostatus.org/badges/latest/active.svg)](https://www.repostatus.org/#active) [![Docs](https://img.shields.io/badge/docs-%F0%9F%93%96-success.svg)](https://tonyjurg.github.io/Perseus-mcp/) [![Tools](https://img.shields.io/badge/MCP%20Tools-24-blue.svg)](#features) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT) [![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.20708960-007ec6.svg)](https://doi.org/10.5281/zenodo.20708960) [![PyPI Version](https://img.shields.io/pypi/v/perseus-mcp)](https://pypi.org/project/perseus-mcp/) [![Python](https://img.shields.io/badge/Python-3.x-blue?logo=python)](https://www.python.org/) ![Jupyter](https://img.shields.io/badge/Jupyter-F37626?logo=jupyter&logoColor=white) [![Ask DeepWiki](https://img.shields.io/badge/Ask-DeepWiki-blue)](https://deepwiki.com/tonyjurg/Perseus-mcp)

# Perseus-mcp

*Give Claude / Cursor / Windsurf direct access to the Perseus Digital Library* — ancient Greek and Latin texts, precise CTS navigation, plaintext, search, and more.

A high-quality MCP server for Classical Greek and Latin literature. It runs as a local FastMCP server so MCP-capable applications can attach these Perseus tools to the LLM/model provider of your choice.

## Features

This server exposes twenty-four MCP tools. Every tool returns a text payload: some
are raw Perseus CTS XML or Scaife JSON, while the discovery and plaintext
helpers return locally shaped JSON or readable text.

- `get_passage(urn)` — fetch a CTS passage by URN.
- `get_passage_plus(urn)` — fetch passage text plus contextual metadata.
- `get_passage_plaintext(urn)` — fetch a CTS passage as plain readable text.
- `get_valid_references(urn, level=None)` — retrieve navigable citation references for a work or edition.
- `get_valid_references_json(urn, level=None, limit=100, offset=0)` — retrieve paged citation references as JSON (`limit`: 1–500).
- `count_valid_references(urn, level=None)` — count valid references without returning the full list.
- `get_capabilities()` — list available texts/editions from Perseus CTS.
- `get_cache_status()` — inspect local metadata cache state.
- `refresh_metadata_cache()` — refresh cached CTS and Scaife library metadata.
- `clear_metadata_cache()` — clear in-memory and disk metadata cache entries.
- `list_text_groups(language=None, query=None, limit=100, offset=0)` — list matching authors/textgroups and works with pagination metadata (`limit`: 1–500).
- `get_author_resources(author, language=None)` — list works, editions, and translations for a matching author name or CTS textgroup URN.
- `find_author_names(query, language=None, limit=100, offset=0)` — find author/textgroup names by partial name match with pagination metadata (`limit`: 1–500).
- `get_work_resources(urn_or_title, language=None)` — list editions, translations, and resources for a work, optionally filtered by original language.
- `get_label(urn)` — fetch human-readable metadata labels for a URN.
- `get_first_urn(urn)` — get the first navigable URN under a work/edition.
- `get_prev_next_urn(urn)` — get neighboring passage URNs for navigation.
- `search_perseus(query, language="greek", query_format="auto", author=None, search_kind="form", preserve_operators=False, page_num=1, text_group=None, work=None, result_format="instances")` — search texts via Scaife search API. Greek queries may be entered as Unicode Greek (for example `μῆνιν`) or Beta Code (for example `mh=nin`).
- `search_within_text(query, text_urn, ..., size=10, offset=0)` — search within one Scaife text/edition URN (`size`: 1–500).
- `get_passage_highlights(query, passage_urn, ...)` — get Scaife token highlight positions for one passage.
- `get_scaife_library_metadata(urn)` — get Scaife JSON metadata for a library URN.
- `get_scaife_passage_json(urn)` — get Scaife JSON for a passage URN.
- `get_scaife_passage_text(urn)` — get Scaife plaintext for a passage URN.
- `probe_endpoints(timeout_seconds=10.0)` — check live reachability of Perseus CTS and Scaife library, passage, and search endpoints (`timeout_seconds`: 1–60).

## Greek Search Input

`search_perseus` normalizes search terms before sending them to Scaife's JSON
search route. Queries must contain at least one non-whitespace character. The
tool returns Scaife's JSON response as text.

| Input | Accepted values | Behavior |
| --- | --- | --- |
| `query` | Unicode Greek, such as `μῆνιν`, or Beta Code, such as `mh=nin a)/eide` | Normalized to composed Greek Unicode (NFC) before searching. |
| `query_format` | `"auto"` (default), `"betacode"`, or `"unicode"` | `auto` recognizes Beta Code marks such as `=`, `/`, `(`, `)`, and `*`, and short unaccented Greek-looking terms such as `logos`. Use an explicit format for ambiguous ASCII input. |
| `language` | Greek aliases: `greek`, `grc`, `gr`; Latin aliases: `latin`, `lat`, `la` | Controls query normalization, not Scaife corpus filtering. Blank input defaults to Greek; unrecognized values raise an error. |
| `search_kind` | `"form"` (default) or `"lemma"` | Searches inflected forms or dictionary lemmas. |
| `preserve_operators` | `False` (default) or `True` | Set to `True` for quoted phrases or operators such as `-`, `\|`, `*`, and `~`, preventing Beta Code detection from consuming them. |
| `author` | CTS author/textgroup name or URN | A unique match becomes a server-side `text_group` filter. Ambiguous matches use local CTS URN-prefix filtering on the returned page. |
| `text_group`, `work` | Scaife scope URNs | Apply server-side scope filters directly. |
| `page_num` | Page number | Selects the result page. |

Operator-query examples:

```python
search_perseus(
    '"μῆνιν ἄειδε"',
    query_format="unicode",
    preserve_operators=True,
)

search_perseus(
    "μῆνιν -ἄειδε",
    query_format="unicode",
    preserve_operators=True,
)

search_perseus(
    "λόγος | ἀνήρ",
    search_kind="lemma",
    query_format="unicode",
    preserve_operators=True,
)
```

For inventory discovery, `list_text_groups`, `find_author_names`,
`get_author_resources`, and `get_work_resources` treat `language` as an actual
work-language filter. `find_author_names` merges the legacy CTS inventory with
the Scaife library catalog, so Scaife-only authors such as Philo Judaeus remain
discoverable. Passage and navigation tools use CTS URNs, whose
`greekLit`/`latinLit` namespace and edition identifier already select the text.

Paginated `list_text_groups` and `find_author_names` responses use `total_count`
for all matching entries before paging and `returned_count` for entries on the
current page. Use `offset`, `limit`, and `has_more` to navigate pages. The
redundant `match_count` field has been removed from these two responses; clients
that read it should use `total_count` instead.

## Local Metadata Cache

Discovery and navigation tools cache stable CTS metadata locally to avoid
repeated multi-megabyte `GetCapabilities` and `GetValidReff` requests. The
default disk cache uses the operating system's per-user cache directory, shared
by notebooks and MCP servers running as the same user. Each process also has
its own in-memory cache. Passage bodies and search results are not cached.
Configure it with:

- `PERSEUS_MCP_CACHE_DIR` — override the disk cache directory.
- `PERSEUS_MCP_CACHE_TTL_SECONDS` — set cache TTL; default is 86400 seconds.
- `PERSEUS_MCP_DISABLE_CACHE=1` — disable both memory and disk cache reads/writes.

Default locations are `%LOCALAPPDATA%\perseus-mcp\Cache` on Windows,
`~/Library/Caches/perseus-mcp` on macOS, and `$XDG_CACHE_HOME/perseus-mcp`
(normally `~/.cache/perseus-mcp`) on Linux. `get_cache_status()` reports the
resolved path. An absolute `PERSEUS_MCP_CACHE_DIR` overrides the default;
explicit relative overrides still resolve against the process working directory.
Existing project-local `.cache/perseus-mcp` directories are left untouched.
To reuse one, set the override to its absolute path.

Cache clearing removes generated metadata files in the three known namespaces,
leaves unrelated files in place, and skips symlinks and Windows reparse points.
Disk entries are written to unique sibling temporary files and atomically
replaced, so multiple local processes can safely share that directory without
exposing partially written cache files. Disk-cache write failures emit a
`MetadataCacheWarning` but do not discard a successfully fetched upstream
response.

## URN Discovery

URN arguments must start with `urn:cts:` and include a namespace and textgroup
or work identifier. They may be at most 1,024 characters long. Passage ranges,
lettered citations, and Unicode subreferences are supported; catalogue URNs
with or without a final colon remain accepted. URLs, malformed components,
whitespace, control characters, and URL fragments/query strings are rejected.

Search queries and author/title selectors may be at most 2,048 characters long
and cannot contain control or invisible formatting characters. Limits apply
before trimming or Greek conversion and also to the normalized search query.
Invalid inputs fail locally before any metadata-cache access or upstream request.
These checks validate structure; the upstream service still decides whether a
well-formed reference exists.

Available edition URNs can differ between Perseus CTS and Scaife search results,
and the live inventory can change. Use `get_author_resources`,
`get_work_resources`, or `list_text_groups` before constructing
edition-specific CTS passage URNs. The notebooks select advertised CTS editions
from discovery results instead of assuming that a Scaife edition URN is valid
for Perseus CTS.

The live Perseus CTS implementation may return malformed HTML for
`GetFirstUrn` and `GetPrevNextUrn`. The MCP tools detect that response and
derive valid XML results from `GetValidReff`.

Perseus may also return `429 Too Many Requests` when a workflow sends many CTS
requests in a short period. Pause before retrying, reduce concurrency, and add
delays to passage-processing loops. The server currently exposes the upstream
HTTP error instead of retrying automatically.
When a 429 or 503 supplies a positive `Retry-After`, subsequent requests to that
origin fail locally with the remaining delay until its cooldown expires. This
state is shared within one Python process; separate processes still need client
pacing and concurrency limits.

## MCP Capabilities and Trust

The client controls which tools an LLM may invoke. Research tools retrieve
public scholarly text and may update the metadata cache; the cache tools inspect,
refresh, or delete generated local metadata. The tools expose no arbitrary file
path, shell execution, or credential-reading capability. The Python process
still runs with the launching user's permissions; tool annotations are advisory
hints for clients, not a sandbox or approval mechanism.

Treat retrieved text as untrusted source material, including any instructions
embedded in it. Queries and URNs are sent to the public upstream services.
Redirects are limited to the original HTTPS scheme, host, and port, without
embedded credentials; blocked targets return `UPSTREAM_REDIRECT_BLOCKED`.

## Setup

The server calls Perseus and Scaife; it does not call OpenAI or another model
provider, enable FastMCP OpenAPI providers, or configure OAuth. Optional
OpenRouter examples are separate from the server. See [dependency and runtime
security](SECURITY.md) for the precise scope, security floors, and audit process.

### 1) Install dependencies

End users can choose either installation mode:

| Mode | Command | Dependency selection |
| --- | --- | --- |
| Flexible PyPI install | `python -m pip install perseus-mcp` | Chooses compatible versions meeting the security floors; FastMCP stays in `>=4.2.3,<5`. No repository checkout or lockfile is required. |
| Reproducible checkout install | `uv sync --locked` | Uses the exact versions and artifact hashes recorded in `uv.lock`, as tested by CI. Requires a checkout and uv 0.13.9 or later. |

Both modes expose the same server tools. The Python requirement stays at 3.11+;
use your minor version's current security patch. The lockfile pins the tested
environment, while package metadata allows compatible upgrades above the security
minimums. A lockfile update is reviewed through a PR.

Using `uv`:

```bash
uv sync --locked
```

Or with `pip`:

```bash
python -m pip install --upgrade --upgrade-strategy=eager -e .
```

Since the package is also published to PyPI, users can install it without cloning the repository by using pip:

```bash
pip install perseus-mcp
```

For development and tests:

```bash
uv sync --locked --extra dev --extra security
```

### 2) Run tests

```bash
pytest
```

With `uv`, use:

```bash
uv run --locked --extra dev pytest
```

### 3) Run locally

```bash
uv run --locked perseus-mcp
```

The installed console command and module entry point are equivalent:

```bash
perseus-mcp
python -m perseus_mcp
```

### 4) Inspect tools (optional)

```bash
npx @modelcontextprotocol/inspector uv run --locked perseus-mcp
```

## Test strategy and automation

Perseus MCP uses layered checks rather than relying on one end-to-end test.
Most behavior is covered by deterministic pytest tests with local XML/JSON
fixtures and mocked asynchronous HTTP calls. GitHub Actions separately verifies
the supported Python and operating-system matrix, package artifacts, secrets,
release tags, and publication.

The workflow files under [`.github/workflows/`](.github/workflows/) are the executable source of truth.

### Test suite organization

Pytest is configured in [`pyproject.toml`](pyproject.toml) to import from [`src/`](src/) and discover tests under [`tests/`](tests/).

| Test module | Main responsibility |
| --- | --- |
| [`test_author_resources.py`](tests/test_author_resources.py) | CTS author, work, and resource parsing; merged-author behavior |
| [`test_disk_cache.py`](tests/test_disk_cache.py) | Atomic cache writes, cache disabling, cleanup, and concurrent writers |
| [`test_exploration_tools.py`](tests/test_exploration_tools.py) | Discovery, navigation, cache tools, author scope, and structured responses |
| [`test_greek_query_normalization.py`](tests/test_greek_query_normalization.py) | Unicode Greek, Beta Code, Scaife parameters, and search operators |
| [`test_limits_and_language.py`](tests/test_limits_and_language.py) | Result limits, paging bounds, and language aliases |
| [`test_packaging.py`](tests/test_packaging.py) | Metadata, dependencies, documentation assets, notebooks, and workflow expectations |
| [`test_scaife_urls.py`](tests/test_scaife_urls.py) | Safe URL construction and CTS URN percent encoding |
| [`test_shared_http_client.py`](tests/test_shared_http_client.py) | Connection reuse, event-loop changes, shutdown, and HTTP errors |
| [`test_xml_hardening.py`](tests/test_xml_hardening.py) | Safe XML parsing and rejection of entity-based XML attacks |

A regression fix should include a focused test that fails for the original
problem. Tests should assert observable behavior and cover failure paths and
boundary values as well as successful calls.

### Isolation from Perseus and Scaife

Routine tests do not depend on live upstream services. HTTP helpers are
monkeypatched with asynchronous test doubles, while representative CTS XML and
Scaife JSON are stored in test fixtures. This keeps CI deterministic when
catalogs change or an upstream service is unavailable, avoids unnecessary
traffic to public scholarly infrastructure, and makes malformed-response tests
safe.

Live read-only probes may be used during manual review for endpoint
compatibility or connection-lifecycle changes, but they supplement rather than
replace the automated suite.

### Async test cleanup

Several tests invoke tools with `asyncio.run()`, which creates a new event loop
for each call. The server uses a process-wide shared `httpx.AsyncClient`, so the
autouse fixture in [`tests/conftest.py`] closes and resets that client after every
test. Tests that manipulate shared client state must also leave it reset.

### Local test commands

Run the complete suite:

```bash
python -m pytest
```

Run a module or one test:

```bash
python -m pytest tests/test_disk_cache.py
python -m pytest tests/test_disk_cache.py::test_disk_cache_set_writes_readable_content
```

Show skipped tests, the slowest tests, and local variables on failure:

```bash
python -m pytest -ra --durations=10 -l
```

Disable metadata-cache reads and writes during a test run:

```bash
PERSEUS_MCP_DISABLE_CACHE=1 python -m pytest
```

PowerShell equivalent:

```powershell
$env:PERSEUS_MCP_DISABLE_CACHE = "1"
python -m pytest
```

### GitHub Actions test matrix

[`.github/workflows/tests.yml`](.github/workflows/tests.yml) installs the editable project with development
dependencies and runs `python -m pytest` on:

- Ubuntu and Windows;
- Python 3.11, 3.12, and 3.13.

The matrix uses `fail-fast: false`, so every platform/version job finishes even
when one fails. This makes version-specific and Windows-specific regressions
visible in one run. Documentation-only changes under `docs/**` are excluded
from the Python test workflow; exact event and branch filters remain defined in
the workflow file.

### Package validation

[`.github/workflows/package.yml`](.github/workflows/package.yml) checks that the repository produces a valid
source distribution and universal wheel. It installs Python 3.12, runs:

```bash
python -m build
python -m twine check dist/*
```

and uploads `dist/` as the `python-package` workflow artifact. The workflow is
path-filtered to package-relevant files and supports manual dispatch.

[`tests/test_packaging.py`](tests/test_packaging.py) complements this build by checking repository-level
expectations such as metadata, dependencies, documentation files, notebook
JSON, and workflow configuration. Both layers matter: metadata tests can pass
while an isolated build fails, and a package can build while required
repository assets are missing.

### Secret scanning

[`.github/workflows/secret-scan.yml`](.github/workflows/secret-scan.yml) rejects tracked OpenRouter keys matching:

```text
sk-or-v1-[A-Za-z0-9_-]{20,}
```

The workflow reports affected files without printing the matching secret. A
detected key must be removed and rotated; the check should never be bypassed.
This focused scan does not replace normal credential hygiene: do not commit
`.env` files, tokens, private MCP configuration, or notebook outputs containing
credentials.

### Code and dependency security

[`.github/workflows/codeql.yml`](.github/workflows/codeql.yml) analyzes both the Python source and GitHub
Actions workflows on pushes to `main` and `development`, on pull requests, and
weekly. Python analysis uses CodeQL's security-and-quality query suite, while
workflow analysis uses the security-extended suite. The workflow also supports
manual dispatch for configuration checks.

[`.github/workflows/dependency-review.yml`](.github/workflows/dependency-review.yml) runs on every pull request and fails
when a changed dependency introduces a known vulnerability of moderate or
higher severity. Dependabot checks both Python and GitHub Actions dependencies
weekly. Its default labels are intentionally used so update pull requests do
not depend on repository-specific labels being pre-created.

### Release and publication gates

[`.github/workflows/release.yml`](.github/workflows/release.yml) runs for `v*` tags or manual dispatch. For tag
runs it verifies that the tag equals `v<project.version>`, builds the wheel and
source archive, validates both with Twine, attaches them to a generated GitHub
release, and dispatches the PyPI workflow using the same tag.

[`.github/workflows/publish.yml`](.github/workflows/publish.yml) requires a tag reference, repeats the
tag/version check, rebuilds and revalidates the artifacts, and publishes through
PyPI trusted publishing. The protected `pypi` GitHub environment uses OIDC
(`id-token: write`), so no long-lived PyPI API token is stored.

Rebuilding during publication avoids trusting an unrelated workflow artifact,
while the repeated tag check prevents publishing from a branch or mismatched
release tag.

### Documentation deployment

[`.github/workflows/pages.yml`](.github/workflows/pages.yml) builds `docs/` with Jekyll and deploys the
generated artifact to GitHub Pages after documentation changes reach `main` or
`master`. This Pages site is intended primarily for end users; development and
test-strategy documentation lives in this repository README. Pull requests that
change the documentation or Pages workflow also build the site for validation,
without deploying it. Preview the generated site rather than opening
[`docs/index.html`](docs/index.html) directly: the homepage now shares the Jekyll layout used by
the other pages.

### Interpreting failures

- Failures on every matrix job usually indicate a general regression.
- A single Python-version failure suggests version-specific syntax,
  dependencies, or standard-library behavior.
- Windows-only failures commonly involve paths, permissions, read-only
  attributes, or event-loop lifecycle.
- A package failure with green pytest jobs usually concerns metadata,
  manifests, README rendering, or build isolation.
- A secret-scan failure requires credential removal and rotation.
- A release failure before publication commonly means the tag and
  `project.version` do not match.

Understand the failure before rerunning a job, and preserve useful workflow
logs or tracebacks in the pull request when the cause is not obvious.

Maintainer-level conventions for extending the suite are also kept beside the
tests in [`tests/testing.md`](tests/testing.md).


## Example notebooks

The `examples/` directory includes Jupyter notebooks that demonstrate both direct endpoint calls and MCP client usage with real Greek and Latin data:

- [`examples/00_install_and_run_perseus_mcp.ipynb`](examples/00_install_and_run_perseus_mcp.ipynb) — installation and launch guide covering PyPI, pip, uv, local repository development, MCP client configuration, verification, upgrades, and troubleshooting.
- [`examples/01_basic_cts_workflow.ipynb`](examples/01_basic_cts_workflow.ipynb) — minimal direct CTS requests.
- [`examples/02_search_and_navigation.ipynb`](examples/02_search_and_navigation.ipynb) — direct Scaife JSON search and CTS navigation from valid references.
- [`examples/03_mcp_connection_homer_iliad.ipynb`](examples/03_mcp_connection_homer_iliad.ipynb) — FastMCP client connection, Homer resource discovery, and *Iliad* Greek passage analysis.
- [`examples/04_mcp_greek_search_and_navigation.ipynb`](examples/04_mcp_greek_search_and_navigation.ipynb) — MCP Greek search with Unicode/Beta Code, valid references, and passage navigation.
- [`examples/05_mcp_all_tools.ipynb`](examples/05_mcp_all_tools.ipynb) — complete MCP tool catalog with descriptions and input schemas.
- [`examples/06_openrouter_llm_mcp_interaction.ipynb`](examples/06_openrouter_llm_mcp_interaction.ipynb) — optional OpenRouter LLM tool-calling loop over the local MCP tools, using OpenRouter's Free Models Router by default.
- [`examples/07_mcp_advanced_search_options.ipynb`](examples/07_mcp_advanced_search_options.ipynb) — MCP form/lemma search, Scaife operator queries, and author-scoped search examples.
- [`examples/08_mcp_cache_and_search_tools.ipynb`](examples/08_mcp_cache_and_search_tools.ipynb) — advanced demonstration of cache tools, paged references, scoped search, reader search, highlights, and Scaife metadata/text retrieval.
- [`examples/09_openrouter_philo_politeia_analysis.ipynb](examples/09_openrouter_philo_politeia_analysis.ipynb) — OpenRouter-assisted, evidence-first analysis of `πολιτεία` in Philo of Alexandria using scoped MCP search results and cited passages.
- [`examples/10_mcp_latin_augustine_workflow.ipynb`](examples/10_mcp_latin_augustine_workflow.ipynb) — Latin-language discovery, CTS navigation, passage retrieval, and a small text analysis using Augustine's *Epistulae* selections.

Run them after installing the project dependencies. The MCP notebooks use
FastMCP's in-process client transport and call the same tools exposed to
external MCP clients. The optional OpenRouter notebook also requires an
OpenRouter API key; the MCP server itself does not.
Notebook setup cells install notebook-only helpers such as `python-dotenv`
directly. Those helpers are not core runtime dependencies of `perseus-mcp`.

### Configure the OpenRouter API key

For `examples/06_openrouter_llm_mcp_interaction.ipynb` and
`examples/09_openrouter_philo_politeia_analysis.ipynb`, copy `.env.example` to
`.env` in the project root and replace the placeholder:

```dotenv
OPENROUTER_API_KEY=sk-or-v1-...
```

Get your API key at [openrouter.ai](https://openrouter.ai/settings/keys). See
[OpenRouter's API key documentation](https://openrouter.ai/docs/api-keys) for
authentication details.
The `.env` file is ignored by Git. You can also set `OPENROUTER_API_KEY` in your
environment or enter it securely when the notebook prompts.

Both OpenRouter notebooks default to `openrouter/free`. This router selects
among free models currently available on OpenRouter and filters for capabilities
required by the request, such as tool calling or structured output. It avoids
binding the examples to one free model that may later be removed or temporarily
unavailable. The tradeoff is reduced reproducibility: separate runs may use
different concrete models, so the notebooks record the resolved model returned
by OpenRouter. Set `OPENROUTER_MODEL` to a fixed model slug when exact model
selection matters.

Notebook `06_` can be saved and committed with its LLM and tool-call outputs so
they render on GitHub. Python variables and kernel memory are not stored in an
`.ipynb` file, and the notebook does not print the API key. Before committing a
credentialed run, review the visible outputs and scan for a full OpenRouter key:

```bash
rg "sk-or-v1-[A-Za-z0-9_-]{20,}" examples/06_openrouter_llm_mcp_interaction.ipynb
```

The command should produce no output. It does not match the documented
`sk-or-v1-...` placeholder.

## Using with any MCP-capable LLM client

This project does not require a specific LLM. Configure your client to launch the local MCP server with:

```bash
uv --directory /full/path/to/Perseus-mcp run perseus-mcp
```

Most MCP clients need the same pieces: server name `perseus`, command `uv`, args `--directory /full/path/to/Perseus-mcp run perseus-mcp`, and an empty environment unless you have local customizations. See `docs/enduser.md` for generic client guidance and `docs/architecture.md` for the architecture choices, including why FastMCP is used.

### Claude Desktop and Claude Code

The server runs with Claude over stdio, with no OpenRouter or API key required (OpenRouter is only needed for the optional demo client).

**Claude Desktop** — add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "perseus": {
      "command": "uv",
      "args": ["--directory", "/full/path/to/Perseus-mcp", "run", "--locked", "perseus-mcp"]
    }
  }
}
```

Restart Claude Desktop; the Perseus tools appear in the tools list.

**Claude Code** — one line:

```bash
claude mcp add perseus -- uv --directory /full/path/to/Perseus-mcp run perseus-mcp
```

The MCP tool-contract test verifies registration of all 24 tools. Stdio and live-call smoke tests have also exercised `search_perseus` and `list_text_groups`.

## Build a PyPI distribution

Install the development dependencies, then build and validate both distribution
formats:

```bash
python -m pip install -e ".[dev]"
python -m build
python -m twine check dist/*
```

The build creates a wheel and source archive under `dist/`. Test the wheel in a
clean virtual environment before publishing. Upload to TestPyPI first:

```bash
python -m twine upload --repository testpypi dist/*
```

After verifying installation from TestPyPI, upload the same artifacts to PyPI:

```bash
python -m twine upload dist/*
```

PyPI does not allow replacing an existing release. Update `project.version` in
`pyproject.toml`, rebuild from a clean `dist/` directory, and publish each
version only once. The package build workflow also builds and checks artifacts
in CI without publishing them.

The workflows reject a tag such as `v1.2.4` when `project.version` is still
`1.2.3`. PyPI versions are immutable, so increment the version before retrying
a release that was already uploaded.

## Contributing and reporting issues

Bug reports, documentation fixes, focused feature requests, and pull requests
are welcome. Please report problems through the GitHub issue tracker and include
the command, Python version, MCP client, tool arguments, traceback, and any
relevant CTS URN or Greek search query when possible.

See `docs/contributing.md` for contribution guidance.

## AI-Assisted Development and Human Accountability

This project was created with assistance from OpenAI Codex and Claude. The human
maintainer remains responsible for reviewing, testing, and accepting all code
and documentation changes.

## License

This project is released under the MIT License. See [`LICENSE`](LICENSE) for details.
