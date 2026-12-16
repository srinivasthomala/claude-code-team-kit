#!/usr/bin/env python3
"""Build the Claude Code plugin in plugin/ from the kit's own files.

The files in .claude/, mcp_servers/, templates/ and .github/ are the source of truth. This
script copies them into plugin/ and writes the plugin's hooks.json, .mcp.json and the
permission templates. Run it after changing any of them; the tests fail if plugin/ is stale.

    python scripts/build_plugin.py           # rebuild plugin/
    python scripts/build_plugin.py --check   # exit 1 if plugin/ is out of date
"""

import json
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
PLUGIN = KIT / "plugin"

COPIES = {
    "agents/pr-reviewer.md": ".claude/agents/pr-reviewer.md",
    "agents/test-writer.md": ".claude/agents/test-writer.md",
    "agents/release-helper.md": ".claude/agents/release-helper.md",
    "agents/ticket-triager.md": ".claude/agents/ticket-triager.md",
    "hooks/guard.py": ".claude/hooks/guard.py",
    "hooks/format_after_edit.py": ".claude/hooks/format_after_edit.py",
    "mcp_servers/__init__.py": "mcp_servers/__init__.py",
    "mcp_servers/ci_status/__init__.py": "mcp_servers/ci_status/__init__.py",
    "mcp_servers/ci_status/github.py": "mcp_servers/ci_status/github.py",
    "mcp_servers/ci_status/server.py": "mcp_servers/ci_status/server.py",
    "mcp_servers/ci_status/launch.py": "mcp_servers/ci_status/launch.py",
    "templates/python/CLAUDE.md": "templates/python/CLAUDE.md",
    "templates/python/ci.yml": "templates/python/ci.yml",
    "templates/node/CLAUDE.md": "templates/node/CLAUDE.md",
    "templates/node/ci.yml": "templates/node/ci.yml",
    "templates/github/claude-review.yml": ".github/workflows/claude-review.yml",
    "templates/github/ci-failure-slack.yml": ".github/workflows/ci-failure-slack.yml",
    "templates/github/ci_failure_slack.py": ".github/scripts/ci_failure_slack.py",
}

SETTINGS = {"python": ".claude/settings.json", "node": "templates/node/settings.json"}
HOOK_COMMAND = 'python3 "${CLAUDE_PLUGIN_ROOT}/hooks/%s"'


def to_json(data: dict) -> bytes:
    return (json.dumps(data, indent=2) + "\n").encode()


def generated() -> dict[str, bytes]:
    """Every file under plugin/ that this script owns, with its expected content."""
    # Line endings are normalized to LF (as git stores them), so Windows checkouts compare equal.
    out = {dest: (KIT / src).read_bytes().replace(b"\r\n", b"\n") for dest, src in COPIES.items()}

    # Hooks: same events and matchers as the kit's settings.json, pointed at the plugin copies.
    hooks = json.loads((KIT / ".claude/settings.json").read_text())["hooks"]
    for groups in hooks.values():
        for group in groups:
            for hook in group["hooks"]:
                script = hook["command"].rsplit("/", 1)[1].rstrip('"')
                hook["command"] = HOOK_COMMAND % script
    out["hooks/hooks.json"] = to_json({"hooks": hooks})

    servers = json.loads((KIT / ".mcp.json").read_text())["mcpServers"]
    # The plugin starts the server through launch.py, which installs its packages on first use.
    servers["ci-status"]["args"] = ["${CLAUDE_PLUGIN_ROOT}/mcp_servers/ci_status/launch.py"]
    servers["ci-status"]["env"] = {"TEAM_KIT_DATA": "${CLAUDE_PLUGIN_DATA}"}
    out[".mcp.json"] = to_json({"mcpServers": servers})

    # Plugins cannot ship permissions, so /team-kit:setup merges these into the repo's settings.
    for stack, path in SETTINGS.items():
        settings = json.loads((KIT / path).read_text())
        out[f"templates/{stack}/permissions.json"] = to_json({"permissions": settings["permissions"]})
    return out


def main() -> int:
    check = "--check" in sys.argv
    stale = []
    for rel, content in generated().items():
        dest = PLUGIN / rel
        if dest.is_file() and dest.read_bytes().replace(b"\r\n", b"\n") == content:
            continue
        stale.append(rel)
        if not check:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
    if check and stale:
        print("plugin/ is out of date. Run: python scripts/build_plugin.py\n  " + "\n  ".join(stale))
        return 1
    print(f"{'Updated' if stale else 'Up to date'}: {len(stale)} file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
