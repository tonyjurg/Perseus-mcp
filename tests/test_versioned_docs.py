"""Check historical API discovery and version-selector destinations."""

import json
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError

import pytest

from scripts import build_api_docs as docs


def test_release_selector_uses_published_releases_across_all_pages(monkeypatch):
    """Drafts and unpublished test tags never appear; published prereleases do."""
    requests = []
    draft = {"draft": True, "published_at": None, "tag_name": "v1_1_0"}
    pages = [
        [draft] * 99
        + [{"draft": False, "published_at": "2026-06-01", "tag_name": "v1.0.2"}],
        [
            {"draft": False, "published_at": "2026-11-12", "tag_name": "v1.1.0"},
            {
                "draft": False,
                "published_at": "2026-11-13",
                "tag_name": "v1.2.0rc1",
                "prerelease": True,
            },
            {"draft": False, "published_at": None, "tag_name": "unpublished"},
        ],
    ]

    def response(request, timeout):
        """Return two GitHub pages without using the network."""
        requests.append(request)
        assert timeout == 30
        return BytesIO(json.dumps(pages[len(requests) - 1]).encode())

    monkeypatch.setenv("GH_TOKEN", "test-token")
    monkeypatch.setattr(docs, "urlopen", response)
    assert docs.published_release_tags() == ["v1.2.0rc1", "v1.1.0", "v1.0.2"]
    assert requests[0].full_url.endswith("page=1")
    assert requests[1].full_url.endswith("page=2")
    assert requests[0].get_header("Authorization") == "Bearer test-token"


def test_release_lookup_failure_does_not_fall_back_to_all_tags(monkeypatch):
    """An unavailable release catalog must fail instead of publishing test tags."""

    def unavailable(request, timeout):
        """Simulate a GitHub API rate limit."""
        raise HTTPError(request.full_url, 403, "rate limited", {}, None)

    monkeypatch.setattr(docs, "urlopen", unavailable)
    with pytest.raises(HTTPError):
        docs.published_release_tags()


def test_tag_directories_are_safe_and_distinct():
    """Ordinary release URLs stay readable; unusual tags cannot traverse paths."""
    assert docs.tag_directory("v1.0.2") == "v1.0.2"
    unusual = ["../release", "release/candidate", "release-candidate", "CURRENT"]
    paths = [docs.tag_directory(tag) for tag in unusual]
    assert len(set(paths)) == len(paths)
    assert all("/" not in path and ".." not in path for path in paths)


def test_historical_reference_uses_only_that_revisions_definitions(tmp_path):
    """A monolithic tag must not acquire today's modules or imported API members."""
    package = tmp_path / "src/perseus_mcp"
    package.mkdir(parents=True)
    (package / "server.py").write_text(
        'from fastmcp import FastMCP\n\nasync def old_tool(urn):\n    """Old API."""\n',
        encoding="utf-8",
    )
    reference = docs.module_reference(tmp_path)
    assert ".. automodule:: perseus_mcp.server" in reference
    assert ":members: old_tool" in reference
    assert "FastMCP" not in reference
    assert "perseus_mcp.tools" not in reference


def test_selector_links_resolve_from_current_and_tagged_static_directories(
    tmp_path, monkeypatch
):
    """Switching versions works from nested pages and on a local file preview."""
    current = tmp_path / "api"
    tagged = current / "versions/v1.0.2"
    entries = [
        {"label": "Current (main)", "output": current},
        {"label": "v1.0.2", "output": tagged},
    ]
    calls = []
    monkeypatch.setattr(
        docs.subprocess, "run", lambda *args, **kwargs: calls.append(kwargs)
    )
    for output in (current, tagged):
        docs.build(
            tmp_path, tmp_path / "docs", output, Path("python"), "selected", entries
        )
        env = calls[-1]["env"]
        assert env["PERSEUS_DOCS_SOURCE"] == str(tmp_path)
        assert env["PERSEUS_DOCS_VERSION"] == "selected"
        choices = json.loads(env["PERSEUS_DOCS_VERSIONS"])
        for choice, entry in zip(choices, entries, strict=True):
            assert choice["label"] == entry["label"]
            assert (output / "_static" / choice["relative_url"]).resolve() == (
                entry["output"] / "index.html"
            ).resolve()


def test_rendered_selector_must_exist_and_target_built_pages(tmp_path):
    """A theme override hiding the menu or a missing release must fail the build."""
    current = tmp_path / "api"
    tagged = current / "versions/v1.0.2"
    tagged.mkdir(parents=True)
    page = current / "index.html"
    page.write_text("<h1>API</h1>", encoding="utf-8")
    entries = [{"output": current}, {"output": tagged}]
    with pytest.raises(RuntimeError, match="Broken version selector"):
        docs.verify_selector(page, entries, current)
    page.write_text(
        '<select><option value="index.html" selected>Current</option>'
        '<option value="versions/v1.0.2/index.html">v1.0.2</option></select>',
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match="Broken version selector"):
        docs.verify_selector(page, entries, current)
    (tagged / "index.html").write_text("tagged", encoding="utf-8")
    docs.verify_selector(page, entries, current)


def test_current_tool_reference_requires_every_public_tool(tmp_path):
    """The docs build fails if a public tool is absent from its family page."""
    tools = tmp_path / "src/perseus_mcp/tools"
    tools.mkdir(parents=True)
    (tools / "example.py").write_text(
        "async def public_tool(): ...\nasync def _helper(): ...\n",
        encoding="utf-8",
    )
    output = tmp_path / "api"
    output.mkdir()
    page = output / "tools_example.html"
    page.write_text("<h1>Tools</h1>", encoding="utf-8")
    with pytest.raises(RuntimeError, match="perseus_mcp.tools.example.public_tool"):
        docs.verify_current_tools(tmp_path, output)
    page.write_text(
        '<dt id="perseus_mcp.tools.example.public_tool">Public tool</dt>',
        encoding="utf-8",
    )
    docs.verify_current_tools(tmp_path, output)
