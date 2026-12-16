#!/usr/bin/env python3
"""PreToolUse guardrail: blocks secret access and dangerous commands before they run.

Claude Code sends the pending tool call as JSON on stdin. This script answers with a
permission decision on stdout:
  deny -> the call is blocked and Claude is told why
  ask  -> the user must approve it in the permission prompt
  (no output) -> normal permission rules apply

Edit the lists below to fit your team. Tests: tests/test_hooks.py.
"""

import json
import re
import sys
from pathlib import PurePath

# Files nobody should read or change through Claude. Example/template files stay allowed.
SECRET_NAME = re.compile(
    r"(^\.env(\..+)?$|\.pem$|\.key$|\.p12$|\.pfx$|^id_(rsa|ed25519|ecdsa)$|^credentials(\..+)?$"
    r"|^secrets?\.(json|ya?ml|toml)$|^\.npmrc$|^\.pypirc$|^\.netrc$)",
    re.IGNORECASE,
)
SAFE_NAME = re.compile(r"\.(example|sample|template|dist)$", re.IGNORECASE)

# Paths where changes need a human's approval first.
ASK_PATHS = re.compile(r"(^|/)\.github/workflows/|(^|/)\.claude/(settings\.json|hooks/)")

# Shell commands that are never allowed.
DENY_COMMANDS = [
    (r"\bgit\s+push\b[^|;&]*\s(--force(?!-with-lease)|-f\b)", "force-push rewrites shared history"),
    (r"\bgit\s+push\b[^|;&]*\s(origin\s+)?(HEAD:)?(main|master)\b", "push to main/master; open a pull request"),
    (
        r"\brm\s+(-[a-z]*r[a-z]*f|-[a-z]*f[a-z]*r)[a-z]*\s+(/|~|\$HOME|\*|\.)(\s|$)",
        "recursive delete of a root, home or whole folder",
    ),
    (r"\b(curl|wget)\b[^|]*\|\s*(sudo\s+)?(ba|z)?sh\b", "piping a download straight into a shell"),
    (r"\bgit\s+(commit|push)\b.*--no-verify", "skipping git hooks"),
    (r"\b(drop\s+(table|database)|truncate\s+table)\b", "destructive SQL"),
]

# Shell commands that need a human's approval.
ASK_COMMANDS = [
    (r"\bgit\s+reset\s+--hard\b", "discards uncommitted work"),
    (r"\bgit\s+clean\s+-[a-z]*f", "deletes untracked files"),
    (r"\bgit\s+(rebase|filter-branch)\b", "rewrites history"),
    (r"\b(npm|pnpm|yarn)\s+publish\b|\btwine\s+upload\b", "publishes a package"),
    (r"\b(terraform|tofu)\s+(apply|destroy)\b|\bkubectl\s+(apply|delete)\b", "changes real infrastructure"),
]

# Words in a shell command that mean it touches a secret file.
SECRET_IN_COMMAND = re.compile(
    r"(^|[\s/'\"=<>])(\.env(\.(?!example|sample|template)[\w.-]+)?|id_rsa|id_ed25519|[\w.-]+\.pem|\.npmrc|\.pypirc)"
    r"(?=$|[\s'\";|&)>])",
    re.IGNORECASE,
)


def decide(event: dict) -> tuple[str, str] | None:
    tool = event.get("tool_name", "")
    data = event.get("tool_input") or {}

    if tool == "Bash":
        command = data.get("command", "")
        for pattern, why in DENY_COMMANDS:
            if re.search(pattern, command, re.IGNORECASE):
                return "deny", f"Blocked by team guardrail: {why}."
        if SECRET_IN_COMMAND.search(command):
            return "deny", "Blocked by team guardrail: this command touches a secrets file. Ask a human."
        for pattern, why in ASK_COMMANDS:
            if re.search(pattern, command, re.IGNORECASE):
                return "ask", f"Team guardrail: this {why}. Needs your approval."
        return None

    path = data.get("file_path") or data.get("notebook_path") or data.get("path") or ""
    if not path:
        return None
    normalized = path.replace("\\", "/")
    name = PurePath(normalized).name
    if SECRET_NAME.search(name) and not SAFE_NAME.search(name):
        return "deny", f"Blocked by team guardrail: {name} may contain secrets. Ask a human."
    if tool in {"Edit", "Write", "MultiEdit", "NotebookEdit"} and ASK_PATHS.search(normalized):
        return "ask", "Team guardrail: changes to CI workflows or Claude settings need your approval."
    return None


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        return  # never break Claude Code on bad input
    result = decide(event)
    if result:
        decision, reason = result
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": decision,
                        "permissionDecisionReason": reason,
                    }
                }
            )
        )


if __name__ == "__main__":
    main()
