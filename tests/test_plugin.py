# -*- coding: utf-8 -*-
"""Tests for the Claude Code plugin bundled at plugins/agent-reach/."""

import importlib.util
import json
import re
from pathlib import Path

import pytest

from agent_reach import __version__

ROOT = Path(__file__).resolve().parent.parent
MARKETPLACE = ROOT / ".claude-plugin" / "marketplace.json"
PLUGIN_DIR = ROOT / "plugins" / "agent-reach"
PLUGIN_MANIFEST = PLUGIN_DIR / ".claude-plugin" / "plugin.json"
MCP_CONFIG = PLUGIN_DIR / ".mcp.json"
SKILL_SRC = ROOT / "agent_reach" / "skill"
SKILL_DST = PLUGIN_DIR / "skills" / "agent-reach"

KEBAB_CASE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def sync_plugin():
    """Import scripts/sync_plugin.py, which is a script rather than a module."""
    spec = importlib.util.spec_from_file_location(
        "sync_plugin", ROOT / "scripts" / "sync_plugin.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestMarketplace:
    def test_required_fields(self):
        marketplace = load_json(MARKETPLACE)
        assert KEBAB_CASE.match(marketplace["name"])
        assert marketplace["owner"]["name"]
        assert marketplace["plugins"]

    def test_plugin_sources_resolve(self):
        """Relative sources resolve against the marketplace root, not .claude-plugin/."""
        for entry in load_json(MARKETPLACE)["plugins"]:
            source = entry["source"]
            assert isinstance(source, str) and source.startswith("./"), source
            assert ".." not in source
            assert (ROOT / source).is_dir(), f"missing plugin directory: {source}"

    def test_entry_matches_plugin_manifest(self):
        entry = next(
            item for item in load_json(MARKETPLACE)["plugins"] if item["name"] == "agent-reach"
        )
        manifest = load_json(PLUGIN_MANIFEST)
        assert entry["version"] == manifest["version"]
        assert entry["license"] == manifest["license"]

    def test_no_component_fields_conflict_with_manifest(self):
        """Marketplace entries declaring components need strict:false to load."""
        component_fields = {"skills", "commands", "agents", "hooks", "mcpServers", "lspServers"}
        for entry in load_json(MARKETPLACE)["plugins"]:
            declared = component_fields & entry.keys()
            assert not declared, f"{entry['name']} declares {declared} outside plugin.json"


class TestPluginManifest:
    def test_name_and_version(self):
        manifest = load_json(PLUGIN_MANIFEST)
        assert KEBAB_CASE.match(manifest["name"])
        assert manifest["version"] == __version__

    def test_manifest_lives_beside_default_component_dirs(self):
        """Only .claude-plugin/ holds the manifest; components sit at plugin root."""
        assert PLUGIN_MANIFEST.parent.name == ".claude-plugin"
        assert not (PLUGIN_MANIFEST.parent / "skills").exists()
        assert SKILL_DST.is_dir()


class TestBundledMcpServers:
    def test_exa_matches_mcporter_config(self):
        """The plugin and the mcporter installer must point at the same Exa endpoint."""
        exa = load_json(MCP_CONFIG)["mcpServers"]["exa"]
        mcporter = load_json(ROOT / "config" / "mcporter.json")
        assert exa["type"] == "http"
        assert exa["url"] == mcporter["mcpServers"]["exa"]["baseUrl"]

    def test_only_remote_servers_are_bundled(self):
        """A bundled stdio command would break unless agent-reach is already on PATH."""
        for name, server in load_json(MCP_CONFIG)["mcpServers"].items():
            assert "command" not in server, f"{name} bundles a local command"
            assert server["url"].startswith("https://"), name


class TestSkillCopy:
    def test_skill_matches_source(self):
        assert SKILL_DST.joinpath("SKILL.md").read_text(encoding="utf-8") == (
            SKILL_SRC / "SKILL.md"
        ).read_text(encoding="utf-8")

    def test_references_match_source(self):
        source = {path.name: path.read_text(encoding="utf-8") for path in
                  (SKILL_SRC / "references").glob("*.md")}
        copied = {path.name: path.read_text(encoding="utf-8") for path in
                  (SKILL_DST / "references").glob("*.md")}
        assert copied == source

    def test_frontmatter_name_is_stable(self):
        """Without a frontmatter name, Claude Code falls back to the install dir name,
        which is a version string that changes on every plugin update."""
        head = SKILL_DST.joinpath("SKILL.md").read_text(encoding="utf-8").split("---")[1]
        assert re.search(r"^name:\s*agent-reach\s*$", head, re.MULTILINE)

    def test_no_drift(self, sync_plugin):
        assert sync_plugin.collect_drift(__version__) == []
