# Agent Reach — Claude Code plugin

The Agent Reach routing skill, packaged as a [Claude Code plugin](https://code.claude.com/docs/en/plugins)
so it installs with one command instead of a manual copy into `~/.claude/skills/`.

## Install

```
/plugin marketplace add Panniantong/agent-reach
/plugin install agent-reach@agent-reach
```

Local checkout, for testing changes before they ship:

```
/plugin marketplace add ./path/to/agent-reach
/plugin install agent-reach@agent-reach
```

## What's in the box

| Component | What it does |
|---|---|
| `skills/agent-reach/` | The routing skill: which backend serves each of the 15 platforms, the command for each, and the retry chain when one fails. Same content as `agent-reach skill --install` writes. |
| `.mcp.json` | Exa web search over MCP (`https://mcp.exa.ai/mcp`) — free, no API key. |

## What it does *not* do

**The plugin ships the skill, not the tools.** Reading Twitter, Reddit, Bilibili,
XiaoHongShu and friends still needs the upstream CLIs on your machine, and those
come from the installer:

```bash
pipx install https://github.com/Panniantong/agent-reach/archive/main.zip
agent-reach install --env=auto           # read-only check
agent-reach install --env=auto --system  # after you approve system changes
agent-reach doctor                       # what works, what's missing, how to fix it
```

Without that step the skill still loads and Exa search still works, but the skill's
platform commands have nothing to call. `agent-reach doctor --json` is the source of
truth for which backend is live right now.

Order doesn't matter — install the plugin first or the CLI first.

## Notes

- **Exa is a third-party remote service.** Enabling this plugin connects Claude Code
  to `mcp.exa.ai`, and search queries go there. Disable the server in `/mcp` if you
  don't want it; the skill works without it.
- **The skill is Chinese by default**, matching `agent-reach skill --install`. Every
  file in `references/` is Chinese, so the English `SKILL_en.md` would route the agent
  into Chinese docs anyway. The skill's `description` carries English trigger phrases,
  so it fires on English requests.
- **Already installed the skill via the CLI?** You'll have two copies — the plugin's and
  `~/.claude/skills/agent-reach/`. Run `agent-reach skill --uninstall` to drop the
  hand-installed one and let the plugin own it.

## Maintaining

`agent_reach/skill/` is the single source of truth. After editing the skill or bumping
`__version__`, regenerate this directory:

```bash
python scripts/sync_plugin.py          # from the repo root
python scripts/sync_plugin.py --check  # what CI and tests/test_plugin.py run
```
