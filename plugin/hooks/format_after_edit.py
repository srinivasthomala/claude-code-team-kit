#!/usr/bin/env python3
"""PostToolUse hook: formats and lints each file right after Claude edits it.

Python files: ruff format + ruff check. JavaScript/TypeScript files: ESLint --fix, then
Prettier. CSS/JSON/Markdown/YAML: Prettier. ESLint and Prettier run only if the project has
them installed (node_modules/.bin). Other languages can be added the same way.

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


ESLINT_SUFFIXES = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".mts", ".cts"}


def node_tool(path: Path, name: str) -> tuple[Path, Path] | None:
    """(executable, project folder) for a tool in the nearest node_modules/.bin above path."""
    for folder in path.parents:
        for exe_name in (f"{name}.cmd", name):
            exe = folder / "node_modules" / ".bin" / exe_name
            if exe.is_file():
                return exe, folder
    return None


def eslint(path: Path) -> str | None:
    """Auto-fix with ESLint. Returns the remaining errors, or None if clean or not installed."""
    found = node_tool(path, "eslint")
    if not found:
        return None
    exe, project = found
    result = subprocess.run([str(exe), "--fix", str(path)], cwd=project, capture_output=True, text=True)
    if result.returncode == 1:  # 1 = lint errors remain; 2 = ESLint itself failed (config), not Claude's fault
        return result.stdout.strip()
    return None


def prettier(path: Path) -> None:
    found = node_tool(path, "prettier")
    if found:
        exe, project = found
        subprocess.run([str(exe), "--write", "--log-level", "warn", str(path)], cwd=project, capture_output=True)


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        return
    path = (event.get("tool_input") or {}).get("file_path", "")
    if not path or not Path(path).is_file():
        return
    suffix = Path(path).suffix.lower()
    if suffix in PRETTIER_SUFFIXES or suffix in ESLINT_SUFFIXES:
        errors = eslint(Path(path)) if suffix in ESLINT_SUFFIXES else None
        prettier(Path(path))
        if errors:
            print(f"Lint errors remain in {path}. Fix them:\n{errors}", file=sys.stderr)
            sys.exit(2)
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
