#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Regenerate the Claude Code plugin from the packaged skill source.

``agent_reach/skill/`` is the single source of truth for the skill. The plugin
under ``plugins/agent-reach/`` ships a copy of it because Claude Code installs
plugins by cloning the repo, not by running ``agent-reach skill --install``.

Run after touching the skill or bumping ``__version__``::

    python scripts/sync_plugin.py

CI and ``tests/test_plugin.py`` run the drift check instead::

    python scripts/sync_plugin.py --check
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SKILL_SRC = ROOT / "agent_reach" / "skill"
PLUGIN_DIR = ROOT / "plugins" / "agent-reach"
SKILL_DST = PLUGIN_DIR / "skills" / "agent-reach"
PLUGIN_MANIFEST = PLUGIN_DIR / ".claude-plugin" / "plugin.json"
MARKETPLACE_MANIFEST = ROOT / ".claude-plugin" / "marketplace.json"

# The plugin ships the default locale. `SKILL_en.md` stays CLI-only: every file
# in references/ is Chinese, so an English SKILL.md would route the agent into
# Chinese docs anyway.
SKILL_ENTRYPOINT = "SKILL.md"


def read_version() -> str:
    """Read ``__version__`` without importing the package (needs no deps)."""
    source = (ROOT / "agent_reach" / "__init__.py").read_text(encoding="utf-8")
    match = re.search(r'^__version__\s*=\s*"([^"]+)"', source, re.MULTILINE)
    if not match:
        raise SystemExit("Could not find __version__ in agent_reach/__init__.py")
    return match.group(1)


def planned_skill_files() -> dict[Path, str]:
    """Map each generated skill path to the content it must hold."""
    planned = {SKILL_DST / "SKILL.md": (SKILL_SRC / SKILL_ENTRYPOINT).read_text(encoding="utf-8")}
    for reference in sorted((SKILL_SRC / "references").glob("*.md")):
        planned[SKILL_DST / "references" / reference.name] = reference.read_text(encoding="utf-8")
    return planned


def existing_skill_files() -> set[Path]:
    return {path for path in SKILL_DST.rglob("*") if path.is_file()}


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # newline="\n" keeps the checked-in copy byte-identical on Windows.
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(content)


def _stamped_manifests(version: str) -> dict[Path, str]:
    """Return the manifests with ``version`` applied, serialized."""
    plugin = json.loads(PLUGIN_MANIFEST.read_text(encoding="utf-8"))
    plugin["version"] = version

    marketplace = json.loads(MARKETPLACE_MANIFEST.read_text(encoding="utf-8"))
    for entry in marketplace["plugins"]:
        if entry["name"] == plugin["name"]:
            entry["version"] = version

    return {
        PLUGIN_MANIFEST: json.dumps(plugin, indent=2, ensure_ascii=False) + "\n",
        MARKETPLACE_MANIFEST: json.dumps(marketplace, indent=2, ensure_ascii=False) + "\n",
    }


def collect_drift(version: str) -> list[str]:
    """Describe every file whose on-disk content differs from the plan."""
    drift: list[str] = []
    planned = planned_skill_files()

    for path, content in planned.items():
        if not path.is_file():
            drift.append(f"missing: {path.relative_to(ROOT).as_posix()}")
        elif path.read_text(encoding="utf-8") != content:
            drift.append(f"stale: {path.relative_to(ROOT).as_posix()}")

    for path in sorted(existing_skill_files() - set(planned)):
        drift.append(f"orphaned: {path.relative_to(ROOT).as_posix()}")

    for path, content in _stamped_manifests(version).items():
        if path.read_text(encoding="utf-8") != content:
            drift.append(f"version not stamped: {path.relative_to(ROOT).as_posix()}")

    return drift


def sync(version: str) -> None:
    planned = planned_skill_files()
    for path in sorted(existing_skill_files() - set(planned)):
        path.unlink()
    for path, content in planned.items():
        _write(path, content)
    for path, content in _stamped_manifests(version).items():
        _write(path, content)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Report drift and exit non-zero instead of writing files",
    )
    args = parser.parse_args()

    version = read_version()
    drift = collect_drift(version)

    if args.check:
        if drift:
            print("Plugin is out of sync with agent_reach/skill/:")
            for item in drift:
                print(f"  - {item}")
            print("\nRun: python scripts/sync_plugin.py")
            return 1
        print(f"Plugin is in sync (v{version})")
        return 0

    sync(version)
    if drift:
        print(f"Synced plugin to v{version}:")
        for item in drift:
            print(f"  - {item}")
    else:
        print(f"Plugin already in sync (v{version})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
