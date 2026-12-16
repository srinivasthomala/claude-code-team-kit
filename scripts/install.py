#!/usr/bin/env python3
"""Copy the Claude Code team kit into another repository.

    python scripts/install.py /path/to/your-repo                        # see what would be copied
    python scripts/install.py /path/to/your-repo --apply                # copy it (Python repo)
    python scripts/install.py /path/to/your-repo --stack node --apply   # Node/TypeScript repo

Never overwrites your files. If a file already exists, the kit's version is written next
to it as <name>.kit<ext> for you to merge by hand. Uses only the standard library.
"""

import argparse
import json
import shutil
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent

# (source in the kit, destination in the target repo). {stack} is python or node.
FILES = [
    ("templates/{stack}/CLAUDE.md", "CLAUDE.md"),
    (".claude/agents/pr-reviewer.md", ".claude/agents/pr-reviewer.md"),
    (".claude/agents/test-writer.md", ".claude/agents/test-writer.md"),
    (".claude/agents/release-helper.md", ".claude/agents/release-helper.md"),
    (".claude/agents/ticket-triager.md", ".claude/agents/ticket-triager.md"),
    (".claude/hooks/guard.py", ".claude/hooks/guard.py"),
    (".claude/hooks/format_after_edit.py", ".claude/hooks/format_after_edit.py"),
    ("{settings}", ".claude/settings.json"),
    (".github/workflows/claude-review.yml", ".github/workflows/claude-review.yml"),
    (".github/workflows/ci-failure-slack.yml", ".github/workflows/ci-failure-slack.yml"),
    (".github/scripts/ci_failure_slack.py", ".github/scripts/ci_failure_slack.py"),
    ("mcp_servers/__init__.py", "mcp_servers/__init__.py"),
    ("mcp_servers/ci_status/__init__.py", "mcp_servers/ci_status/__init__.py"),
    ("mcp_servers/ci_status/github.py", "mcp_servers/ci_status/github.py"),
    ("mcp_servers/ci_status/server.py", "mcp_servers/ci_status/server.py"),
]
SETTINGS = {"python": ".claude/settings.json", "node": "templates/node/settings.json"}


def files_for(stack: str) -> list[tuple[str, str]]:
    return [(src.format(stack=stack, settings=SETTINGS[stack]), dest) for src, dest in FILES]


SECRET_PATTERNS = [".env", ".env.*", "*.pem", "*.key"]
KEEP_EXAMPLE = "!.env.example"  # must come after .env.*: in .gitignore the last matching line wins


def ignore_secrets(target: Path, apply: bool) -> str:
    """Add the secret-file patterns that .gitignore is missing. Never removes a line."""
    dest = target / ".gitignore"
    text = dest.read_text() if dest.exists() else ""
    present = {line.strip() for line in text.splitlines()}
    missing = [p for p in SECRET_PATTERNS if p not in present]
    if not missing:
        return "same   .gitignore (already ignores secret files)"
    if apply:
        # The exception is always re-added last, even if the file already has it higher up.
        block = "\n# Secrets (added by team-kit)\n" + "\n".join([*missing, KEEP_EXAMPLE]) + "\n"
        dest.write_text(text + ("" if not text or text.endswith("\n") else "\n") + block)
    return f"{'merge ' if text else 'create'} .gitignore (ignores {', '.join(missing)})"


def side_path(dest: Path) -> Path:
    return dest.with_name(f"{dest.stem}.kit{dest.suffix}")


def merge_mcp_json(target: Path, apply: bool) -> str:
    kit_servers = json.loads((KIT / ".mcp.json").read_text())["mcpServers"]
    dest = target / ".mcp.json"
    if not dest.exists():
        if apply:
            dest.write_text(json.dumps({"mcpServers": kit_servers}, indent=2) + "\n")
        return "create .mcp.json"
    data = json.loads(dest.read_text())
    servers = data.setdefault("mcpServers", {})
    if "ci-status" in servers:
        return "skip   .mcp.json (already has ci-status)"
    servers.update(kit_servers)
    if apply:
        dest.write_text(json.dumps(data, indent=2) + "\n")
    return "merge  .mcp.json (adds ci-status)"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", type=Path, help="path to the repository to set up")
    parser.add_argument("--apply", action="store_true", help="copy files (default is a dry run)")
    parser.add_argument("--stack", choices=sorted(SETTINGS), default="python", help="your repo's language")
    args = parser.parse_args()

    target = args.target.resolve()
    if not (target / ".git").exists():
        sys.exit(f"{target} is not a git repository (no .git folder).")
    if target == KIT:
        sys.exit("Target is the kit itself.")

    print(f"{'Installing into' if args.apply else 'Dry run for'} {target} ({args.stack})\n")
    side_files = []
    for src, rel in files_for(args.stack):
        dest = target / rel
        if dest.exists():
            if dest.read_bytes() == (KIT / src).read_bytes():
                print(f"same   {rel}")
                continue
            dest = side_path(dest)
            side_files.append(dest.relative_to(target))
            action = "side  "
        else:
            action = "create"
        print(f"{action} {dest.relative_to(target)}")
        if args.apply:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(KIT / src, dest)
    print(merge_mcp_json(target, args.apply))
    print(ignore_secrets(target, args.apply))

    if not args.apply:
        print("\nNothing was changed. Run again with --apply to copy.")
        return
    print("\nDone. Next steps:")
    print("  1. Fill in CLAUDE.md for your repo (commands, rules, never-do list).")
    if side_files:
        print("  2. Merge these by hand, then delete them:")
        for f in side_files:
            print(f"       {f}")
    if args.stack == "node":
        print("  3. pip install 'mcp>=2.3,<3'   (for the ci-status server; hooks need only Python 3.11+)")
        print("     npm i -D eslint prettier     (if not installed: the format hook uses them)")
    else:
        print("  3. pip install 'mcp>=2.3,<3' ruff   (for the ci-status server and the format hook)")
    print("  4. Add the ANTHROPIC_API_KEY secret in GitHub for the review workflow.")
    print("     For CI failure alerts, add SLACK_WEBHOOK_URL too, and set `workflows:` in")
    print("     .github/workflows/ci-failure-slack.yml to your CI workflow's name.")
    if not (target / ".github" / "workflows").is_dir() or not any((target / ".github" / "workflows").glob("*.y*ml")):
        print(f"     No CI yet? Start from templates/{args.stack}/ci.yml in the kit.")
    print("  5. Open Claude Code in the repo, accept the trust prompt, run /agents and /hooks to check.")


if __name__ == "__main__":
    main()
