#!/usr/bin/env python3
"""PostToolUse hook: formats and lints each file right after Claude edits it.

Python files: ruff format + ruff check. JavaScript/TypeScript/CSS/JSON/Markdown files:
Prettier, if the project has it installed (node_modules/.bin/prettier). Other languages
can be added the same way.

Formatting is fixed silently. Lint errors that cannot be auto-fixed are sent back to
Claude (exit code 2), so it fixes them in the same turn instead of a reviewer later.
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path


def ruff_command() -> list[str] | None:
    if exe := shutil.which("ruff"):
        return [exe]
    try:
        subprocess.run([sys.executable, "-m", "ruff", "--version"], capture_output=True, check=True)
        return [sys.executable, "-m", "ruff"]
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


PRETTIER_SUFFIXES = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".css", ".scss", ".json", ".md", ".yml", ".yaml"}


def prettier(path: Path) -> None:
    for folder in [path.parent, *path.parents]:
        for name in ("prettier.cmd", "prettier"):
            exe = folder / "node_modules" / ".bin" / name
            if exe.is_file():
                subprocess.run([str(exe), "--write", "--log-level", "warn", str(path)], capture_output=True)
                return


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        return
    path = (event.get("tool_input") or {}).get("file_path", "")
    if not path or not Path(path).is_file():
        return
    if Path(path).suffix.lower() in PRETTIER_SUFFIXES:
        prettier(Path(path))
        return
    if not path.endswith(".py"):
        return
    ruff = ruff_command()
    if ruff is None:
        return  # ruff not installed: skip rather than block work
    subprocess.run([*ruff, "format", "--quiet", path], capture_output=True)
    check = subprocess.run(
        [*ruff, "check", "--fix", "--quiet", "--output-format", "concise", path],
        capture_output=True,
        text=True,
    )
    if check.returncode != 0:
        print(f"Lint errors remain in {path}. Fix them:\n{check.stdout.strip()}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
